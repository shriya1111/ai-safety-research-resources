"""Collect public job feeds and manually verified opportunities."""
import datetime, hashlib, json, pathlib, re, urllib.request
root=pathlib.Path(__file__).resolve().parents[1]/"data"
def read(n): return json.loads((root/n).read_text())
def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":"ResearchRadar/1.0"})
    with urllib.request.urlopen(req,timeout=30) as r: return json.load(r)
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
old={x["id"]:x for x in read("opportunities.json")["items"]}
items={}; errors=[]
def add(s,title,url,location="",description="",deadline=None,start=None):
    if not title or not url.startswith(("https://","http://")): return
    key=hashlib.sha256((s["category"]+url).encode()).hexdigest()[:20]
    items[key]=dict(id=key,title=title,url=url,category=s["category"],organization=s["name"],location=location,description=description,deadline=deadline,start=start,discovered=old.get(key,{}).get("discovered",now),source=s["name"])
def relevant(title): return re.search(r"safety|alignment|interpretability|research|eval|societal|security",title,re.I)
for s in read("sources.json"):
    try:
        if s["type"]=="greenhouse":
            for j in fetch("https://boards-api.greenhouse.io/v1/boards/"+s["board"]+"/jobs")["jobs"]:
                if relevant(j["title"]): add(s,j["title"],j["absolute_url"],j.get("location",{}).get("name",""))
        elif s["type"]=="ashby":
            for j in fetch("https://api.ashbyhq.com/posting-api/job-board/"+s["board"])["jobs"]:
                if j.get("isListed",True) and relevant(j["title"]): add(s,j["title"],j.get("jobUrl",""),j.get("location",""))
    except Exception as e:
        errors.append(dict(source=s["name"],message=str(e)))
        for k,v in old.items():
            if v["source"]==s["name"] and v["category"]==s["category"]: items[k]=v
for x in read("manual.json"):
    add(dict(name=x["organization"],category=x["category"]),x["title"],x["url"],x.get("location",""),x.get("description",""),x.get("deadline"),x.get("start"))
items=[x for x in items.values() if not (x.get("deadline") or x.get("start")) or (x.get("deadline") or x.get("start"))[:10]>=now[:10]]
(root/"opportunities.json").write_text(json.dumps(dict(updated=now,items=items,errors=errors),indent=2)+"\n")
