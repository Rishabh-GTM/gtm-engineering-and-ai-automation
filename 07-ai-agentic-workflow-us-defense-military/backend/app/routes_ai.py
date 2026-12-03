"""Endpoints for Cursor AI Agent workers. Worker API key only."""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import ValidationError
from sqlalchemy.orm import Session
from . import config, queue
from .auth import worker_key
from .db import get_db
from .models import Job, Opportunity, OpportunityLine, Document
from .schemas import ClaimRequest, ResultRequest, FailRequest, HeartbeatRequest, RESULT_SCHEMAS
from .storage import storage
from .workflow import audit, transition

router = APIRouter(prefix="/ai", tags=["AI workers (AI agent)"], dependencies=[Depends(worker_key)])


def job_out(j: Job) -> dict:
    return {"jobId": j.id, "type": j.type, "status": j.status, "attempt": j.attempts, "maxAttempts": j.max_attempts,
            "lockedUntil": j.locked_until, "idempotencyKey": j.idempotency_key, "payload": j.payload,
            "opportunityId": j.opportunity_id, "error": j.error}


@router.post("/jobs/claim", summary="Claim the next job (lease). 204 = nothing to do.")
def claim(body: ClaimRequest, db: Session = Depends(get_db)):
    job = queue.claim(db, body.workerId, body.types, body.leaseSeconds or config.DEFAULT_LEASE_SECONDS)
    if not job:
        return Response(status_code=204)
    return job_out(job)


@router.get("/jobs/{job_id}")
def get_job(job_id: int, db: Session = Depends(get_db)):
    j = db.get(Job, job_id)
    if not j:
        raise HTTPException(404)
    return job_out(j)


@router.post("/jobs/{job_id}/heartbeat", summary="Extend the lease while still working")
def heartbeat(job_id: int, body: HeartbeatRequest, db: Session = Depends(get_db)):
    job = queue.lock_owned(db, job_id, body.workerId, body.idempotencyKey)
    queue.heartbeat(db, job, body.workerId, body.extendSeconds)
    db.commit()
    return {"lockedUntil": job.locked_until}


@router.post("/jobs/{job_id}/result", summary="Submit JSON output; validated against the job type's schema")
def result(job_id: int, body: ResultRequest, db: Session = Depends(get_db)):
    job = queue.lock_owned(db, job_id, body.workerId, body.idempotencyKey)
    if job.status == "done":  # duplicate submit: idempotent no-op
        return {"jobId": job.id, "status": "done", "duplicate": True}
    queue._check_lease(job, body.workerId)
    try:
        parsed = RESULT_SCHEMAS[job.type].model_validate(body.output)
    except ValidationError as e:
        errs = [{"loc": list(x["loc"]), "msg": x["msg"]} for x in e.errors()]
        queue.fail_attempt(db, job, f"schema_invalid: {errs[:5]}", retryable=True)
        db.commit()
        raise HTTPException(422, {"error": "schema_invalid", "errors": errs, "jobStatus": job.status,
                                  "attemptsLeft": max(0, job.max_attempts - job.attempts)}) from e
    opp = db.get(Opportunity, job.opportunity_id)
    output = parsed.model_dump(mode="json", by_alias=True)
    if job.type == "extract":
        opp.draft, opp.draft_confirmed, opp.last_error = output, False, None
        db.query(OpportunityLine).filter_by(opportunity_id=opp.id).delete()
        for p in parsed.nsn_extract.nsn_part_number_pairs:
            db.add(OpportunityLine(opportunity_id=opp.id, nsn=p.nsn, part_number=p.part_number, quantity=p.quantity))
        if output.get("Client") and not opp.client:
            opp.client = output["Client"]
        if output.get("RFQ Number") and not opp.rfq_number:
            opp.rfq_number = output["RFQ Number"]
        transition(db, opp, "in_review", body.workerId, job=job.id)
    else:
        opp.prospectus, opp.last_error = output, None
        transition(db, opp, "gate_a_queue", body.workerId, job=job.id, prospectus="ready")
    job.status, job.result, job.finished_at = "done", output, datetime.now(timezone.utc)
    job.locked_until = None
    audit(db, body.workerId, "job_done", "job", job.id, durationMs=body.durationMs)
    db.commit()
    return {"jobId": job.id, "status": "done"}


@router.post("/jobs/{job_id}/fail", summary="Report failure. retryable=false (e.g. blocked, source_unreadable) stops retries.")
def fail(job_id: int, body: FailRequest, db: Session = Depends(get_db)):
    job = queue.lock_owned(db, job_id, body.workerId, body.idempotencyKey)
    queue._check_lease(job, body.workerId)
    queue.fail_attempt(db, job, body.error + (f": {body.detail}" if body.detail else ""), body.retryable)
    db.commit()
    return {"jobId": job.id, "status": job.status, "attempts": job.attempts}


@router.get("/documents/{doc_id}/download", summary="Raw source file for extraction workers")
def download(doc_id: int, db: Session = Depends(get_db)):
    d = db.get(Document, doc_id)
    if not d:
        raise HTTPException(404)
    return Response(storage.get(d.storage_key), media_type=d.content_type or "application/octet-stream",
                    headers={"Content-Disposition": f'attachment; filename="{d.filename}"'})
