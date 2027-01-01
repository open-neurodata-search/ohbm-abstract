"""Step 1: find the papers, draw the sample, keep the passages that name the archive.   python3 fetch.py   (resumes)"""
import csv, gzip, html, json, random, re, time, urllib.parse, urllib.request
from pathlib import Path
B="https://www.ebi.ac.uk/europepmc/webservices/rest/"; D=Path(__file__).parent/"data"; X=D/"fulltext"; X.mkdir(exist_ok=True)
Q={(r["name"],r["year"]):r["query"] for r in csv.DictReader(open(D/"growth_queries.csv")) if r["kind"]=="archive"}
NAME={"OpenNeuro":r"open\s?neuro|openf?mri|10\.18112","DANDI":r"dandi|10\.48324"}
def get(u):
    for t in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"literature-count/1.0"}),timeout=120).read().decode("utf8","replace")
        except urllib.error.HTTPError as e:
            if e.code in (400,403,404,500): return None
        except Exception: pass
        time.sleep(3*(t+1))
    if "fullTextXML" in u: print("no full text:",u); return None     # counted and reported below
    raise SystemExit("failed: "+u)
def pmc(k):
    u="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&retmode=xml&id="+",".join(i[3:] for i in k)
    for t in range(4):
        try: return gzip.decompress(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"literature-count/1.0","Accept-Encoding":"gzip"}),timeout=120).read()).decode("utf8","replace")
        except Exception as e: err=e; time.sleep(3*(t+1))
    raise SystemExit(f"failed: {err}")
def ids(q):
    out,c=[], "*"
    while True:
        r=json.loads(get(B+"search?"+urllib.parse.urlencode({"query":q,"format":"json","pageSize":1000,"cursorMark":c})))
        out+=r["resultList"]["result"]; n=r.get("nextCursorMark")
        if not n or n==c or not r["resultList"]["result"]: return out
        c=n
def passages(x,name,w=320):
    x=re.sub(r"(?s)<(xref|sup)[^>]*>(.*?)</\1>",r" \2 ",x); t=html.unescape(re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",x))); spans=[]
    for m in re.finditer(name,t,re.I):
        a,b=max(0,m.start()-w),min(len(t),m.end()+w)
        if spans and a<=spans[-1][1]: spans[-1][1]=b
        else: spans.append([a,b])
    return [t[a:b] for a,b in spans]
if __name__=="__main__":
    f=D/"papers.json"
    if f.exists(): P=json.load(open(f))
    else:
        P=[]
        for (n,y),q in sorted(Q.items()):
            r=sorted(ids(q),key=lambda z:z["id"]); total=len(r)
            if n=="OpenNeuro" and y=="2025": r=random.Random(20261231).sample(r,100)
            print(n,y,"found",total,"kept",len(r))
            P+=[dict(archive=n,year=y,found=total,id=z["id"],source=z["source"],pmcid=z.get("pmcid"),title=z.get("title",""),type=z.get("pubType","")) for z in r]
        json.dump(P,open(f,"w"),indent=1)
    # Full texts from PubMed Central: ten per request and compressed, about 20 times faster than Europe PMC. Same open-access papers.
    path=lambda p: X/f"{p['pmcid'] or p['id']}.xml"
    todo=[p["pmcid"] for p in P if p["pmcid"] and not path(p).exists()]
    for i in range(0,len(todo),10):
        x=pmc(todo[i:i+10])
        for a in re.findall(r"(?s)<article[ >].*?</article>",x):
            m=re.search(r'pub-id-type="pmc(?:id|aid)?">(?:PMC)?(\d+)<',a)
            if m and "<body" in a and f"PMC{m[1]}" in todo: (X/f"PMC{m[1]}.xml").write_text(a)
        time.sleep(.4)
    for p in P:                                     # what is left (preprints, texts PubMed Central holds back): Europe PMC
        g=path(p)
        if not g.exists():
            t=get(B+f"{p['pmcid'] or p['id']}/fullTextXML")
            if t: g.write_text(t)
        p["fulltext"]=g.exists(); p["passages"]=passages(g.read_text(),NAME[p["archive"]]) if g.exists() else []
    json.dump(P,open(f,"w"),indent=1)
    for n in ("OpenNeuro","DANDI"):
        for y in ("2020","2025"):
            q=[p for p in P if (p["archive"],p["year"])==(n,y)]; print(n,y,len(q),"no full text",sum(not p["fulltext"] for p in q),"no passage",sum(p["fulltext"] and not p["passages"] for p in q))
    print("characters",sum(len(" ".join(p["passages"])) for p in P))
