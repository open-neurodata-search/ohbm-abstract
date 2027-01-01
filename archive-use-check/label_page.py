"""Page for the check by hand, on this computer only.   python3 label_page.py   -> http://localhost:8791, saves every click to results/hand_check.csv
Shows the passages that name the archive. Never shows the model's labels or the year."""
import csv, html, json, os, re, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from fetch import D, NAME, X, passages
F=D.parent/"results/hand_check.csv"; PORT=8791; HOSTS={f"localhost:{PORT}",f"127.0.0.1:{PORT}"}
LABELS=[("reuse","analyzed data taken from the archive"),("deposit","put their own data there"),("both","did both"),("planned","only announces a deposit, names no dataset"),("describe","about the archive or a tool for it, without analyzing its data"),("mention","names or cites it in passing"),("unclear","can't tell")]
LOCK=threading.Lock()
K={str(k["n"]):k for k in json.load(open(D/"key.json"))}
def load(): return list(csv.DictReader(open(F,newline="")))
def save(rows):
    t=F.with_suffix(".tmp")
    with open(t,"w",newline="") as f: w=csv.DictWriter(f,rows[0].keys()); w.writeheader(); w.writerows(rows)
    os.replace(t,F)
def texts(r):
    k=K[r["n"]]; pat=NAME[r["archive"]]; rx=pat if hasattr(pat,"sub") else re.compile(pat,re.I)
    return [rx.sub(lambda m:f"<mark>{m.group(0)}</mark>",html.escape(html.unescape(s))) for s in passages((X/f"{k['pmcid'] or k['id']}.xml").read_text(),pat,350)]
CSS="""body{font:16px/1.5 system-ui,sans-serif;max-width:820px;margin:0 auto;padding:0 20px 60px;color:#222;background:#fff}header{position:sticky;top:0;background:#fff;padding:12px 0;border-bottom:1px solid #ccc}
section{padding:24px 0;border-bottom:1px solid #ccc}h2{font-size:18px;margin:0 0 4px}blockquote{margin:10px 0;padding:8px 12px;background:#f4f4f4;font-size:14px;overflow-wrap:anywhere}mark{background:#ffe27a}
label{display:block;padding:3px 0;cursor:pointer}.s{font-size:14px;color:#555}.err{color:#b00020;font-weight:bold}"""
JS="""const ok=new Set([...document.querySelectorAll('input:checked')].map(i=>i.name)),c=()=>document.getElementById('c').textContent=ok.size;c();
document.addEventListener('change',async e=>{const i=e.target,s=document.getElementById('s'+i.name);s.textContent='saving';s.className='s';
try{const r=await fetch('/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({n:i.name,label:i.value}),signal:AbortSignal.timeout(5000)});if(!r.ok)throw 0;s.textContent='saved';ok.add(i.name)}catch{ok.delete(i.name);s.textContent='NOT SAVED, is the server running?';s.className='err'}c()})"""
def page():
    o=[]
    for i,r in enumerate(load(),1):
        q=texts(r); radios="".join(f'<label><input type="radio" name="{r["n"]}" value="{l}"{" checked" if r["your_label"]==l else ""}> <b>{l}</b>: {html.escape(d)}</label>' for l,d in LABELS)
        o.append(f'<section><h2>{i}. {html.escape(html.unescape(r["title"]))}</h2><p class="s">{r["archive"]} · <a href="{html.escape(r["link"])}" target="_blank" rel="noopener">open the paper</a> · {len(q)} passages</p>'+"".join(f"<blockquote>{s}</blockquote>" for s in q)+f'{radios}<span class="s" id="s{r["n"]}"></span></section>')
    return f'<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Hand check</title><style>{CSS}</style><header><b>Did the authors use the archive?</b> <span id="c">0</span> of {len(o)} saved to the file.</header>{"".join(o)}<script>{JS}</script></html>'
class S(BaseHTTPRequestHandler):
    def send(self,code,body,kind="text/plain"):
        b=body.encode(); self.send_response(code); self.send_header("Content-Type",kind+"; charset=utf-8"); self.send_header("Content-Length",str(len(b))); self.send_header("Cache-Control","no-store"); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.headers.get("Host") not in HOSTS or self.path!="/": return self.send(404,"not found")
        self.send(200,page(),"text/html")
    def do_POST(self):
        if self.headers.get("Host") not in HOSTS or self.path!="/save" or self.headers.get("Content-Type")!="application/json": return self.send(403,"refused")
        try: d=json.loads(self.rfile.read(int(self.headers["Content-Length"]))); n,l=d["n"],d["label"]
        except (ValueError,KeyError,TypeError): return self.send(400,"bad request")
        with LOCK:
            rows=load(); hit=[r for r in rows if r["n"]==n]
            if not hit or l not in dict(LABELS): return self.send(400,"unknown paper or label")
            hit[0]["your_label"]=l; save(rows)
        self.send(200,"saved")
    def log_message(self,*a): pass
if __name__=="__main__": print(f"http://localhost:{PORT}",flush=True); ThreadingHTTPServer(("127.0.0.1",PORT),S).serve_forever()
