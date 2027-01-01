"""Step 3: shares and growth from data/labels.csv, by the rules in README.md.   python3 score.py   -> results/results.json, results/report.md, results/hand_check.csv"""
import csv, json, math, random
from pathlib import Path
H=Path(__file__).parent; L=list(csv.DictReader(open(H/"data/labels.csv")))
C={(r["archive"],r["year"]):r for r in csv.DictReader(open(H/"data/growth_counts.csv"))}
ORDER="reuse both deposit planned describe mention unclear".split(); GROUPS=("all","brain","neuro"); DRAWS=10000
VARIANTS={"main":("reuse","deposit","both"),"planned and unclear as use":("reuse","deposit","both","planned","unclear"),"reuse alone":("reuse","both"),"deposit alone":("deposit","both"),"without preprints":("reuse","deposit","both")}
def wilson(k,n,z=1.96):
    p=k/n; d=1+z*z/n; c=(p+z*z/2/n)/d; h=z*math.sqrt(p*(1-p)/n+z*z/4/n/n)/d; return [c-h,c+h]
def run(archive,name):
    use=VARIANTS[name]; R={}; pre={}
    for y in ("2020","2025"):
        rows=[r for r in L if r["archive"]==archive and r["year"]==y]; kept=[r for r in rows if name!="without preprints" or r["preprint"]=="no"]
        k,n=sum(r["label"] in use for r in kept),len(kept); papers=int(C[archive,y]["papers"])*n/len(rows)   # without preprints: count scaled by their share in the papers read
        R[y]=dict(use=k,read=n,share=k/n,interval=wilson(k,n),papers=papers)
    a,b=R["2020"],R["2025"]; rng=random.Random(20261231); draw=lambda d:sum(rng.random()<d["share"] for _ in range(d["read"]))/d["read"]*d["papers"]
    sims=[(draw(a),draw(b)) for _ in range(DRAWS)]; g={}
    for q in GROUPS:
        f=int(C[archive,"2020"][f"open_access_papers_{q}"])/int(C[archive,"2025"][f"open_access_papers_{q}"])
        s=sorted(y/x*f if x else math.inf for x,y in sims); g[q]=dict(growth=b["share"]*b["papers"]/(a["share"]*a["papers"])*f if a["use"] else None,interval=[s[int(.025*DRAWS)],s[int(.975*DRAWS)]])
    return dict(shares=R,growth=g)
if __name__=="__main__":
    out={}; md=["# Results","","Written by `score.py`; rules in `../README.md`.",""]
    for a in ("OpenNeuro","DANDI"):
        md+=[f"## {a}","","| Label | 2020 | 2025 |","|---|---|---|"]+[f"| {l} | "+" | ".join(str(sum(r["label"]==l and r["archive"]==a and r["year"]==y for r in L)) for y in ("2020","2025"))+" |" for l in ORDER]
        out[a]={"labels":{y:{l:sum(r["label"]==l and r["archive"]==a and r["year"]==y for r in L) for l in ORDER} for y in ("2020","2025")}}
        names=VARIANTS if a=="OpenNeuro" else ["main"]
        md+=["","| Counted as use | 2020 | 2025 | Growth, all papers | brain | neuro |","|---|---|---|---|---|---|"]
        for v in names:
            r=out[a][v]=run(a,v); c=[f"{d['use']}/{d['read']} = {100*d['share']:.0f}% ({100*d['interval'][0]:.0f}–{100*d['interval'][1]:.0f})" for d in r["shares"].values()]
            if a=="OpenNeuro": c+=[f"{r['growth'][q]['growth']:.1f} ({r['growth'][q]['interval'][0]:.1f}–{r['growth'][q]['interval'][1]:.1f})" for q in GROUPS]
            else: del r["growth"]; c+=["too few papers in 2020"]*3
            md.append(f"| {v} | "+" | ".join(c)+" |")
        md.append("")
    ok=all(out["OpenNeuro"]["main"]["growth"][q]["interval"][0]>1 for q in GROUPS); out["decision"]="growing use" if ok else "visibility"
    md+=[f"Decision by the fixed rule: **{out['decision']}**.",""]; (H/"results/report.md").write_text("\n".join(md)); json.dump(out,open(H/"results/results.json","w"),indent=1); print("\n".join(md))
    if not (H/"results/hand_check.csv").exists():   # never overwrite labels made by hand
        w=csv.writer(open(H/"results/hand_check.csv","w")); w.writerow(["n","link","archive","title","your_label"])   # random papers for the check by hand, without the model's label
        for r in random.Random(20).sample(L,20): w.writerow([r["n"],"https://europepmc.org/article/"+("PMC/"+r["pmcid"] if r["pmcid"] else "PPR/"+r["id"]),r["archive"],r["title"],""])
