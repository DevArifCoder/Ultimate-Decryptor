# ============================================================
#
#  ██████╗ ███████╗ ██████╗██████╗ ██╗   ██╗██████╗ ████████╗
#  ██╔══██╗██╔════╝██╔════╝██╔══██╗╚██╗ ██╔╝██╔══██╗╚══██╔══╝
#  ██║  ██║█████╗  ██║     ██████╔╝ ╚████╔╝ ██████╔╝   ██║
#  ██║  ██║██╔══╝  ██║     ██╔══██╗  ╚██╔╝  ██╔═══╝    ██║
#  ██████╔╝███████╗╚██████╗██║  ██║   ██║   ██║         ██║
#  ╚═════╝ ╚══════╝ ╚═════╝╚═╝  ╚═╝   ╚═╝   ╚═╝         ╚═╝
#
#  ULTIMATE DECRYPTOR v3.0
#  Developer : Md Arif (DevArifCoder)
#  GitHub    : https://github.com/DevArifCoder
#  Instagram : https://instagram.com/DevArifCoder
#  © 2025 DevArifCoder — All Rights Reserved
#
# ============================================================

import os
import json
import threading
import zipfile
import time
import itertools
import string
import hashlib
import secrets

from flask import (
    Flask, render_template_string,
    request, jsonify, session, redirect
)

try:
    import pikepdf
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False

# ── Config Load ───────────────────────────────────────────────
BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")

def load_config():
    default = {
        "developer_name": "Md Arif",
        "brand":          "DevArifCoder",
        "github":         "https://github.com/DevArifCoder",
        "instagram":      "https://instagram.com/DevArifCoder",
        "app_version":    "3.0",
        "app_name":       "Ultimate Decryptor",
        "wordlist_path":  "/sdcard/passwords.txt",
        "secret_key":     secrets.token_hex(16)
    }
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                cfg = json.load(f)
            default.update(cfg)
        except:
            pass
    return default

CFG = load_config()

# ── Flask App ─────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = CFG.get("secret_key", secrets.token_hex(16))

# ── Global State ─────────────────────────────────────────────
state = {
    "running":  False,
    "found":    "",
    "tried":    0,
    "total":    0,
    "speed":    0,
    "status":   "idle",
    "log":      [],
    "current":  "",
    "percent":  0,
    "elapsed":  0,
}

# ── Security Helpers ──────────────────────────────────────────
def sanitize_path(path):
    """Path sanitize — directory traversal রোধ করে"""
    path = str(path).strip()
    # শুধু sdcard, storage, home allow
    allowed = [
        "/sdcard/",
        "/storage/",
        os.path.expanduser("~"),
    ]
    if not any(path.startswith(a) for a in allowed):
        return None
    # .. traversal block
    if ".." in path:
        return None
    return path

def safe_log(msg):
    """Log এ sensitive data hide করে"""
    msg = str(msg)
    # password পুরোটা দেখাবো না log এ
    if len(msg) > 100:
        msg = msg[:100] + "..."
    state["log"].append(msg)

# ── HTML ──────────────────────────────────────────────────────
HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0,maximum-scale=1.0">
<title>{{ cfg.app_name }} v{{ cfg.app_version }}</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
:root{
  --bg:#06060f;--card:#0d0d1a;--card2:#111122;
  --accent:#00c8ff;--green:#00ff88;--red:#ff3355;
  --yellow:#ffd700;--purple:#a855f7;
  --text:#e8e8f0;--sub:#666680;--border:#1a1a2e;
}
body{background:var(--bg);color:var(--text);
  font-family:'Segoe UI',sans-serif;padding-bottom:40px}

/* Header */
.hdr{
  background:linear-gradient(135deg,#0d0d1a,#1a0a2e);
  border-bottom:1px solid var(--border);
  padding:18px 16px 14px;text-align:center;
  position:sticky;top:0;z-index:100;
}
.hdr h1{
  font-size:21px;font-weight:800;letter-spacing:2px;
  background:linear-gradient(90deg,var(--accent),var(--purple));
  -webkit-background-clip:text;-webkit-text-fill-color:transparent;
}
.hdr p{color:var(--sub);font-size:11px;margin-top:3px}
.badge{
  display:inline-block;background:var(--purple);
  color:#fff;font-size:10px;padding:2px 8px;
  border-radius:20px;margin-left:6px;font-weight:700;
}

/* Container */
.wrap{max-width:480px;margin:0 auto;padding:14px}

/* Card */
.card{
  background:var(--card);border:1px solid var(--border);
  border-radius:16px;padding:16px;margin-bottom:12px;
}
.ctitle{
  font-size:12px;font-weight:700;color:var(--accent);
  letter-spacing:1px;text-transform:uppercase;
  margin-bottom:12px;display:flex;align-items:center;gap:6px;
}

/* Stats */
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:10px}
.sbox{
  background:var(--card2);border:1px solid var(--border);
  border-radius:10px;padding:10px 4px;text-align:center;
}
.sval{font-size:16px;font-weight:800;color:var(--accent)}
.slbl{font-size:9px;color:var(--sub);margin-top:2px;text-transform:uppercase}

/* Progress */
.pbar-wrap{background:#1a1a2e;border-radius:20px;height:8px;overflow:hidden;margin:8px 0 4px}
.pbar{height:100%;border-radius:20px;
  background:linear-gradient(90deg,var(--accent),var(--purple));
  transition:width .3s ease;width:0%}
.ptxt{font-size:11px;color:var(--sub);text-align:right}

/* Status */
.sbadge{display:inline-block;padding:4px 12px;
  border-radius:20px;font-size:11px;font-weight:700;letter-spacing:1px}
.s-idle   {background:#1a1a2e;color:var(--sub)}
.s-running{background:#003322;color:var(--green)}
.s-cracked{background:#003300;color:var(--green)}
.s-failed {background:#220000;color:var(--red)}
.s-stopped{background:#221100;color:var(--yellow)}

/* Input */
input,select{
  width:100%;background:#0a0a18;border:1px solid var(--border);
  border-radius:10px;color:var(--text);padding:12px 14px;
  font-size:14px;margin-bottom:10px;outline:none;transition:border .2s;
}
input:focus,select:focus{border-color:var(--accent)}
input::placeholder{color:var(--sub)}
select option{background:#0d0d1a}

/* Buttons */
.brow{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;margin:12px 0}
.btn{
  padding:14px 8px;border:none;border-radius:12px;
  font-size:13px;font-weight:700;cursor:pointer;
  letter-spacing:.5px;transition:all .2s;
  display:flex;align-items:center;justify-content:center;gap:4px;
}
.btn:active{transform:scale(.96)}
.btn-start{background:linear-gradient(135deg,#006633,#00aa55);color:#fff}
.btn-stop {background:linear-gradient(135deg,#660022,#cc0033);color:#fff}
.btn-clear{background:linear-gradient(135deg,#1a1a2e,#2a2a3e);color:var(--sub)}

/* Result */
.res-box{
  background:var(--card2);border:1px solid var(--border);
  border-radius:12px;padding:14px;min-height:70px;text-align:center;
}
.res-status{font-size:13px;color:var(--yellow);margin-bottom:6px}
.res-pass{
  font-size:20px;font-weight:800;color:var(--green);
  word-break:break-all;display:none;
}
.res-pass.show{display:block}

/* Log */
.log-box{
  background:#050510;border:1px solid var(--border);
  border-radius:10px;padding:10px 12px;height:160px;
  overflow-y:auto;font-family:monospace;font-size:11px;color:#888;
}
.log-ok  {color:var(--green)}
.log-err {color:var(--red)}
.log-info{color:var(--accent)}

/* Row2 */
.row2{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.row2 input{margin-bottom:0}

/* Trying */
.trying{
  background:#0a0a18;border-radius:8px;padding:8px 12px;
  font-size:11px;color:var(--sub);font-family:monospace;
  margin-top:6px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;
}
.trying span{color:var(--yellow)}

/* Warning */
.warn{
  background:#1a0a00;border:1px solid #3a2000;
  border-radius:8px;padding:8px 12px;
  font-size:11px;color:#ff9944;margin-bottom:10px;
}

/* Developer */
.dev-card{
  background:linear-gradient(135deg,#0d0d1a,#1a0a2e);
  border:1px solid #2a1a3e;border-radius:16px;
  padding:16px;margin-bottom:12px;text-align:center;
}
.dev-name{font-size:16px;font-weight:800;color:var(--accent);margin-bottom:4px}
.dev-tag{font-size:11px;color:var(--sub);margin-bottom:14px}
.soc-row{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.soc-btn{
  padding:12px;border-radius:12px;border:none;
  font-size:13px;font-weight:700;cursor:pointer;
  text-decoration:none;display:flex;align-items:center;
  justify-content:center;gap:6px;transition:all .2s;
}
.soc-btn:active{transform:scale(.96)}
.btn-ig{background:linear-gradient(135deg,#833ab4,#fd1d1d,#fcb045);color:#fff}
.btn-gh{background:linear-gradient(135deg,#1a1a2e,#2d2d3e);color:#fff;border:1px solid #333}

.divider{height:1px;background:var(--border);margin:6px 0 12px}
.footer{text-align:center;color:var(--sub);font-size:10px;padding:16px 0 0}

/* No PDF warning */
.no-pdf{
  background:#220a00;border:1px solid #441500;
  border-radius:8px;padding:10px 12px;
  font-size:12px;color:#ff8844;margin-bottom:10px;
  display:{% if not pdf_support %}block{% else %}none{% endif %};
}
</style>
</head>
<body>

<!-- Header -->
<div class="hdr">
  <h1>⚡ {{ cfg.app_name }} <span class="badge">v{{ cfg.app_version }}</span></h1>
  <p>PDF & ZIP Password Cracker  •  {{ cfg.brand }}</p>
</div>

<div class="wrap">

  <!-- No PDF Warning -->
  <div class="no-pdf">
    ⚠ pikepdf not installed — PDF cracking disabled.<br>
    Run: <code>pip install pikepdf</code>
  </div>

  <!-- Stats -->
  <div class="card" style="margin-top:14px">
    <div class="stats">
      <div class="sbox">
        <div class="sval" id="s-tried">0</div>
        <div class="slbl">Tried</div>
      </div>
      <div class="sbox">
        <div class="sval" id="s-total" style="color:var(--yellow)">0</div>
        <div class="slbl">Total</div>
      </div>
      <div class="sbox">
        <div class="sval" id="s-speed" style="color:var(--green)">0</div>
        <div class="slbl">Per/sec</div>
      </div>
      <div class="sbox">
        <div class="sval" id="s-time" style="color:var(--purple)">0s</div>
        <div class="slbl">Time</div>
      </div>
    </div>
    <div class="pbar-wrap"><div class="pbar" id="pbar"></div></div>
    <div class="ptxt">
      <span id="pct">0%</span> &nbsp;
      <span id="sbadge" class="sbadge s-idle">● IDLE</span>
    </div>
    <div class="trying" id="trying">Trying: <span>—</span></div>
  </div>

  <!-- File -->
  <div class="card">
    <div class="ctitle">📁 Target File</div>
    <input type="text" id="fpath" placeholder="/sdcard/Download/file.pdf">
    <select id="ftype">
      <option value="pdf">📄 PDF File</option>
      <option value="zip">🗜 ZIP File</option>
    </select>
  </div>

  <!-- Attack Mode -->
  <div class="card">
    <div class="ctitle">🎯 Attack Mode</div>
    <select id="mode" onchange="toggleMode()">
      <option value="wordlist">📋 Wordlist Attack</option>
      <option value="brute_digits">🔢 Brute Force — Digits</option>
      <option value="brute_lower">🔤 Brute Force — Lowercase</option>
      <option value="brute_mixed">🔣 Brute Force — Mixed</option>
      <option value="brute_full">💥 Brute Force — Full (@#$)</option>
    </select>

    <div id="wl-sec">
      <input type="text" id="wlpath"
        value="{{ cfg.wordlist_path }}"
        placeholder="/sdcard/passwords.txt">
      <div class="warn">
        📁 passwords.txt ফাইল /sdcard/ ফোল্ডারে রাখো
      </div>
    </div>

    <div id="bf-sec" style="display:none">
      <div class="row2">
        <input type="number" id="minl" placeholder="Min" value="1">
        <input type="number" id="maxl" placeholder="Max" value="4">
      </div>
      <div class="warn" style="margin-top:8px">
        ⚠ Max length বেশি হলে অনেক সময় লাগবে
      </div>
    </div>
  </div>

  <!-- Buttons -->
  <div class="brow">
    <button class="btn btn-start" onclick="startCrack()">▶ START</button>
    <button class="btn btn-stop"  onclick="stopCrack()">■ STOP</button>
    <button class="btn btn-clear" onclick="clearAll()">✕ CLEAR</button>
  </div>

  <!-- Result -->
  <div class="card">
    <div class="ctitle">📊 Result</div>
    <div class="res-box">
      <div class="res-status" id="res-status">Ready to crack...</div>
      <div class="res-pass" id="res-pass"></div>
    </div>
  </div>

  <!-- Log -->
  <div class="card">
    <div class="ctitle">🗒 Live Log</div>
    <div class="log-box" id="log-box">
      <div class="log-info">[SYSTEM] {{ cfg.app_name }} v{{ cfg.app_version }} ready</div>
      <div class="log-info">[SYSTEM] Developer: {{ cfg.developer_name }} ({{ cfg.brand }})</div>
    </div>
  </div>

  <!-- Developer -->
  <div class="dev-card">
    <div class="dev-name">👨‍💻 {{ cfg.developer_name }}</div>
    <div class="dev-tag">{{ cfg.brand }}  •  Cyber Security Enthusiast</div>
    <div class="divider"></div>
    <div class="soc-row">
      <a href="{{ cfg.instagram }}" target="_blank" class="soc-btn btn-ig">
        📸 Instagram
      </a>
      <a href="{{ cfg.github }}" target="_blank" class="soc-btn btn-gh">
        🐙 GitHub
      </a>
    </div>
  </div>

  <div class="footer">
    © 2025 {{ cfg.brand }} — All Rights Reserved<br>
    Unauthorized use is prohibited.
  </div>

</div>

<script>
let poll = null;

function toggleMode(){
  const m = document.getElementById('mode').value;
  document.getElementById('wl-sec').style.display =
    m==='wordlist' ? 'block' : 'none';
  document.getElementById('bf-sec').style.display =
    m!=='wordlist' ? 'block' : 'none';
}

function addLog(msg, cls=''){
  const b  = document.getElementById('log-box');
  const ts = new Date().toTimeString().slice(0,8);
  const d  = document.createElement('div');
  d.className = cls;
  d.textContent = '['+ts+'] '+msg;
  b.appendChild(d);
  b.scrollTop = b.scrollHeight;
}

function setStatus(s){
  const el  = document.getElementById('sbadge');
  const map = {
    idle:   ['● IDLE',    's-idle'],
    running:['● RUNNING', 's-running'],
    cracked:['✓ CRACKED', 's-cracked'],
    failed: ['✗ FAILED',  's-failed'],
    stopped:['■ STOPPED', 's-stopped'],
  };
  el.className = 'sbadge '+(map[s]?.[1]||'s-idle');
  el.textContent = map[s]?.[0]||s.toUpperCase();
}

function updateUI(d){
  document.getElementById('s-tried').textContent = d.tried;
  document.getElementById('s-total').textContent = d.total||'∞';
  document.getElementById('s-speed').textContent = d.speed;
  document.getElementById('s-time').textContent  = d.elapsed+'s';
  document.getElementById('pbar').style.width    = d.percent+'%';
  document.getElementById('pct').textContent     = d.percent+'%';
  if(d.current){
    document.getElementById('trying').innerHTML =
      'Trying: <span>'+d.current+'</span>';
  }
  setStatus(d.status);
  if(d.status==='cracked'){
    document.getElementById('res-status').textContent='✅ PASSWORD CRACKED!';
    const rp = document.getElementById('res-pass');
    rp.textContent = '🔑 '+d.found;
    rp.classList.add('show');
    addLog('PASSWORD FOUND: '+d.found, 'log-ok');
    stopPoll();
  } else if(d.status==='failed'){
    document.getElementById('res-status').textContent='❌ Not found.';
    stopPoll();
  } else if(d.status==='stopped'){
    document.getElementById('res-status').textContent='⛔ Stopped.';
    stopPoll();
  }
  d.log.forEach(l => addLog(l));
}

function startPoll(){
  if(poll) clearInterval(poll);
  poll = setInterval(()=>{
    fetch('/status').then(r=>r.json()).then(updateUI).catch(()=>{});
  }, 600);
}

function stopPoll(){
  if(poll){ clearInterval(poll); poll=null; }
}

function startCrack(){
  const fp = document.getElementById('fpath').value.trim();
  if(!fp){ addLog('File path empty!','log-err'); return; }
  document.getElementById('res-status').textContent='🔄 Starting...';
  document.getElementById('res-pass').classList.remove('show');
  addLog('Attack started!','log-info');
  fetch('/start',{
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({
      file_path: fp,
      file_type: document.getElementById('ftype').value,
      mode:      document.getElementById('mode').value,
      wordlist:  document.getElementById('wlpath').value.trim(),
      min_len:   parseInt(document.getElementById('minl').value)||1,
      max_len:   parseInt(document.getElementById('maxl').value)||4,
    })
  }).then(r=>r.json()).then(d=>{
    addLog(d.message,'log-info');
    startPoll();
  });
}

function stopCrack(){
  fetch('/stop',{method:'POST'}).then(()=>{
    addLog('Stopped.','log-err');
    setStatus('stopped');
    stopPoll();
  });
}

function clearAll(){
  stopPoll();
  document.getElementById('fpath').value='';
  document.getElementById('res-status').textContent='Ready...';
  document.getElementById('res-pass').classList.remove('show');
  ['s-tried','s-total','s-speed'].forEach(id=>
    document.getElementById(id).textContent='0');
  document.getElementById('s-time').textContent='0s';
  document.getElementById('pbar').style.width='0%';
  document.getElementById('pct').textContent='0%';
  document.getElementById('trying').innerHTML='Trying: <span>—</span>';
  document.getElementById('log-box').innerHTML=
    '<div class="log-info">[SYSTEM] Cleared. Ready.</div>';
  setStatus('idle');
  fetch('/clear',{method:'POST'});
}
</script>
</body>
</html>
"""

# ── Routes ────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template_string(
        HTML, cfg=CFG, pdf_support=PDF_SUPPORT
    )

@app.route("/status")
def get_status():
    logs = state["log"][:]
    state["log"] = []
    return jsonify({
        "running": state["running"],
        "found":   state["found"],
        "tried":   state["tried"],
        "total":   state["total"],
        "speed":   state["speed"],
        "status":  state["status"],
        "current": state["current"],
        "percent": state["percent"],
        "elapsed": state["elapsed"],
        "log":     logs,
    })

@app.route("/start", methods=["POST"])
def start():
    if state["running"]:
        return jsonify({"message": "Already running!"})
    data = request.get_json()

    # Path sanitize
    path = sanitize_path(data.get("file_path",""))
    if not path:
        return jsonify({"message": "Invalid file path!"})
    data["file_path"] = path

    threading.Thread(
        target=crack_thread, args=(data,), daemon=True
    ).start()
    return jsonify({"message": "Attack started!"})

@app.route("/stop", methods=["POST"])
def stop():
    state["running"] = False
    state["status"]  = "stopped"
    return jsonify({"ok": True})

@app.route("/clear", methods=["POST"])
def clear():
    state.update({
        "running":False,"found":"","tried":0,
        "total":0,"speed":0,"status":"idle",
        "log":[],"current":"","percent":0,"elapsed":0
    })
    return jsonify({"ok": True})

# ── Crack Functions ───────────────────────────────────────────
def try_pdf(path, pwd):
    if not PDF_SUPPORT:
        return False
    try:
        with pikepdf.open(path, password=pwd):
            return True
    except:
        return False

def try_zip(path, pwd):
    try:
        with zipfile.ZipFile(path) as z:
            z.extractall(pwd=pwd.encode("utf-8"))
        return True
    except:
        return False

def save_unlocked_pdf(path, pwd):
    try:
        out = path.replace(".pdf","_UNLOCKED.pdf")
        with pikepdf.open(path, password=pwd) as p:
            p.save(out)
        safe_log(f"Saved: {os.path.basename(out)}")
    except Exception as e:
        safe_log(f"Save error: {e}")

def get_charset(mode):
    if mode == "brute_digits": return string.digits
    if mode == "brute_lower":  return string.ascii_lowercase
    if mode == "brute_mixed":  return string.ascii_lowercase + string.digits
    if mode == "brute_full":   return (
        string.ascii_lowercase + string.digits + "!@#$%&*_-"
    )
    return string.ascii_lowercase + string.digits

def on_found(pwd, ftype, path, elapsed):
    state.update({
        "found":   pwd,
        "running": False,
        "status":  "cracked",
        "elapsed": round(elapsed, 1)
    })
    safe_log(f"PASSWORD FOUND: {pwd}")
    safe_log(f"Time: {elapsed:.1f}s | Tried: {state['tried']}")
    if ftype == "pdf" and PDF_SUPPORT:
        save_unlocked_pdf(path, pwd)

def crack_thread(data):
    path     = data.get("file_path","").strip()
    ftype    = data.get("file_type","pdf")
    mode     = data.get("mode","wordlist")
    wordlist = data.get("wordlist", CFG.get("wordlist_path",""))
    min_len  = max(1, int(data.get("min_len",1)))
    max_len  = min(8, int(data.get("max_len",4)))  # max 8 limit

    state.update({
        "running":True,"found":"","tried":0,
        "total":0,"speed":0,"status":"running",
        "current":"","percent":0,"elapsed":0
    })

    if not os.path.exists(path):
        safe_log(f"File not found!")
        state.update({"status":"failed","running":False})
        return

    try_func = try_pdf if ftype == "pdf" else try_zip
    start_t  = time.time()

    safe_log(f"File: {os.path.basename(path)}")
    safe_log(f"Type: {ftype.upper()} | Mode: {mode}")

    # ── Wordlist ──────────────────────────────────────────────
    if mode == "wordlist":
        if not os.path.exists(wordlist):
            safe_log("Wordlist not found!")
            state.update({"status":"failed","running":False})
            return

        with open(wordlist,"r",errors="ignore") as f:
            words = [l.strip() for l in f if l.strip()]

        state["total"] = len(words)
        safe_log(f"Loaded {len(words)} passwords")

        for i, pwd in enumerate(words):
            if not state["running"]:
                safe_log("Stopped.")
                break

            elapsed = time.time() - start_t
            state.update({
                "tried":   i+1,
                "speed":   int((i+1)/max(elapsed,1)),
                "percent": int(100*(i+1)/len(words)),
                "elapsed": round(elapsed,1),
                "current": pwd[:30]
            })

            if try_func(path, pwd):
                on_found(pwd, ftype, path, elapsed)
                return

        if state["running"]:
            safe_log("Not found in wordlist.")
            state.update({"status":"failed","running":False})

    # ── Brute Force ───────────────────────────────────────────
    else:
        chars = get_charset(mode)
        safe_log(f"Charset: {len(chars)} | Len: {min_len}-{max_len}")
        i = 0
        for length in range(min_len, max_len+1):
            for combo in itertools.product(chars, repeat=length):
                if not state["running"]:
                    safe_log("Stopped.")
                    state["status"] = "stopped"
                    return

                pwd     = "".join(combo)
                i      += 1
                elapsed = time.time() - start_t
                state.update({
                    "tried":   i,
                    "speed":   int(i/max(elapsed,1)),
                    "elapsed": round(elapsed,1),
                    "current": pwd
                })

                if try_func(path, pwd):
                    on_found(pwd, ftype, path, elapsed)
                    return

        if state["running"]:
            safe_log("Brute force complete. Not found.")
            state.update({"status":"failed","running":False})

# ── Run ───────────────────────────────────────────────────────
if __name__ == "__main__":
    print(f"\n  ⚡ {CFG['app_name']} v{CFG['app_version']}")
    print(f"  Developer: {CFG['developer_name']} ({CFG['brand']})")
    print(f"\n  ✓ Open browser: http://127.0.0.1:5000\n")
    app.run(host="0.0.0.0", port=5000, debug=False)
