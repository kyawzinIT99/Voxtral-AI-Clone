#!/usr/bin/env python3
"""
app.py — Voxtral TTS Web UI (Flask)
=====================================
Local web interface for voice cloning.
Wraps voice_clone.py with a beautiful browser UI.

Start:  bash start.sh
Then open:  http://localhost:5050
"""

import os
import sys
import json
import time
import uuid
import queue
import threading
from pathlib import Path

from flask import (
    Flask, request, jsonify, send_file,
    render_template, Response, stream_with_context
)
from werkzeug.utils import secure_filename

# ── Add current dir to path so voice_clone.py is importable ─────────────────
sys.path.insert(0, str(Path(__file__).parent))

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024  # 100 MB upload limit

# ── Directories ──────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).parent
UPLOAD_DIR  = BASE_DIR / "uploads"
OUTPUT_DIR  = BASE_DIR / "output"
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

ALLOWED_AUDIO = {"mp3", "wav", "m4a", "ogg", "flac", "aac"}

# ── In-memory job store ──────────────────────────────────────────────────────
jobs: dict = {}          # job_id → {status, logs, files, error}
job_queues: dict = {}    # job_id → queue.Queue


def allowed_audio(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_AUDIO


# ════════════════════════════════════════════════════════════════════════════
#  ROUTES — Pages
# ════════════════════════════════════════════════════════════════════════════

@app.route("/")
def index():
    return render_template("index.html")


# ════════════════════════════════════════════════════════════════════════════
#  ROUTES — API
# ════════════════════════════════════════════════════════════════════════════

@app.route("/api/clone", methods=["POST"])
def api_clone():
    """
    Accepts multipart/form-data:
      - ref_audio  : audio file (MP3/WAV/M4A)
      - mode       : "single" | "batch"
      - text       : text string (single mode)
      - batch_text : newline-separated lines (batch mode)
      - device     : "auto" | "mps" | "cpu"
    Returns: { job_id }
    """
    if "ref_audio" not in request.files or not request.files["ref_audio"].filename:
        # Fallback to default v1.m4a if none provided
        default_ref = BASE_DIR / "v1.m4a"
        if not default_ref.exists():
            return jsonify({"error": "No reference audio uploaded and default track missing."}), 400
        ref_path = str(default_ref)
    else:
        ref_file = request.files["ref_audio"]
        if not allowed_audio(ref_file.filename):
            return jsonify({"error": f"Unsupported format. Use: {', '.join(sorted(ALLOWED_AUDIO))}"}), 400

        ref_name = f"{uuid.uuid4().hex}_{secure_filename(ref_file.filename)}"
        ref_path_obj = UPLOAD_DIR / ref_name
        ref_file.save(str(ref_path_obj))
        ref_path = str(ref_path_obj)

    mode       = request.form.get("mode", "single")
    text       = request.form.get("text", "").strip()
    batch_text = request.form.get("batch_text", "").strip()
    device     = request.form.get("device", "auto")

    if mode == "single" and not text:
        return jsonify({"error": "No text provided."}), 400
    if mode == "batch" and not batch_text:
        return jsonify({"error": "No batch text provided."}), 400

    job_id = uuid.uuid4().hex[:12]
    job_out_dir = OUTPUT_DIR / job_id
    job_out_dir.mkdir(exist_ok=True)

    jobs[job_id] = {
        "status":  "queued",
        "logs":    [],
        "files":   [],
        "error":   None,
        "mode":    mode,
        "created": time.time(),
    }
    job_queues[job_id] = queue.Queue()

    t = threading.Thread(
        target=_run_job,
        args=(job_id, str(ref_path), mode, text, batch_text, str(job_out_dir), device),
        daemon=True,
    )
    t.start()

    return jsonify({"job_id": job_id})


@app.route("/api/job/<job_id>")
def api_job_status(job_id):
    job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404

    files = []
    for f in sorted((OUTPUT_DIR / job_id).glob("*.mp3")):
        files.append({
            "name":    f.name,
            "size_kb": f.stat().st_size // 1024,
            "url":     f"/api/download/{job_id}/{f.name}",
        })

    return jsonify({
        "status": job["status"],
        "logs":   job["logs"],
        "files":  files,
        "error":  job["error"],
    })


@app.route("/api/stream/<job_id>")
def api_stream(job_id):
    """Server-Sent Events for live log streaming."""
    def generate():
        q = job_queues.get(job_id)
        if not q:
            yield f"data: {json.dumps({'error': 'Job not found'})}\n\n"
            return
        while True:
            try:
                msg = q.get(timeout=30)
                yield f"data: {json.dumps(msg)}\n\n"
                if msg.get("done"):
                    break
            except queue.Empty:
                yield 'data: {"ping": true}\n\n'

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.route("/api/download/<job_id>/<filename>")
def api_download(job_id, filename):
    safe = secure_filename(filename)
    path = OUTPUT_DIR / job_id / safe
    if not path.exists():
        return jsonify({"error": "File not found"}), 404
    return send_file(str(path), mimetype="audio/mpeg",
                     as_attachment=True, download_name=safe)


@app.route("/api/preview/<job_id>/<filename>")
def api_preview(job_id, filename):
    """Serve MP3 for in-browser playback (no download header)."""
    safe = secure_filename(filename)
    path = OUTPUT_DIR / job_id / safe
    if not path.exists():
        return jsonify({"error": "File not found"}), 404
    return send_file(str(path), mimetype="audio/mpeg")


@app.route("/api/download_all/<job_id>")
def api_download_all(job_id):
    import zipfile, io
    job_dir = OUTPUT_DIR / job_id
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for mp3 in sorted(job_dir.glob("*.mp3")):
            zf.write(mp3, mp3.name)
    buf.seek(0)
    return send_file(buf, mimetype="application/zip",
                     as_attachment=True,
                     download_name=f"voice_clone_{job_id}.zip")


@app.route("/api/history")
def api_history():
    result = []
    for job_id, job in sorted(jobs.items(), key=lambda x: -x[1]["created"]):
        job_dir = OUTPUT_DIR / job_id
        files = [f.name for f in sorted(job_dir.glob("*.mp3"))]
        result.append({
            "job_id":  job_id,
            "status":  job["status"],
            "mode":    job["mode"],
            "files":   files,
            "created": job["created"],
        })
    return jsonify(result)


# ════════════════════════════════════════════════════════════════════════════
#  WORKER THREAD
# ════════════════════════════════════════════════════════════════════════════

def _push(job_id: str, msg: dict):
    jobs[job_id]["logs"].append(msg)
    q = job_queues.get(job_id)
    if q:
        q.put(msg)


def _run_job(job_id, ref_path, mode, text, batch_text, out_dir, device_arg):
    jobs[job_id]["status"] = "running"
    _push(job_id, {"type": "info", "text": "Starting voice clone job..."})

    try:
        import torch

        device = "mps" if (device_arg == "auto" and torch.backends.mps.is_available()) \
                 else (device_arg if device_arg != "auto" else "cpu")
        _push(job_id, {"type": "ok", "text": f"Device: {device.upper()}"})

        from voice_clone import (
            load_audio_as_wav, load_voxtral,
            generate_speech, waveform_to_mp3, numpy_to_mp3,
        )

        _push(job_id, {"type": "info", "text": "Preparing reference audio..."})
        ref_wav = load_audio_as_wav(ref_path)
        _push(job_id, {"type": "ok", "text": "Reference audio ready"})

        _push(job_id, {"type": "info", "text": "Loading Voxtral model (first run ~8 GB download)..."})
        model, processor = load_voxtral(device, cache_dir=None)
        _push(job_id, {"type": "ok", "text": "Model loaded ✓"})

        lines = [text] if mode == "single" \
                else [l.strip() for l in batch_text.splitlines() if l.strip()]
        total = len(lines)
        _push(job_id, {"type": "info", "text": f"Generating {total} clip(s)..."})

        for i, line in enumerate(lines, start=1):
            _push(job_id, {
                "type": "progress", "current": i, "total": total,
                "text": f"[{i}/{total}] {line[:70]}{'…' if len(line) > 70 else ''}",
            })
            t0 = time.time()
            audio, sr = generate_speech(line, ref_wav, model, processor, device)
            elapsed = round(time.time() - t0, 1)

            fname    = f"{i:03d}.mp3" if total > 1 else "output.mp3"
            out_path = str(Path(out_dir) / fname)

            if hasattr(audio, "cpu") or hasattr(audio, "numpy"):
                waveform_to_mp3(audio, sr, out_path)
            else:
                numpy_to_mp3(audio, sr, out_path)

            _push(job_id, {
                "type": "file_ready", "file": fname,
                "job_id": job_id, "elapsed": elapsed,
                "url": f"/api/preview/{job_id}/{fname}",
                "download_url": f"/api/download/{job_id}/{fname}",
                "text": f"✓ {fname}  ({elapsed}s)",
            })

        if ref_wav != ref_path and os.path.exists(ref_wav):
            os.remove(ref_wav)

        jobs[job_id]["status"] = "done"
        _push(job_id, {
            "type": "ok", "done": True,
            "text": f"All {total} file(s) ready!",
            "zip_url": f"/api/download_all/{job_id}",
        })

    except Exception as e:
        import traceback
        jobs[job_id]["status"] = "error"
        jobs[job_id]["error"]  = str(e)
        _push(job_id, {
            "type": "error", "done": True,
            "text": str(e), "traceback": traceback.format_exc(),
        })


# ════════════════════════════════════════════════════════════════════════════
#  MAIN
# ════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("\n" + "━" * 44)
    print("  🎙  Voxtral TTS Web UI — fully local")
    print("  →  http://localhost:5050")
    print("━" * 44 + "\n")
    app.run(host="0.0.0.0", port=5050, debug=False, threaded=True)
