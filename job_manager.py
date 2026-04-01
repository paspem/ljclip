import time
import threading
from datetime import datetime


class JobManager:
    def __init__(self):
        self._jobs = {}
        self._lock = threading.Lock()

    def create_job(self, job_id, url, options):
        with self._lock:
            self._jobs[job_id] = {
                "job_id": job_id,
                "url": url,
                "options": options,
                "status": "queued",
                "progress": 0,
                "stage": "Menunggu...",
                "clips": [],
                "error": None,
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "video_title": None,
                "video_duration": None,
                "thumbnail": None,
            }
        return self._jobs[job_id]

    def update(self, job_id, **kwargs):
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id].update(kwargs)
                self._jobs[job_id]["updated_at"] = datetime.now().isoformat()

    def get_job(self, job_id):
        with self._lock:
            return dict(self._jobs.get(job_id, {}))

    def list_jobs(self):
        with self._lock:
            return [dict(j) for j in self._jobs.values()]

    def add_clip(self, job_id, clip_info):
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id]["clips"].append(clip_info)
                self._jobs[job_id]["updated_at"] = datetime.now().isoformat()
