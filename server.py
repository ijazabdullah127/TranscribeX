"""
TranscribeX Web Server
Run: python server.py
Then open: http://localhost:5000
"""

import os
import sys
import json
import uuid
import threading
import time
from pathlib import Path

# ── Auto-install web deps ─────────────────────────────────────────────────────
def install_if_missing(packages):
    import subprocess
    for pkg in packages:
        module = pkg.split("==")[0].replace("-", "_")
        try:
            __import__(module)
        except ImportError:
            print(f"[Setup] Installing {pkg}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", pkg])

install_if_missing(["flask", "flask-cors", "faster-whisper", "av"])

from flask import Flask, request, jsonify, send_from_directory, send_file
from flask_cors import CORS

sys.path.insert(0, str(Path(__file__).parent))
from transcribe_engine import TranscribeX, SUPPORTED_FORMATS, MODEL_SIZES

# ── Config ───────────────────────────────────────────────────────────────────
UPLOAD_DIR = Path("uploads")
OUTPUT_DIR = Path("transcriptions")
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

MAX_FILE_MB = 2000  # 2 GB

# ── State ────────────────────────────────────────────────────────────────────
jobs = {}          # job_id → job dict
tx_instance = None
tx_lock = threading.Lock()

def get_tx(model_size="distil-large-v3"):
    global tx_instance
    with tx_lock:
        if tx_instance is None or tx_instance.model_size != model_size:
            tx_instance = TranscribeX(model_size=model_size)
    return tx_instance

# ── Flask app ────────────────────────────────────────────────────────────────
app = Flask(__name__, static_folder="static")
CORS(app)

# Serve the single-page UI
@app.route("/")
def index():
    return send_from_directory("static", "index.html")

@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory("static", filename)

# ── API: Upload ───────────────────────────────────────────────────────────────
@app.route("/api/upload", methods=["POST"])
def upload():
    files = request.files.getlist("files")
    if not files:
        return jsonify({"error": "No files uploaded"}), 400

    uploaded = []
    for f in files:
        suffix = Path(f.filename).suffix.lower()
        if suffix not in SUPPORTED_FORMATS:
            return jsonify({"error": f"Unsupported format: {f.filename}"}), 400
        uid = str(uuid.uuid4())[:8]
        safe_name = f"{uid}_{Path(f.filename).stem[:40]}{suffix}"
        save_path = UPLOAD_DIR / safe_name
        f.save(str(save_path))
        size_mb = save_path.stat().st_size / 1_000_000
        uploaded.append({
            "id": uid,
            "filename": f.filename,
            "saved_as": safe_name,
            "size_mb": round(size_mb, 2),
        })

    return jsonify({"files": uploaded})

# ── API: Start transcription job ──────────────────────────────────────────────
@app.route("/api/transcribe", methods=["POST"])
def start_transcribe():
    data = request.json or {}
    file_ids = data.get("file_ids", [])   # list of saved_as names
    formats = data.get("formats", ["txt", "srt"])
    model = data.get("model", "distil-large-v3")
    language = data.get("language", "en")

    if not file_ids:
        return jsonify({"error": "No files specified"}), 400

    paths = []
    for fname in file_ids:
        p = UPLOAD_DIR / fname
        if not p.exists():
            return jsonify({"error": f"File not found: {fname}"}), 404
        paths.append(str(p))

    job_id = str(uuid.uuid4())[:12]
    jobs[job_id] = {
        "id": job_id,
        "status": "queued",
        "progress": 0,
        "message": "Queued...",
        "files": file_ids,
        "results": [],
        "started_at": time.time(),
        "finished_at": None,
    }

    def run():
        jobs[job_id]["status"] = "running"

        def on_progress(pct, msg):
            jobs[job_id]["progress"] = pct
            jobs[job_id]["message"] = msg

        try:
            tx = get_tx(model)
            if len(paths) == 1:
                r = tx.transcribe(
                    paths[0],
                    output_formats=formats,
                    output_dir=str(OUTPUT_DIR),
                    language=language,
                    progress_callback=on_progress,
                )
                r["status"] = "success"
                # Build download links
                r["downloads"] = {
                    fmt: f"/api/download/{Path(path).name}"
                    for fmt, path in r.get("outputs", {}).items()
                }
                r.pop("segments", None)  # don't JSON serialize segment objects
                jobs[job_id]["results"] = [r]
            else:
                rs = tx.batch_transcribe(
                    paths,
                    output_formats=formats,
                    output_dir=str(OUTPUT_DIR),
                    language=language,
                    progress_callback=on_progress,
                )
                for r in rs:
                    if r.get("status") == "success":
                        r["downloads"] = {
                            fmt: f"/api/download/{Path(path).name}"
                            for fmt, path in r.get("outputs", {}).items()
                        }
                        r.pop("segments", None)
                jobs[job_id]["results"] = rs

            jobs[job_id]["status"] = "done"
            jobs[job_id]["progress"] = 100
            jobs[job_id]["message"] = "Transcription complete!"

        except Exception as e:
            jobs[job_id]["status"] = "error"
            jobs[job_id]["message"] = str(e)
        finally:
            jobs[job_id]["finished_at"] = time.time()

    threading.Thread(target=run, daemon=True).start()
    return jsonify({"job_id": job_id})

# ── API: Poll job status ──────────────────────────────────────────────────────
@app.route("/api/job/<job_id>")
def job_status(job_id):
    job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404

    # Serialise results safely
    safe = {k: v for k, v in job.items() if k != "results"}
    safe["results"] = []
    for r in job.get("results", []):
        safe_r = {k: v for k, v in r.items()
                  if k not in ("segments",) and not callable(v)}
        safe["results"].append(safe_r)
    return jsonify(safe)

# ── API: Download output file ─────────────────────────────────────────────────
@app.route("/api/download/<filename>")
def download(filename):
    p = OUTPUT_DIR / filename
    if not p.exists():
        return jsonify({"error": "File not found"}), 404
    return send_file(str(p), as_attachment=True, download_name=filename)

# ── API: List models ──────────────────────────────────────────────────────────
@app.route("/api/models")
def list_models():
    return jsonify({k: v for k, v in MODEL_SIZES.items()})

# ── API: Preview transcript text ──────────────────────────────────────────────
@app.route("/api/preview/<job_id>/<int:result_idx>")
def preview(job_id, result_idx):
    job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    results = job.get("results", [])
    if result_idx >= len(results):
        return jsonify({"error": "Result index out of range"}), 404
    r = results[result_idx]
    # Read txt output
    txt_path = r.get("outputs", {}).get("txt")
    if txt_path and Path(txt_path).exists():
        text = Path(txt_path).read_text(encoding="utf-8")
        return jsonify({"text": text})
    return jsonify({"text": r.get("plain_text", "")})

if __name__ == "__main__":
    print("\n" + "="*55)
    print("  TranscribeX Web Server")
    print("  Open: http://localhost:5000")
    print("="*55 + "\n")
    app.run(host="0.0.0.0", port=5000, debug=False)
