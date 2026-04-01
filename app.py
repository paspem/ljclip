import os
import json
import uuid
import threading
from flask import Flask, render_template, request, jsonify, send_from_directory
from core.processor import VideoProcessor
from core.job_manager import JobManager

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = "uploads"
app.config["OUTPUT_FOLDER"] = "outputs"

os.makedirs("uploads", exist_ok=True)
os.makedirs("outputs", exist_ok=True)
os.makedirs("logs", exist_ok=True)

job_manager = JobManager()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/process", methods=["POST"])
def process_video():
    data = request.get_json()
    youtube_url = data.get("url", "").strip()
    options = data.get("options", {})

    if not youtube_url:
        return jsonify({"error": "URL YouTube diperlukan"}), 400

    job_id = str(uuid.uuid4())[:8]
    job_manager.create_job(job_id, youtube_url, options)

    thread = threading.Thread(
        target=run_processing,
        args=(job_id, youtube_url, options),
        daemon=True,
    )
    thread.start()

    return jsonify({"job_id": job_id, "status": "started"})


def run_processing(job_id, url, options):
    processor = VideoProcessor(job_id, job_manager)
    processor.run(url, options)


@app.route("/api/status/<job_id>")
def get_status(job_id):
    job = job_manager.get_job(job_id)
    if not job:
        return jsonify({"error": "Job tidak ditemukan"}), 404
    return jsonify(job)


@app.route("/api/jobs")
def list_jobs():
    return jsonify(job_manager.list_jobs())


@app.route("/outputs/<path:filename>")
def serve_output(filename):
    return send_from_directory("outputs", filename)


@app.route("/api/download/<job_id>/<clip_name>")
def download_clip(job_id, clip_name):
    clip_dir = os.path.join("outputs", job_id)
    return send_from_directory(clip_dir, clip_name, as_attachment=True)


if __name__ == "__main__":
    print("🎬 YT AutoClipper berjalan di http://localhost:5000")
    app.run(debug=True, host="0.0.0.0", port=5000)
