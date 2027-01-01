"""Extra: do the searches for DANDI and NEMAR miss papers or find wrong ones?   python3 check_others.py   -> results/check_others.json"""
import collections, json, re, time, urllib.parse
from fetch import get, pmc, B
from recount import N
from score import H
L=" AND OPEN_ACCESS:y AND PUB_YEAR:[2012 TO 2025]"
MORE={"OpenNeuro":['"www.openneuro.org"','"openneuro.org/datasets"','"SCR_005031"','"www.openfmri.org"','"legacy.openfmri.org"'],
      "DANDI":['"dandiset"','"dandisets"','"www.dandiarchive.org"','"api.dandiarchive.org"','"hub.dandiarchive.org"','"SCR_017571"','"Distributed Archives for Neurophysiology Data Integration"','"dandi.000"','"DANDI:000"'],
      "NEMAR":['"NEMAR"','"www.nemar.org"','"data.nemar.org"','"NeuroElectroMagnetic Data Archive"','"Neuroelectromagnetic data archive and tools resource"','"10.82901"']}
TEXT={"DANDI":r"dandi\s?archive|dandiset|10\.48324|archives? for neurophysiology data integration|\bDANDI\b","NEMAR":r"nemar\.org|NEMAR\b|neuro-?electro-?magnetic data archive"}
def search(q):
    out,c={},"*"
    while True:
        r=json.loads(get(B+"search?"+urllib.parse.urlencode({"query":q,"format":"json","pageSize":1000,"cursorMark":c}))); z=r["resultList"]["result"]; time.sleep(.2)
        for p in z: out[p["source"]+p["id"]]=p
        if not z or r.get("nextCursorMark") in (None,c): return out
        c=r["nextCursorMark"]
if __name__=="__main__":
    res={}
    for a,qs in MORE.items():
        base=search(N[a]+L); extra={}; res[a]={"found":len(base),"missed by term":{}}
        for q in qs:
            x={k:v for k,v in search(q+L).items() if k not in base}; res[a]["missed by term"][q]=len(x); extra.update(x)
        print("\n##",a,len(base),res[a]["missed by term"],"together",len(extra))
        if a=="OpenNeuro": [print("  ",v["pubYear"],v["title"][:90]) for v in list(extra.values())[:12]]; continue
        allp={**base,**extra}; ids=[p["pmcid"] for p in allp.values() if p.get("pmcid")]; T={}
        for i in range(0,len(ids),10):
            for s in re.findall(r"(?s)<article[ >].*?</article>",pmc(ids[i:i+10])):
                m=re.search(r'pub-id-type="pmc(?:id|aid)?">(?:PMC)?(\d+)<',s)
                if m and "<body" in s: T["PMC"+m[1]]=s
            time.sleep(.4)
        for nm,g in (("found",base),("missed",extra)):
            c=collections.Counter();
            for p in g.values():
                s=T.get(p.get("pmcid")); t=re.sub(r"<[^>]+>"," ",s) if s else ""; m=[t[max(0,x.start()-100):x.end()+90].replace("\n"," ") for x in re.finditer(TEXT[a],t)] or ([s[max(0,x.start()-60):x.end()+60] for x in re.finditer(TEXT[a],s,re.I)] if s else [])
                c["no text" if not s else "named" if m else "not named"]+=1
                if s and (a=="NEMAR" or nm=="missed" or not m): print("  ",nm,p["pubYear"],p["title"][:70],"|",(m[0] if m else "NOT NAMED")[:230])
            res[a][nm+", checked in text"]=dict(c); print("  =>",nm,dict(c))
    json.dump(res,open(H/"results/check_others.json","w"),indent=1)
