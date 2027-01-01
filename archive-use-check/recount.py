"""Extra: papers per year that mention each archive, by name, link or DOI.   python3 recount.py   -> data/recount.csv
The queries of growth_queries.csv plus the links; Europe PMC finds no name inside a link. Datasets per year are taken over from growth_counts.csv."""
import csv, json, time, urllib.parse
from fetch import get, B, D
N={"OpenNeuro":'("OpenNeuro" OR "OpenfMRI" OR "openneuro.org" OR "www.openneuro.org" OR "openfmri.org" OR "www.openfmri.org" OR "legacy.openfmri.org" OR "10.18112")',
   "DANDI":'(("DANDI Archive" OR "dandiarchive" OR "dandiarchive.org" OR "www.dandiarchive.org" OR "gui.dandiarchive.org" OR "10.48324" OR "Distributed Archives for Neurophysiology Data Integration" OR ("DANDI" AND ("NWB" OR "Neurodata Without Borders" OR "BRAIN Initiative" OR "electrophysiology" OR "neurophysiology" OR "spike sorting" OR "calcium imaging"))) NOT ("Dandi et al" OR "Dandi and colleagues"))',   # an author named Dandi
   "NEMAR":'("nemar.org" OR ("NEMAR" AND ("OpenNeuro" OR "neuroelectromagnetic" OR "Neuroscience Gateway" OR "EEGLAB")) OR "NEMAR gateway")'}   # not the McNemar test
G={"brain":'"brain"',"neuro":'("brain" OR "neuron" OR "neurons" OR "neural" OR "cortex" OR "cortical")',"all":""}
def n(q,y): time.sleep(.2); return json.loads(get(B+"search?"+urllib.parse.urlencode({"query":(q+" AND " if q else "")+f"OPEN_ACCESS:y AND PUB_YEAR:{y}","format":"json","pageSize":1})))["hitCount"]
if __name__=="__main__":
    old=list(csv.DictReader(open(D/"growth_counts.csv"))); den={y:{g:n(q,y) for g,q in G.items()} for y in sorted({r["year"] for r in old})}; out=[]
    for r in old: out.append({**r,"papers":n(N[r["archive"]],r["year"]),**{f"open_access_papers_{g}":v for g,v in den[r["year"]].items()}}); print(r["archive"],r["year"],r["papers"],"->",out[-1]["papers"],"| all",r["open_access_papers_all"],"->",den[r["year"]]["all"])
    with open(D/"recount.csv","w",newline="") as f: w=csv.DictWriter(f,old[0].keys()); w.writeheader(); w.writerows(out)
    json.dump({"counted_on":time.strftime("%Y-%m-%d"),"archives":N,"comparison_groups":G,"added_to_each":"OPEN_ACCESS:y AND PUB_YEAR:<year>"},open(D/"recount_queries.json","w"),indent=1)
