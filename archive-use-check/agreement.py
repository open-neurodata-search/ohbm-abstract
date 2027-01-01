"""Step 4: compare the labels by hand with the model's.   python3 agreement.py   -> results/agreement.json"""
import csv, json
from score import H, wilson
U={"reuse","deposit","both"}; L={r["n"]:r for r in csv.DictReader(open(H/"data/labels.csv"))}
R=[(r["n"],r["your_label"].strip().lower(),L[r["n"]]["label"],L[r["n"]]["year"],r["title"][:70]) for r in csv.DictReader(open(H/"results/hand_check.csv"))]
D=[r for r in R if r[1]]; n=len(D); print(n,"of",len(R),"labeled")
if n:
    def kappa(p):
        o=sum(a==b for a,b in p)/n; e=sum(sum(a==c for a,_ in p)*sum(b==c for _,b in p) for c in {x for q in p for x in q})/n/n; return None if e==1 else (o-e)/(1-e)
    out={}
    for name,p in (("exact label",[(a,b) for _,a,b,*_ in D]),("use or no use",[(a in U,b in U) for _,a,b,*_ in D])):
        k=sum(a==b for a,b in p); out[name]=dict(agree=k,n=n,share=k/n,interval=wilson(k,n),kappa=kappa(p)); print(name,out[name])
    out["hand use"]=sum(a in U for _,a,*_ in D); out["model use"]=sum(b in U for _,_,b,*_ in D); print("use by hand",out["hand use"],"by model",out["model use"])
    for r in D:
        if r[1]!=r[2]: print(r[0],r[3],"hand:",r[1],"| model:",r[2],"| use differs" if (r[1] in U)!=(r[2] in U) else "",r[4])
    json.dump(out,open(H/"results/agreement.json","w"),indent=1)
