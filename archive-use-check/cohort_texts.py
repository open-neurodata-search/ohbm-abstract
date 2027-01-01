"""Extra: papers of 2020 and 2025 that cite a data article published up to 2019; passages that show whether they used the data.   python3 cohort_texts.py   -> data/cohort.txt, data/cohort_key.json"""
import json, random, re, time, urllib.parse
from fetch import get, pmc, passages, B, D, X
from naming import EXCLUDE
CITE=r"nature\.?\s?com/articles/(sdata|s41597)|UCLA Consortium|Consortium for Neuropsychiatric|\bCNP\b|ds\d{6}|publicly available|open(ly)?[- ](access|available)|test-retest dataset|were (downloaded|obtained)|data ?availability|Wakeman|Poldrack|Gorgolewski|Maclaren|Botvinik|openneuro|openf?mri|10\.18112"
if __name__=="__main__":
    C=json.load(open(D/"naming_cache.json")); old=[d for d,p in C["articles"].items() if p["year"]<="2019" and d not in EXCLUDE]+["10.1038/sdata.2016.110"]
    P={}
    for d in old:
        for k,v in C["citing"][d].items():
            if v[0] in("2020","2025"): P.setdefault(k,[v[0],v[1],[]])[2].append(d)
    ks=sorted(P); I={}
    for i in range(0,len(ks),40):
        q=" OR ".join(f"(EXT_ID:{k[3:]} AND SRC:{k[:3]})" for k in ks[i:i+40])
        for z in json.loads(get(B+"search?"+urllib.parse.urlencode({"query":q,"format":"json","pageSize":100})))["resultList"]["result"]: I[z["source"]+z["id"]]=z.get("pmcid")
    todo=[p for p in I.values() if p and not (X/f"{p}.xml").exists()]
    for i in range(0,len(todo),10):
        for a in re.findall(r"(?s)<article[ >].*?</article>",pmc(todo[i:i+10])):
            m=re.search(r'pub-id-type="pmc(?:id|aid)?">(?:PMC)?(\d+)<',a)
            if m and "<body" in a and f"PMC{m[1]}" in todo: (X/f"PMC{m[1]}.xml").write_text(a)
        time.sleep(.4)
    random.Random(7).shuffle(ks); K=[]; out=[]
    for n,k in enumerate(ks):
        g=X/f"{I.get(k)}.xml"; s=g.read_text() if g.exists() else ""; names=bool(re.search(r"openneuro|openf?mri|10\.18112",s,re.I)); K.append(dict(n=n,id=k,year=P[k][0],title=P[k][1],cites=P[k][2],fulltext=bool(s),names=names))
        body=re.sub(r"(?s)<ref-list.*?</ref-list>"," ",s); q=passages(body,CITE,130); q.sort(key=lambda z:-len(re.findall(r"ds\d{6}|openneuro|openf?mri|Consortium|CNP|Poldrack|Wakeman|Gorgolewski|Maclaren|Botvinik|dataset",z,re.I))); out.append(f"#{n} {P[k][1][:100]} | cites {[d.split('/')[-1] for d in P[k][2]]}{'' if s else ' NO TEXT'}\n"+"\n".join("  > "+z[:330] for z in q[:3]))
    json.dump(K,open(D/"cohort_key.json","w"),indent=1); (D/"cohort.txt").write_text("\n".join(out)); print(len(K),"papers",sum(k["fulltext"] for k in K),"with text",sum(map(len,out)))
