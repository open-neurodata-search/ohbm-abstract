"""Extra: reads the full texts of the papers that give a dataset number but are not found by the archive's name (2020 and 2025).   python3 naming_texts.py   -> results/naming_texts.json"""
import collections, json, re, time, urllib.parse
from fetch import get, pmc, passages, B, D, X, NAME
from score import H
if __name__=="__main__":
    C=json.load(open(D/"naming_cache.json")); miss={k:v for k,v in C["accession"].items() if k not in C["named"] and v[0] in("2020","2025")}; f=D/"naming_ids.json"
    if f.exists(): I=json.load(open(f))
    else:
        I={}; ks=sorted(miss)
        for i in range(0,len(ks),40):
            q=" OR ".join(f"(EXT_ID:{re.sub('^[A-Z]{3}','',k)} AND SRC:{k[:3]})" for k in ks[i:i+40])
            for z in json.loads(get(B+"search?"+urllib.parse.urlencode({"query":q,"format":"json","pageSize":100})))["resultList"]["result"]: I[z["source"]+z["id"]]=z.get("pmcid")
        json.dump(I,open(f,"w"))
    todo=[p for p in I.values() if p and not (X/f"{p}.xml").exists()]
    for i in range(0,len(todo),10):
        for a in re.findall(r"(?s)<article[ >].*?</article>",pmc(todo[i:i+10])):
            m=re.search(r'pub-id-type="pmc(?:id|aid)?">(?:PMC)?(\d+)<',a)
            if m and "<body" in a and f"PMC{m[1]}" in todo: (X/f"PMC{m[1]}.xml").write_text(a)
        time.sleep(.4)
    ids=re.compile(r"ds\d{6}",re.I); DS=set(C["datasets"]); R={}; show=[]
    for k,(y,t) in miss.items():
        p=I.get(k); g=X/f"{p}.xml" if p else None
        if not g or not g.exists(): R[k]=(y,"no full text"); continue
        s=g.read_text(); strict=re.search(r"openneuro|openf?mri|10\.18112",s,re.I); n=[i for i in ids.findall(s) if i.lower() in DS]
        R[k]=(y,"names it in a link, DOI or compound word" if strict else "number only" if n else "no number in the text")
        if not strict and n: show.append((y,p,t[:70],passages(s,n[0],110)[0]))
    out={y:dict(collections.Counter(v for z,v in R.values() if z==y)) for y in ("2020","2025")}; print(json.dumps(out,indent=1)); json.dump(out,open(H/"results/naming_texts.json","w"),indent=1)
    for z in show[:45]: print(*z[:3],"\n   ",z[3][:260])
