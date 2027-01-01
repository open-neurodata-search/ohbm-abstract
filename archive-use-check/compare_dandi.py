"""Extra: what the DataReuse records for DANDI say about a search by archive name.   python3 compare_dandi.py (after datareuse_counts.py)   -> results/compare_dandi.json"""
import csv, json, re
from score import H, wilson
norm=lambda t:re.sub(r"\W+","",re.sub(r"<[^>]+>|&lt;.*?&gt;","",t).lower()); T={}
for r in csv.DictReader(open(H/"data/datareuse_dandi.csv")): T.setdefault(norm(r["citing_paper_title"]) or r["citing_paper_doi"],[]).append(r)
year=lambda q:min(r["citing_publication_date"][:4] for r in q); named=lambda q:any("dandi" in r["source_archive"].lower() for r in q)
O={norm(r["title"]):r for r in csv.DictReader(open(H/"data/labels.csv")) if r["archive"]=="DANDI"}; out={}
for k,ys in (("2020-2022",("2020","2021","2022")),("2023-2025",("2023","2024","2025")),("2021",("2021",)),("2025",("2025",))):
    q=[v for v in T.values() if year(v) in ys]; a=sum(map(named,q)); out["names DANDI as source "+k]=[a,len(q),a/len(q),wilson(a,len(q))]
found=[t for t in T if t in O]; q25=[t for t,v in T.items() if year(v)=="2025"]
out["their 2025 reuse papers"]=len(q25); out["of these in our name search"]=sum(t in O for t in q25)
out["our labels of papers on their list"]={t[:50]:O[t]["label"] for t in found}
out["our DANDI reuse papers"]=[(r["title"][:80],"on their list" if t in T else "not on their list") for t,r in O.items() if r["label"] in("reuse","both")]
json.dump(out,open(H/"results/compare_dandi.json","w"),indent=1); print(json.dumps(out,indent=1))
