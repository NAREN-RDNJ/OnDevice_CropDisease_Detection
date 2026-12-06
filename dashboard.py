import csv
import os
import sys

from flask import Flask, jsonify, render_template_string

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "results_log.csv")
DEMO = "--demo" in sys.argv

SAMPLE = [
    {"time": "2026-11-27 10:02:11", "disease": "Early blight", "confidence": "0.941", "level": "Moderate", "severity_index": "14.8"},
    {"time": "2026-11-27 10:05:40", "disease": "Healthy", "confidence": "0.987", "level": "None", "severity_index": "0.0"},
    {"time": "2026-11-27 10:09:03", "disease": "Late blight", "confidence": "0.903", "level": "Severe", "severity_index": "41.2"},
    {"time": "2026-11-27 10:14:27", "disease": "Yellow leaf curl virus", "confidence": "1.000", "level": "Mild", "severity_index": "22.7"},
]

app = Flask(__name__)


def read_rows(limit=20):
    rows = []
    if os.path.exists(LOG):
        with open(LOG, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    if not rows and DEMO:
        rows = SAMPLE
    out = []
    for r in rows[-limit:]:
        try:
            conf = float(r["confidence"]) if r.get("confidence") not in (None, "") else None
        except ValueError:
            conf = None
        try:
            sev = float(r["severity_index"])
        except (ValueError, KeyError, TypeError):
            sev = 0.0
        out.append({"time": r.get("time", ""), "disease": r.get("disease", "?"),
                    "confidence": conf, "severity": sev, "level": r.get("level", "None")})
    return out


@app.route("/")
def index():
    return render_template_string(PAGE)


@app.route("/api/data")
def api_data():
    return jsonify(read_rows())


PAGE = """<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tomato Leaf Dashboard</title>
<style>
:root{--dark:#2C5F2D;--pale:#EEF4EA;--ink:#1E2B1E;--mute:#5d6e5d;--line:#dbe6d6;
--none:#7A8A7A;--mild:#4F9A4F;--mod:#D99A1E;--sev:#C0392B;--bg:#fff;--card:#EEF4EA}
@media (prefers-color-scheme: dark){:root{--ink:#e8f0e6;--mute:#9db39d;--line:#34453a;--bg:#131a15;--card:#1c261f;--dark:#3f8a41}}
*{box-sizing:border-box}
body{margin:0;font-family:Calibri,Arial,sans-serif;color:var(--ink);background:var(--bg)}
header{background:var(--dark);color:#fff;padding:16px 20px;display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap}
header h1{margin:0;font-family:Cambria,Georgia,serif;font-size:24px}
.live{font-size:13px;display:flex;align-items:center;gap:6px}
.dot{width:10px;height:10px;border-radius:50%;background:#9be29b}
.dot.off{background:#e8a09a}
main{max-width:1000px;margin:0 auto;padding:16px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px}
.card{background:var(--card);border-radius:14px;padding:16px;min-height:170px;display:flex;flex-direction:column}
.card h3{margin:0 0 10px;font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute)}
.big{font-family:Cambria,Georgia,serif;font-size:30px;font-weight:700;line-height:1.15;margin:auto 0}
.sub{font-size:13px;color:var(--mute);margin-top:8px}
.gauge{display:flex;align-items:center;justify-content:center;margin:auto 0}
.gauge svg{width:130px;height:130px}
.gauge text{font-family:Cambria,Georgia,serif;font-size:26px;font-weight:700;fill:var(--ink)}
.track{height:14px;border-radius:8px;background:var(--line);overflow:hidden;margin:10px 0 4px}
.fill{height:100%;width:0;border-radius:8px;background:var(--mild);transition:width .6s,background .3s}
.chip{display:inline-block;color:#fff;border-radius:30px;padding:8px 26px;font-weight:700;font-size:24px;margin:auto 0;align-self:flex-start;background:var(--none)}
.panel{background:var(--card);border-radius:14px;padding:16px;margin-top:14px}
.panel h3{margin:0 0 8px;font-family:Cambria,Georgia,serif;font-size:18px}
table{width:100%;border-collapse:collapse;font-size:14px}
td,th{padding:7px 6px;border-bottom:1px solid var(--line);text-align:left}
th{color:var(--mute);font-weight:600;font-size:12px;text-transform:uppercase}
.pill{color:#fff;border-radius:12px;padding:2px 10px;font-size:12px;font-weight:700}
.empty{color:var(--mute);padding:20px 0;text-align:center}
#chart{width:100%;height:160px}
</style></head><body>
<header><h1>Tomato Leaf Dashboard</h1>
<div class="live"><span class="dot" id="dot"></span><span id="status">connecting...</span></div></header>
<main>
<div class="grid">
  <div class="card"><h3>Disease</h3><div class="big" id="disease">-</div><div class="sub" id="when"></div></div>
  <div class="card"><h3>Detection confidence</h3>
    <div class="gauge"><svg viewBox="0 0 120 120">
      <circle cx="60" cy="60" r="50" fill="none" stroke="var(--line)" stroke-width="12"/>
      <circle id="ring" cx="60" cy="60" r="50" fill="none" stroke="var(--dark)" stroke-width="12" stroke-linecap="round"
        stroke-dasharray="0 314" transform="rotate(-90 60 60)" style="transition:stroke-dasharray .6s"/>
      <text id="conf" x="60" y="69" text-anchor="middle">-</text></svg></div></div>
  <div class="card"><h3>Severity</h3><div class="big" id="sev">-</div>
    <div class="track"><div class="fill" id="bar"></div></div>
    <div class="sub">% of leaf area with lesions</div></div>
  <div class="card"><h3>Severity level</h3><span class="chip" id="level">-</span></div>
</div>
<div class="panel"><h3>Severity trend (last readings)</h3><svg id="chart" viewBox="0 0 600 160" preserveAspectRatio="none"></svg></div>
<div class="panel"><h3>Recent results</h3>
<table><thead><tr><th>Time</th><th>Disease</th><th>Confidence</th><th>Severity</th><th>Level</th></tr></thead>
<tbody id="hist"></tbody></table><div class="empty" id="empty" style="display:none">No results yet - take a photo in the advisor app.</div></div>
</main>
<script>
const COL={Mild:'#4F9A4F',Moderate:'#D99A1E',Severe:'#C0392B',None:'#7A8A7A'};
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const lvl=l=>l==='None'?'Healthy':l;
function chart(rows){
  const svg=$('chart'), n=rows.length; let h='';
  for(const g of [0,25,50,75,100]){const y=150-g*1.4;
    h+='<line x1="30" x2="590" y1="'+y+'" y2="'+y+'" stroke="var(--line)"/><text x="2" y="'+(y+4)+'" font-size="10" fill="var(--mute)">'+g+'</text>';}
  if(n){
    const pts=rows.map((r,i)=>[30+(n===1?280:i*560/(n-1)),150-Math.min(r.severity,100)*1.4,r]);
    h+='<polyline fill="none" stroke="var(--dark)" stroke-width="2.5" points="'+pts.map(p=>p[0]+','+p[1]).join(' ')+'"/>';
    for(const p of pts)h+='<circle cx="'+p[0]+'" cy="'+p[1]+'" r="5" fill="'+(COL[p[2].level]||COL.None)+'"/>';
  }
  svg.innerHTML=h;
}
async function refresh(){
  try{
    const rows=await (await fetch('/api/data')).json();
    $('dot').className='dot'; $('status').textContent='live - updated '+new Date().toLocaleTimeString();
    $('empty').style.display=rows.length?'none':'block';
    if(rows.length){
      const r=rows[rows.length-1];
      $('disease').textContent=r.disease; $('when').textContent=r.time;
      const c=r.confidence;
      $('conf').textContent=c==null?'n/a':Math.round(c*100)+'%';
      $('ring').setAttribute('stroke-dasharray',(c==null?0:c*314)+' 314');
      $('sev').textContent=r.severity.toFixed(1)+'%';
      $('bar').style.width=Math.min(r.severity,100)+'%'; $('bar').style.background=COL[r.level]||COL.None;
      $('level').textContent=lvl(r.level); $('level').style.background=COL[r.level]||COL.None;
    }
    chart(rows);
    $('hist').innerHTML=rows.slice().reverse().map(r=>'<tr><td>'+esc(r.time.slice(5,16))+'</td><td>'+esc(r.disease)+'</td><td>'+
      (r.confidence==null?'n/a':Math.round(r.confidence*100)+'%')+'</td><td>'+r.severity.toFixed(1)+'%</td><td><span class="pill" style="background:'+
      (COL[r.level]||COL.None)+'">'+esc(lvl(r.level))+'</span></td></tr>').join('');
  }catch(e){$('dot').className='dot off'; $('status').textContent='cannot reach the Pi';}
}
refresh(); setInterval(refresh,3000);
</script></body></html>"""


if __name__ == "__main__":
    port = int(os.environ.get("DASH_PORT", "8000"))
    print("\nDashboard running. Open on your phone/laptop (same Wi-Fi / Pi hotspot):  http://<pi-address>:%d\n" % port)
    app.run(host="0.0.0.0", port=port, threaded=True)
