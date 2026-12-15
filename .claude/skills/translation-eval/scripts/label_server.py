"""label_server.py - blind human labelling in the browser (buttons instead of the terminal).

Shows ORIGINAL vs FINAL only (no scores), one pair at a time. Every click is saved
to the CSV immediately, so you can close the page and continue later.

uv run label_server.py results/human_a.csv [--port 8765]   -> open http://localhost:8765
"""
import argparse
import csv
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

FIELDS = ["id", "original", "final", "human_kept"]
PAGE = """<!doctype html><html lang="he"><meta charset="utf-8"><title>Blind labelling</title>
<style>
body{font-family:system-ui,sans-serif;max-width:900px;margin:24px auto;padding:0 16px;color:#222}
.box{border:1px solid #ccc;border-radius:8px;padding:12px 16px;margin:10px 0;white-space:pre-wrap;line-height:1.6}
h3{margin:14px 0 4px} .q{font-size:20px;margin:18px 0}
button{font-size:20px;padding:10px 28px;margin-right:12px;border-radius:8px;border:1px solid #888;cursor:pointer}
#yes{background:#dff5e1} #no{background:#fbe0e0} #back{font-size:14px;padding:6px 12px}
.bar{height:8px;background:#eee;border-radius:4px} .fill{height:8px;background:#4a7;border-radius:4px}
</style><body>
<div id="top"></div><div class="bar"><div class="fill" id="fill"></div></div>
<h3>ORIGINAL</h3><div class="box" id="orig" dir="auto"></div>
<h3>FINAL (after the translation loop)</h3><div class="box" id="fin" dir="auto"></div>
<div class="q">Was the MEANING of the original kept? (ignore style and wording)</div>
<button id="yes">Yes, kept (y)</button><button id="no">No, broken (n)</button>
<button id="back">back</button>
<script>
let rows=[], i=0;
async function load(){rows=await (await fetch('/rows')).json();
  i=rows.findIndex(r=>!r.human_kept); if(i<0) i=rows.length; show();}
function show(){const done=rows.filter(r=>r.human_kept).length;
  document.getElementById('fill').style.width=(100*done/rows.length)+'%';
  if(i>=rows.length){document.getElementById('top').innerHTML=
    '<h2>Done: '+done+'/'+rows.length+' labelled. Saved. You can close this page.</h2>';
    for(const id of ['orig','fin']) document.getElementById(id).textContent='';return;}
  const r=rows[i]; document.getElementById('top').innerHTML='<h2>Pair '+(i+1)+' / '+rows.length+
    (r.human_kept?' (current: '+r.human_kept+')':'')+'</h2>';
  document.getElementById('orig').textContent=r.original; document.getElementById('fin').textContent=r.final;}
async function label(v){const r=rows[i]; if(!r) return;
  const res=await fetch('/label',{method:'POST',body:JSON.stringify({id:r.id,value:v})});
  if(!res.ok){alert('save failed');return;} r.human_kept=v; i++; show();}
document.getElementById('yes').onclick=()=>label('yes');
document.getElementById('no').onclick=()=>label('no');
document.getElementById('back').onclick=()=>{if(i>0){i--;show();}};
document.onkeydown=e=>{if(e.key==='y')label('yes'); if(e.key==='n')label('no');};
load();
</script></body></html>"""


def make_handler(path: Path):
    def read():
        return list(csv.DictReader(path.open(encoding="utf-8")))

    class H(BaseHTTPRequestHandler):
        def _send(self, code, body, ctype):
            data = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/rows":
                rows = [{k: r[k] for k in FIELDS} for r in read()]
                return self._send(200, json.dumps(rows, ensure_ascii=False), "application/json")
            return self._send(200, PAGE, "text/html; charset=utf-8")

        def do_POST(self):
            if self.path != "/label":
                return self._send(404, "not found", "text/plain")
            d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if d.get("value") not in ("yes", "no"):
                return self._send(400, "bad value", "text/plain")
            rows = read()
            for r in rows:
                if r["id"] == d["id"]:
                    r["human_kept"] = d["value"]
            with path.open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=FIELDS)
                w.writeheader()
                w.writerows(rows)
            done = sum(r["human_kept"] in ("yes", "no") for r in rows)
            print(f"saved {d['id']} = {d['value']}  ({done}/{len(rows)})", flush=True)
            return self._send(200, "ok", "text/plain")

        def log_message(self, *args):
            pass

    return H


def main():
    p = argparse.ArgumentParser()
    p.add_argument("file")
    p.add_argument("--port", type=int, default=8765)
    a = p.parse_args()
    print(f"labelling {a.file} at http://localhost:{a.port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(Path(a.file))).serve_forever()


if __name__ == "__main__":
    main()
