"""Extra: how often papers name OpenNeuro when they are found without its name.   python3 naming.py   -> results/naming.json   (rules in README.md)"""
import csv, json, random, re, time, urllib.parse, urllib.request
from fetch import get, B, D
from score import H, wilson
NAME='("OpenNeuro" OR "OpenfMRI")'; YEARS=range(2018,2026); LIM=" AND OPEN_ACCESS:y AND PUB_YEAR:[2018 TO 2025]"
JOURNALS=("10.1038/sdata","10.1038/s41597","10.1016/j.dib","10.1093/gigascience","10.1186/s13742","10.12688/f1000research")
EXCLUDE={"10.1038/sdata.2016.44","10.1038/sdata.2018.110","10.1038/s41597-019-0104-8","10.1038/s41597-019-0105-7",  # describe the BIDS standard, not a dataset
         "10.1038/sdata.2017.181","10.1038/sdata.2017.40","10.1038/s41597-020-0364-3"}  # data first hosted elsewhere, on OpenNeuro years later
def search(q):
    out,c={},"*"
    while True:
        r=json.loads(get(B+"search?"+urllib.parse.urlencode({"query":q,"format":"json","pageSize":1000,"cursorMark":c}))); L=r["resultList"]["result"]
        for z in L: out[z["source"]+z["id"]]=(z.get("pubYear"),z.get("title",""))
        n=r.get("nextCursorMark"); time.sleep(.3)
        if not L or not n or n==c: return out
        c=n
def datasets():
    """Numbers and linked DOIs of all public datasets, from OpenNeuro."""
    R,c={},None
    while True:
        q='{datasets(first:100%s){edges{node{id latestSnapshot{description{ReferencesAndLinks DatasetDOI} readme}}} pageInfo{hasNextPage endCursor}}}'%(f',after:"{c}"' if c else "")
        r=json.load(urllib.request.urlopen(urllib.request.Request("https://openneuro.org/crn/graphql",json.dumps({"query":q}).encode(),{"Content-Type":"application/json","User-Agent":"literature-count/1.0"}),timeout=120))["data"]["datasets"]
        for e in r["edges"]:
            if e and e.get("node"):
                n=e["node"]; z=n.get("latestSnapshot") or {}; t=" ".join(map(str,(z.get("description") or {}).get("ReferencesAndLinks") or []))+" "+(z.get("readme") or "")
                R[n["id"]]=sorted({x.rstrip(".,;:").lower() for x in re.findall(r"10\.\d{4,}/[^\s<>\"'()\[\]{}|]+",t)})
        if not r["pageInfo"]["hasNextPage"]: return R
        c=r["pageInfo"]["endCursor"]; time.sleep(1)
def table(found,named):
    t={}
    for y in YEARS:
        p=[i for i,(z,_) in found.items() if z==str(y)]; k=sum(i in named for i in p); t[y]=dict(papers=len(p),named=k,share=k/len(p) if p else None,interval=wilson(k,len(p)) if p else None)
    return t
def correction(t):
    a,b=t[2020],t[2025]; rng=random.Random(20261231); d=lambda x:sum(rng.random()<x["share"] for _ in range(x["papers"]))/x["papers"]
    s=sorted(d(b)/max(d(a),1e-9) for _ in range(10000)); return dict(correction=b["share"]/a["share"],interval=[s[250],s[9750]])
if __name__=="__main__":
    c=D/"naming_cache.json"; C=json.load(open(c)) if c.exists() else {}
    def step(k,f):
        if k not in C: C[k]=f(); json.dump(C,open(c,"w"))
        print(k,len(C[k])); return C[k]
    DS=step("datasets",datasets); ids=sorted(DS); named=step("named",lambda:search(NAME+LIM))
    def acc():
        o={}
        for i in range(0,len(ids),60): o.update(search("("+" OR ".join(f'"{x}"' for x in ids[i:i+60])+")"+LIM))
        return o
    A=step("accession",acc)
    def articles():
        o={}
        for d in sorted({x for v in DS.values() for x in v if x.startswith(JOURNALS)}):
            r=json.loads(get(B+"search?"+urllib.parse.urlencode({"query":f'DOI:"{d}"',"format":"json"})))["resultList"]["result"]
            if r and r[0]["source"]=="MED": o[d]=dict(id=r[0]["id"],year=r[0]["pubYear"],title=r[0]["title"])
            time.sleep(.2)
        return o
    P=step("articles",articles)
    P=dict(P); P["10.1038/sdata.2016.110"]=dict(id="27922632",year="2016",title="A phenome-wide examination of neural and cognitive function (ds000030).")
    use={d:p for d,p in P.items() if d not in EXCLUDE}
    cit=step("citing",lambda:{d:search(f"CITES:{p['id']}_MED"+LIM) for d,p in use.items()})
    out={"read_on":time.strftime("%Y-%m-%d"),"datasets":len(DS)}; routes={}
    routes["accession number"]=A; old={d for d,p in use.items() if p["year"]<="2019"}
    routes["data article, published up to 2019"]={k:v for d in old for k,v in cit[d].items()}; routes["data article, all"]={k:v for d in use for k,v in cit[d].items()}
    for r,f in routes.items():
        t=table(f,named); out[r]=dict(by_year=t,**correction(t)); print("\n"+r); [print(" ",y,f"{x['named']}/{x['papers']}",f"{100*x['share']:.0f}%" if x["papers"] else "") for y,x in t.items()]; print("  correction 2025/2020:",round(out[r]["correction"],2),[round(z,2) for z in out[r]["interval"]])
    out["papers that give a number among those that name the archive"]={y:[sum(v[0]==str(y) and k in A for k,v in named.items()),sum(v[0]==str(y) for v in named.values())] for y in YEARS}; print(out["papers that give a number among those that name the archive"])
    out["articles up to 2019"]={d:[p["title"],{y:sum(v[0]==str(y) for v in cit[d].values()) for y in (2020,2025)},{y:sum(v[0]==str(y) and k in named for k,v in cit[d].items()) for y in (2020,2025)}] for d,p in use.items() if d in old}
    for d,x in out["articles up to 2019"].items(): print(d,x[0][:60],"citing",x[1],"named",x[2])
    json.dump(out,open(H/"results/naming.json","w"),indent=1)
