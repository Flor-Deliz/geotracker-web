from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from pathlib import Path
import time, json, re, secrets

BASE = Path(__file__).resolve().parent
DEV_DIR = BASE / "devices"
DEV_DIR.mkdir(exist_ok=True)

# Guardamos solo el NOMBRE por device_id (sin token)
TOKENS_FILE = DEV_DIR / "tokens.json"  # { device_id: {"name": "Juan"} }
if TOKENS_FILE.exists():
    TOKENS = json.loads(TOKENS_FILE.read_text() or "{}")
else:
    TOKENS = {}

app = Flask(__name__, static_folder="static", template_folder="static")
CORS(app)

def save_tokens():
    TOKENS_FILE.write_text(json.dumps(TOKENS, ensure_ascii=False, indent=2))

def slugify_name(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_]+", "_", name.strip().lower()).strip("_")
    return s or "user"

def device_paths(device_id: str):
    d = DEV_DIR / device_id
    d.mkdir(exist_ok=True)
    return {"dir": d, "last": d / "last.json", "track": d / "track.json"}

@app.post("/api/register")
def register():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name","")).strip()
    if not name:
        return jsonify({"ok": False, "error": "name required"}), 400
    base = slugify_name(name)
    for _ in range(8):
        suffix = secrets.token_hex(2)  # 4 hex
        device_id = f"{base}_{suffix}"
        if device_id not in TOKENS:
            break
    TOKENS[device_id] = {"name": name}   # sin token
    save_tokens()
    device_paths(device_id)
    return jsonify({"ok": True, "device_id": device_id, "name": name})

@app.get("/devices")
def list_devices():
    items = [{"device_id": d, "name": v.get("name", d)} for d, v in TOKENS.items()]
    items.sort(key=lambda x: x["name"].lower())
    return jsonify(items)

@app.get("/devices/<device_id>/last.json")
def get_last(device_id):
    p = device_paths(device_id)["last"]
    if not p.exists(): return jsonify({"error":"not found"}), 404
    return send_from_directory(p.parent, p.name, mimetype="application/json")

@app.get("/devices/<device_id>/track.json")
def get_track(device_id):
    p = device_paths(device_id)["track"]
    if not p.exists(): return jsonify([])
    return send_from_directory(p.parent, p.name, mimetype="application/json")

@app.post("/api/position")
def api_position():
    data = request.get_json(silent=True) or {}
    device_id = str(data.get("device_id","")).strip()
    if not device_id:
        return jsonify({"ok": False, "error": "device_id required"}), 400
    rec = TOKENS.get(device_id, {"name": device_id})  # sin validación

    try:
        lat = float(data["lat"]); lon = float(data["lon"])
    except Exception:
        return jsonify({"ok": False, "error": "lat/lon required (float)"}), 400

    accuracy = float(data.get("accuracy", -1))
    speed = float(data.get("speed", -1))
    ts = int(data.get("ts", 0)) or int(time.time()*1000)

    p = device_paths(device_id)
    last = {"device_id": device_id, "name": rec.get("name", device_id),
            "lat": lat, "lon": lon, "accuracy": accuracy, "speed": speed, "ts": ts}
    p["last"].write_text(json.dumps(last, ensure_ascii=False))

    track = []
    if p["track"].exists():
        try: track = json.loads(p["track"].read_text() or "[]")
        except: track = []
    track.append(last)
    if len(track) > 20000: track = track[-20000:]
    p["track"].write_text(json.dumps(track, ensure_ascii=False))
    return jsonify({"ok": True})

# utilidades: CSV, limpiar, y servir /track.html en raíz
@app.get("/devices/<device_id>/track.csv")
def get_track_csv(device_id):
    p = device_paths(device_id)["track"]
    if not p.exists():
        return "device_id,ts,lat,lon,accuracy,speed\n", 200, {"Content-Type":"text/csv"}
    try: data = json.loads(p.read_text() or "[]")
    except: data = []
    lines = ["device_id,ts,lat,lon,accuracy,speed"]
    for r in data:
        lines.append(f'{device_id},{r.get("ts",0)},{r.get("lat",0)},{r.get("lon",0)},{r.get("accuracy",-1)},{r.get("speed",-1)}')
    return "\n".join(lines) + "\n", 200, {"Content-Type":"text/csv"}

@app.post("/devices/<device_id>/clear")
def clear_track(device_id):
    p = device_paths(device_id)["track"]
    if p.exists(): p.write_text("[]")
    return jsonify({"ok": True})

@app.get("/")
def index():
    return app.send_static_file("index.html")

@app.get("/<path:path>")
def static_passthrough(path):
    return app.send_static_file(path)
