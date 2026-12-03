"""Postgres job queue. Claims use FOR UPDATE SKIP LOCKED so many workers never get the same job."""
import hashlib
import hmac
import json
import logging
import threading
from datetime import datetime, timezone, timedelta
import httpx
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session
from . import config
from .models import Job, Opportunity
from .workflow import audit, transition

log = logging.getLogger("queue")

CLAIM_SQL = text("""
UPDATE jobs SET status='processing', locked_by=:worker, attempts=attempts+1,
       locked_until=now() + make_interval(secs => :lease), updated_at=now(), error=NULL
WHERE id = (
  SELECT id FROM jobs
  WHERE ((status='queued') OR (status='processing' AND locked_until < now() AND attempts < max_attempts))
    AND (CAST(:types AS text[]) IS NULL OR type = ANY(CAST(:types AS text[])))
  ORDER BY created_at, id
  FOR UPDATE SKIP LOCKED
  LIMIT 1)
RETURNING id
""")

# Leases that ran out on the last attempt become failed.
REAP_SQL = text("""
UPDATE jobs SET status='failed', error='lease_expired_max_attempts', finished_at=now(), updated_at=now()
WHERE status='processing' AND locked_until < now() AND attempts >= max_attempts
RETURNING id
""")


def _now():
    return datetime.now(timezone.utc)


def enqueue(db: Session, type_: str, opp: Opportunity, key: str, payload: dict, actor: str) -> Job:
    job = db.query(Job).filter_by(idempotency_key=key).first()
    if job:
        if job.status == "failed":  # same input re-requested after failure: run it again
            job.status, job.attempts, job.error, job.result, job.finished_at = "queued", 0, None, None, None
            job.payload = payload
            audit(db, actor, "job_requeued", "job", job.id)
            db.flush()
            _nudge(job)
        return job
    job = Job(type=type_, opportunity_id=opp.id, idempotency_key=key, payload=payload,
              max_attempts=config.MAX_ATTEMPTS)
    db.add(job)
    db.flush()
    audit(db, actor, "job_enqueued", "job", job.id, type=type_, opportunity_id=opp.id)
    _nudge(job)
    return job


def _nudge(job: Job):
    """Optional outbound webhook: only says 'jobs waiting'. The worker still claims through the queue."""
    if not config.JOB_WEBHOOK_URL:
        return
    body = json.dumps({"event": "jobs_waiting", "jobId": job.id, "type": job.type}).encode()
    headers = {"Content-Type": "application/json"}
    if config.JOB_WEBHOOK_SECRET:
        headers["X-Client-Signature"] = hmac.new(config.JOB_WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()

    def send():
        try:
            httpx.post(config.JOB_WEBHOOK_URL, content=body, headers=headers, timeout=5)
        except Exception as e:  # never break enqueue because the nudge failed
            log.warning("webhook nudge failed: %s", e)
    threading.Thread(target=send, daemon=True).start()


def reap(db: Session):
    ids = [r[0] for r in db.execute(REAP_SQL)]
    for jid in ids:
        _on_terminal_failure(db, db.get(Job, jid), "lease_expired_max_attempts")
    return ids


def claim(db: Session, worker: str, types: list[str] | None, lease: int) -> Job | None:
    reap(db)
    row = db.execute(CLAIM_SQL, {"worker": worker, "lease": lease, "types": types}).first()
    db.commit()
    if not row:
        return None
    job = db.get(Job, row[0])
    db.refresh(job)
    audit(db, worker, "job_claimed", "job", job.id, attempt=job.attempts)
    db.commit()
    return job


def lock_owned(db: Session, job_id: int, worker: str, key: str) -> Job:
    job = db.query(Job).filter_by(id=job_id).with_for_update().first()
    if not job:
        raise HTTPException(404, "job not found")
    if job.idempotency_key != key:
        raise HTTPException(409, "idempotencyKey does not match this job")
    return job


def _check_lease(job: Job, worker: str):
    if job.status != "processing" or job.locked_by != worker or (job.locked_until and job.locked_until < _now()):
        raise HTTPException(409, "job is not leased to this worker (lease expired or reassigned); stop, do not retry")


def fail_attempt(db: Session, job: Job, error: str, retryable: bool):
    job.error = error
    job.locked_by, job.locked_until = None, None
    if retryable and job.attempts < job.max_attempts:
        job.status = "queued"
        audit(db, "system", "job_retry", "job", job.id, error=error, attempt=job.attempts)
    else:
        job.status, job.finished_at = "failed", _now()
        audit(db, "system", "job_failed", "job", job.id, error=error)
        _on_terminal_failure(db, job, error)


def _on_terminal_failure(db: Session, job: Job, error: str):
    opp = db.get(Opportunity, job.opportunity_id)
    opp.last_error = f"{job.type}: {error}"
    if job.type == "extract" and opp.status == "extracting":
        transition(db, opp, "intake", "system", reason=error)
    elif job.type == "prospectus" and opp.status == "prospectus_running":
        transition(db, opp, "gate_a_queue", "system", reason=error)


def heartbeat(db: Session, job: Job, worker: str, secs: int):
    _check_lease(job, worker)
    job.locked_until = _now() + timedelta(seconds=secs)
