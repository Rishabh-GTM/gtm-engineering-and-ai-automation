"""Run a job grid against one or more gosom workers.

Each worker port gets its own thread and pulls from a shared queue. Status is
written to a JSON file after every state change, so a crashed or restarted run
picks up where it stopped and never re-scrapes a finished job.

Rules carried over from my batch runner:
- A job that finishes with an empty or near-empty CSV is retried once, then
  marked failed_permanent (Maps sometimes returns nothing on the first pass).
- If a worker stops answering, the run stops cleanly instead of spinning.
- A hard ceiling (max_time + 10 min) stops a stuck job from blocking the queue.
"""
from __future__ import annotations

import json
import queue
import threading
import time
from pathlib import Path
from typing import Dict, Iterable, List

from .gosom_client import GosomClient
from .job_grid import Job

MIN_CSV_BYTES = 1000
POLL_SECONDS = 20
DONE_STATES = {"downloaded", "failed_permanent", "skipped"}


class StatusFile:
    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.Lock()
        self.data: Dict[str, dict] = json.loads(path.read_text()) if path.exists() else {}

    def get(self, name: str) -> dict:
        return self.data.get(name, {})

    def update(self, name: str, **fields) -> None:
        with self.lock:
            rec = self.data.setdefault(name, {})
            rec.update(fields, ts=time.time())
            self.path.write_text(json.dumps(self.data, indent=1))


def _run_one(client: GosomClient, job: Job, settings: dict, raw_dir: Path, status: StatusFile) -> None:
    attempts = int(status.get(job.name).get("attempts", 0))
    while attempts < 2:
        attempts += 1
        job_settings = dict(settings)
        if job.radius_m:
            job_settings["radius_m"] = job.radius_m
        job_id = client.submit(job.name, job.keywords, job.lat, job.lon, job_settings)
        status.update(job.name, state="running", id=job_id, port=client.base_url, attempts=attempts)
        started = time.time()
        ceiling = int(job_settings.get("max_time_s", 600)) + 600
        state = None
        while time.time() - started < ceiling:
            time.sleep(POLL_SECONDS)
            state = client.status(job_id)
            if state in ("ok", "failed"):
                break
        if state != "ok":
            status.update(job.name, state="retry" if attempts < 2 else "failed_permanent",
                          job_status=state or "timeout")
            continue
        payload = client.download(job_id)
        if len(payload) <= MIN_CSV_BYTES:
            status.update(job.name, state="retry" if attempts < 2 else "failed_permanent",
                          job_status="empty", bytes=len(payload))
            continue
        out = raw_dir / f"{job.name}.csv"
        out.write_bytes(payload)
        status.update(job.name, state="downloaded", bytes=len(payload),
                      secs=int(time.time() - started), vertical=job.vertical, city=job.city, metro=job.metro)
        return


def run(jobs: Iterable[Job], ports: List[int], settings: dict, raw_dir: Path, status_path: Path) -> StatusFile:
    raw_dir.mkdir(parents=True, exist_ok=True)
    status = StatusFile(status_path)
    q: "queue.Queue[Job]" = queue.Queue()
    for job in jobs:
        if status.get(job.name).get("state") not in DONE_STATES:
            q.put(job)

    def worker(port: int) -> None:
        client = GosomClient(f"http://127.0.0.1:{port}")
        if not client.alive():
            print(f"worker {port} is not answering; skipping it", flush=True)
            return
        while True:
            try:
                job = q.get_nowait()
            except queue.Empty:
                return
            try:
                _run_one(client, job, settings, raw_dir, status)
                print(job.name, status.get(job.name).get("state"), flush=True)
            except Exception as exc:
                status.update(job.name, state="error", err=str(exc)[:300])
                print(job.name, "ERROR", exc, flush=True)

    threads = [threading.Thread(target=worker, args=(p,), daemon=True) for p in ports]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print("ALL_DONE", flush=True)
    return status
