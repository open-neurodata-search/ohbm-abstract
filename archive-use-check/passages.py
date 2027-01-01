"""Step 2: one short extract per paper, shuffled and without the year, for labeling.   python3 passages.py   -> data/extracts.txt"""
import json, random, re
from pathlib import Path
from fetch import D, NAME, X, passages
P=[p for p in json.load(open(D/"papers.json")) if p["fulltext"]]; random.Random(7).shuffle(P); key=[]; out=[]
CUE=re.compile(r"download|obtain|we (use|analy[sz]|appl|test|train|validat)|availab|deposit|upload|shared|accession|dataset|publicly|ds\d{6}|dandiset|\d{6}",re.I)
for i,p in enumerate(P):
    q=passages((X/f"{p['pmcid'] or p['id']}.xml").read_text(),NAME[p["archive"]],190); r=sorted(range(len(q)),key=lambda j:-len(CUE.findall(q[j]))/ (1+len(q[j])/400)); t=[];n=0
    for j in r:
        s=q[j][:620]
        if n+len(s)>1000 and t: continue
        t.append((j,s)); n+=len(s)
    key.append(dict(n=i,archive=p["archive"],year=p["year"],id=p["id"],pmcid=p["pmcid"],type=p["type"],title=p["title"]))
    out.append(f"#{i} [{p['archive'][0]}] {p['title'][:110]} ({len(q)} passages)\n"+"\n".join("  > "+s for _,s in sorted(t)))
json.dump(key,open(D/"key.json","w"),indent=1); (D/"extracts.txt").write_text("\n".join(out)); print(len(P),sum(map(len,out)))
