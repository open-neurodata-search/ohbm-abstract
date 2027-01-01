"""Extra: naming among papers that used the data, and the growth after adding the papers the first search missed.   python3 naming_result.py   -> results/naming_result.json"""
import csv, json, random
from fetch import D
from score import H, C as COUNT, L, wilson, GROUPS
if __name__=="__main__":
    R=list(csv.DictReader(open(D/"cohort_labels.csv"))); out={}; rng=random.Random(20261231)
    c={}
    for y in ("2020","2025"):
        u=[r for r in R if r["year"]==y and r["uses_the_cited_data"]=="yes"]; k=sum(r["names_archive_anywhere"]=="yes" for r in u); c[y]=(k,len(u)); out["named among users "+y]=dict(named=k,users=len(u),citing=sum(r["year"]==y for r in R),share=k/len(u),interval=wilson(k,len(u)))
    d=lambda k,n:sum(rng.random()<k/n for _ in range(n))/n
    s=sorted(d(*c["2025"])/max(d(*c["2020"]),1e-9) for _ in range(10000)); out["correction"]=dict(value=c["2025"][0]/c["2025"][1]/(c["2020"][0]/c["2020"][1]),interval=[s[250],s[9750]]); corr=s
    new={r["year"]:int(r["papers"]) for r in csv.DictReader(open(D/"recount.csv")) if r["archive"]=="OpenNeuro"}; extra={y:new[y]-int(COUNT["OpenNeuro",y]["papers"]) for y in ("2020","2025")}; out["papers added by links and DOIs"]=extra
    for name,use in (("use",("reuse","deposit","both")),):
        q={y:[sum(r["label"] in use for r in L if r["archive"]=="OpenNeuro" and r["year"]==y),sum(r["archive"]=="OpenNeuro" and r["year"]==y for r in L),int(COUNT["OpenNeuro",y]["papers"])] for y in ("2020","2025")}
        for how,w in (("added papers count as use",1),("added papers use it as often as the others",None)):
            g={}
            for G in GROUPS:
                f=int(COUNT["OpenNeuro","2020"][f"open_access_papers_{G}"])/int(COUNT["OpenNeuro","2025"][f"open_access_papers_{G}"])
                def n(y,sh): return q[y][2]*sh+extra[y]*(w if w is not None else sh)
                point=n("2025",q["2025"][0]/q["2025"][1])/n("2020",q["2020"][0]/q["2020"][1])*f
                z=sorted(n("2025",d(*q["2025"][:2]))/n("2020",d(*q["2020"][:2]))*f for _ in range(4000)); cc=sorted(a/b for a,b in zip(random.Random(1).sample(z,4000),random.Random(2).choices(corr,k=4000)))
                g[G]=dict(growth=point,interval=[z[100],z[3900]],after_naming=point/out["correction"]["value"],after_naming_interval=[cc[100],cc[3900]])
            out[f"growth in {name}, {how}"]=g
    m={y:int(COUNT["OpenNeuro",y]["papers"])+extra[y] for y in extra}; out["mentions, by name, link or DOI"]=dict(papers=m,growth={G:m["2025"]/m["2020"]*int(COUNT["OpenNeuro","2020"][f"open_access_papers_{G}"])/int(COUNT["OpenNeuro","2025"][f"open_access_papers_{G}"]) for G in GROUPS})
    f=H/"results/naming_result.json"; out["by dataset"]=json.load(open(f))["by dataset"]   # counted once from data/cohort_labels.csv and the cited articles
    json.dump(out,open(f,"w"),indent=1); r=lambda o:{k:r(v) for k,v in o.items()} if isinstance(o,dict) else [r(v) for v in o] if isinstance(o,list) else round(o,2) if isinstance(o,float) else o
    for k,v in r(out).items(): print(k,v)
