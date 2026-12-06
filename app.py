"""
app.py - Phase 4: a small web server for the Raspberry Pi. No screen needed.

A phone on the same Wi-Fi (or the Pi's own hotspot) opens  http://<pi-address>:5000 ,
takes or picks a leaf photo, and the SAME page shows the result: lesion overlay, disease,
severity level, advice. Everything stays on the local network (no internet needed).

    pip install flask opencv-python-headless numpy
    python3 app.py

Each result is also printed as one line in the terminal and appended to results_log.csv.
"""
import base64
import csv
import datetime
import os
import socket
import subprocess
import threading

import cv2
import numpy as np
from flask import Flask, jsonify, render_template_string, request

import advice
from analyze import DEMO_MODE, analyze

HERE = os.path.dirname(os.path.abspath(__file__))
UPLOADS = os.path.join(HERE, "uploads")
LOG = os.path.join(HERE, "results_log.csv")
os.makedirs(UPLOADS, exist_ok=True)
LOG_FIELDS = ["time", "mode", "disease", "confidence", "level", "severity_index", "advice", "photo"]
_lock = threading.Lock()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # 20 MB per photo


def log_result(res, photo_name):
    row = {
        "time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "mode": res["mode"], "disease": res["disease"],
        "confidence": "" if res["confidence"] is None else "%.3f" % res["confidence"],
        "level": res["level"], "severity_index": res["severity_index"],
        "advice": res["advice"], "photo": photo_name,
    }
    with _lock:
        new = not os.path.exists(LOG)
        with open(LOG, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=LOG_FIELDS)
            if new:
                w.writeheader()
            w.writerow(row)
    conf = "" if res["confidence"] is None else " | conf %.0f%%" % (100 * res["confidence"])
    print("%s | %s | %s | index %.1f%%%s%s" % (
        row["time"], res["disease"], res["level"], res["severity_index"], conf,
        " | DEMO" if res["mode"] == "demo" else ""), flush=True)


@app.route("/")
def index():
    return render_template_string(PAGE, demo=DEMO_MODE, classes=advice.ALL_CLASSES)


@app.route("/analyze", methods=["POST"])
def analyze_route():
    f = request.files.get("photo")
    if f is None:
        return jsonify(error="No photo received."), 400
    data = np.frombuffer(f.read(), np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if img is None:
        return jsonify(error="That file could not be read as an image."), 400
    demo_label = request.form.get("demo_label") or None
    if demo_label:  # drop-down gives canonical keys; map to a class-like label
        demo_label = next((n for k, n in advice.ALL_CLASSES if k == demo_label), demo_label)
    res = analyze(img, demo_label=demo_label)

    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    photo_name = stamp + ".jpg"
    cv2.imwrite(os.path.join(UPLOADS, photo_name), img)
    cv2.imwrite(os.path.join(UPLOADS, stamp + "_overlay.jpg"), res["overlay"])
    log_result(res, photo_name)

    ok, jpg = cv2.imencode(".jpg", res["overlay"], [cv2.IMWRITE_JPEG_QUALITY, 85])
    out = {k: v for k, v in res.items() if k != "overlay"}
    out["overlay"] = "data:image/jpeg;base64," + base64.b64encode(jpg.tobytes()).decode("ascii")
    return jsonify(out)


@app.route("/history")
def history():
    rows = []
    if os.path.exists(LOG):
        with _lock, open(LOG, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    return jsonify(rows[-10:][::-1])


def local_addresses():
    ips = []
    try:
        out = subprocess.check_output(["hostname", "-I"], timeout=2).decode().split()
        ips = [i for i in out if "." in i]
    except Exception:
        pass
    if not ips:
        try:
            ips = [socket.gethostbyname(socket.gethostname())]
        except Exception:
            ips = []
    return ips


PAGE = """<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tomato Leaf Advisor</title>
<style>
:root{--dark:#2C5F2D;--pale:#EEF4EA;--ink:#1E2B1E;--mild:#4F9A4F;--mod:#D99A1E;--sev:#C0392B;--none:#7A8A7A}
*{box-sizing:border-box}
body{margin:0;font-family:Calibri,Arial,sans-serif;color:var(--ink);background:#fff}
header{background:var(--dark);color:#fff;padding:18px 16px}
header h1{margin:0;font-family:Cambria,Georgia,serif;font-size:22px}
header p{margin:4px 0 0;font-size:13px;opacity:.9}
main{max-width:560px;margin:0 auto;padding:14px}
.btns{display:flex;gap:10px}
label.btn,button.btn{flex:1;text-align:center;background:var(--dark);color:#fff;border:0;border-radius:10px;
  padding:14px 8px;font-size:16px;font-weight:600;cursor:pointer}
label.btn.alt{background:var(--pale);color:var(--dark)}
input[type=file]{display:none}
select{width:100%;padding:10px;font-size:15px;border:1px solid #b9cdb4;border-radius:8px;margin:10px 0}
.tip{font-size:13px;color:#4A6B4B;margin:10px 0}
.demo{background:#FFF4D6;border-radius:8px;padding:8px 10px;font-size:13px;margin:10px 0}
#preview,#overlay{width:100%;border-radius:10px;margin-top:10px;display:none}
.card{background:var(--pale);border-radius:12px;padding:14px;margin-top:12px;display:none}
.chip{display:inline-block;color:#fff;border-radius:20px;padding:4px 14px;font-weight:700;font-size:15px}
h2{margin:0 0 6px;font-family:Cambria,Georgia,serif;font-size:22px}
.row{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:6px 0}
.small{font-size:13px;color:#4A6B4B}
.note{font-size:13px;background:#fff;border-left:4px solid var(--mod);padding:6px 8px;margin-top:8px;border-radius:4px}
.footer{font-size:12px;color:#5d6e5d;margin-top:10px}
table{width:100%;border-collapse:collapse;font-size:13px;margin-top:6px}
td,th{padding:5px 4px;border-bottom:1px solid #dbe6d6;text-align:left}
#err{color:var(--sev);margin-top:10px;font-weight:600}
.spin{display:none;margin:12px 0;color:var(--dark);font-weight:600}
</style></head><body>
<header><h1>Tomato Leaf Advisor</h1><p>Works offline on the Raspberry Pi - photos stay on your local network</p></header>
<main>
{% if demo %}
<div class="demo"><b>DEMO MODE</b> - no trained model is connected yet. Pick the disease yourself to test
the severity and advice steps.
<select id="demo_label">{% for k, n in classes %}<option value="{{k}}">{{n}}</option>{% endfor %}</select></div>
{% endif %}
<div class="btns">
  <label class="btn">Take photo<input id="cam" type="file" accept="image/*" capture="environment"></label>
  <label class="btn alt">Choose photo<input id="gal" type="file" accept="image/*"></label>
</div>
<p class="tip">Best results: one leaf, plain background, good light, leaf fills most of the photo.</p>
<div class="spin" id="spin">Analysing...</div>
<div id="err"></div>
<img id="preview" alt="chosen photo">
<div class="card" id="result">
  <img id="overlay" alt="lesions marked in red">
  <p class="small" style="margin:6px 0 0">Red = detected lesion area</p>
  <h2 id="disease"></h2>
  <div class="row"><span class="chip" id="level"></span><span id="index" class="small"></span><span id="conf" class="small"></span></div>
  <p id="advice" style="font-size:16px;line-height:1.35"></p>
  <div id="notes"></div>
  <p class="footer" id="footer"></p>
</div>
<h3 style="margin:18px 0 0;font-family:Cambria,Georgia,serif">Recent results</h3>
<table><thead><tr><th>Time</th><th>Disease</th><th>Level</th></tr></thead><tbody id="hist"></tbody></table>
</main>
<script>
const COLORS={Mild:'var(--mild)',Moderate:'var(--mod)',Severe:'var(--sev)',None:'var(--none)'};
function esc(s){return String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}
async function send(file){
  if(!file) return;
  document.getElementById('err').textContent='';
  document.getElementById('result').style.display='none';
  const prev=document.getElementById('preview'); prev.src=URL.createObjectURL(file); prev.style.display='block';
  document.getElementById('spin').style.display='block';
  const fd=new FormData(); fd.append('photo',file);
  const sel=document.getElementById('demo_label'); if(sel) fd.append('demo_label',sel.value);
  try{
    const r=await fetch('/analyze',{method:'POST',body:fd}); const j=await r.json();
    if(!r.ok){document.getElementById('err').textContent=j.error||'Something went wrong.';return;}
    prev.style.display='none';
    document.getElementById('overlay').src=j.overlay; document.getElementById('overlay').style.display='block';
    document.getElementById('disease').textContent=j.disease+(j.mode==='demo'?' (demo choice)':'');
    const lv=document.getElementById('level'); lv.textContent=j.level==='None'?'Healthy':j.level; lv.style.background=COLORS[j.level]||'var(--none)';
    document.getElementById('index').textContent=j.level==='None'?'':'severity index '+j.severity_index;
    document.getElementById('conf').textContent=(j.confidence==null)?'':'confidence '+Math.round(100*j.confidence)+'%';
    document.getElementById('advice').textContent=j.advice;
    document.getElementById('notes').innerHTML=j.notes.map(n=>'<div class="note">'+esc(n)+'</div>').join('');
    document.getElementById('footer').textContent=j.footer;
    document.getElementById('result').style.display='block';
    loadHistory();
  }catch(e){document.getElementById('err').textContent='Could not reach the Pi. Check you are on its Wi-Fi.';}
  finally{document.getElementById('spin').style.display='none';}
}
async function loadHistory(){
  try{const r=await fetch('/history'); const rows=await r.json();
    document.getElementById('hist').innerHTML=rows.map(x=>'<tr><td>'+esc(x.time.slice(5,16))+'</td><td>'+esc(x.disease)+'</td><td>'+esc(x.level)+'</td></tr>').join('');}catch(e){}
}
document.getElementById('cam').addEventListener('change',e=>send(e.target.files[0]));
document.getElementById('gal').addEventListener('change',e=>send(e.target.files[0]));
loadHistory();
</script></body></html>"""


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    print("\nTomato Leaf Advisor is running. Open one of these on your phone (same Wi-Fi / Pi hotspot):")
    urls = ["http://%s:%d" % (ip, port) for ip in local_addresses()] or ["http://<pi-address>:%d" % port]
    for u in urls:
        print("   ", u)
    try:  # optional QR code in the terminal:  pip install qrcode
        import qrcode
        qr = qrcode.QRCode(border=1)
        qr.add_data(urls[0])
        qr.print_ascii(invert=True)
    except Exception:
        pass
    print("DEMO MODE: no classifier connected (edit classifier.py)\n" if DEMO_MODE else "")
    app.run(host="0.0.0.0", port=port, threaded=True)
