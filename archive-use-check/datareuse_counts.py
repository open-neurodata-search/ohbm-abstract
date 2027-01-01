"""Extra: papers per year that reuse DANDI data, from the public records behind neuro.datareuse.org.   python3 datareuse_counts.py   -> results/datareuse_dandi.json
Reads the records labeled REUSE (they come first), one request a second. Keeps ids, dates and labels, no quotes."""
import collections, csv, json, re, time, urllib.request
from pathlib import Path
H=Path(__file__).parent; A="https://neuro-d3-api-4crdc6p33a-uw.a.run.app/api/paper-mapping/"; N=200
def get(u): return json.load(urllib.request.urlopen(urllib.request.Request(A+u,headers={"User-Agent":"literature-count/1.0"}),timeout=120))
if __name__=="__main__":
    f=H/"data/datareuse_dandi.csv"; F="citing_paper_doi citing_paper_title citing_publication_date dataset_id mode same_lab source_archive reuse_type".split()
    summary=get("summary?source=DANDI"); want=summary["by_classification"]["REUSE"]
    if not f.exists():
        R=[]; o=0
        while True:
            q=get(f"citations?source=DANDI&limit={N}&offset={o}")["citations"]; R+=[r for r in q if r["classification"]=="REUSE"]; o+=len(q)
            if not q or not any(r["classification"]=="REUSE" for r in q): break
            time.sleep(1)
        w=csv.DictWriter(open(f,"w",newline=""),F,extrasaction="ignore"); w.writeheader(); w.writerows(R); print("read",o,"records")
    R=list(csv.DictReader(open(f))); print("reuse pairs",len(R),"of",want,"announced")
    norm=lambda t:re.sub(r"\W+","",t.lower()); P={}
    for r in R: P.setdefault(norm(r["citing_paper_title"]) or r["citing_paper_doi"],[]).append(r)   # one paper per title, so a preprint and its article count once, in the earlier year
    year=lambda q:min(r["citing_publication_date"][:4] or "?" for r in q)
    G={"all":P.values(),"other laboratories":[q for q in P.values() if all(r["same_lab"]=="False" for r in q)],"names DANDI as source":[q for q in P.values() if any("dandi" in r["source_archive"].lower() for r in q)]}
    out={"read_on":time.strftime("%Y-%m-%d"),"pairs":len(R),"classified_pairs":summary["summary"]["classified_edges"],"citing_pairs":summary["summary"]["citation_edges"],"papers":{k:dict(total=len(v),by_year=dict(sorted(collections.Counter(map(year,v)).items()))) for k,v in G.items()},"modes":dict(collections.Counter(r["mode"] for r in R))}
    json.dump(out,open(H/"results/datareuse_dandi.json","w"),indent=1); print(json.dumps(out,indent=1))
