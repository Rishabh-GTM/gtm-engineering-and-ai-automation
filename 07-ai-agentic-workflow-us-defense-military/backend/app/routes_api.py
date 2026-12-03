"""Endpoints for the Gate A frontend. Frontend API key only."""
import hashlib
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from . import config, queue
from .auth import frontend_key
from .db import get_db
from .models import Opportunity, OpportunityLine, Document, Job, Decision, Supplier, AuditLog
from .schemas import OpportunityCreate, DraftUpdate, DecisionIn, SupplierIn, OpportunityDraft
from .storage import storage
from .workflow import audit, transition, STATUSES, TRANSITIONS

router = APIRouter(prefix="/api", tags=["Frontend"])
MAX_UPLOAD = 50 * 1024 * 1024


def opp_out(o: Opportunity, db: Session, full=False) -> dict:
    d = {k: getattr(o, k) for k in ("id", "ga_code", "title", "client", "rfq_number", "due_date", "est_revenue",
                                    "status", "draft_confirmed", "last_error", "is_example", "created_at", "updated_at")}
    d["allowed_next"] = sorted(TRANSITIONS[o.status])
    d["has_prospectus"] = o.prospectus is not None
    if o.prospectus:
        d["band"] = o.prospectus.get("band")
        d["evidence_coverage"] = o.prospectus.get("evidenceCoveragePercentage")
    if full:
        d["draft"], d["prospectus"] = o.draft, o.prospectus
        d["lines"] = [{"nsn": l.nsn, "part_number": l.part_number, "quantity": l.quantity}
                      for l in db.query(OpportunityLine).filter_by(opportunity_id=o.id).order_by(OpportunityLine.id)]
        d["documents"] = [{"id": x.id, "filename": x.filename, "size_bytes": x.size_bytes, "sha256": x.sha256,
                           "doc_type": x.doc_type} for x in db.query(Document).filter_by(opportunity_id=o.id)]
        d["jobs"] = [{"id": j.id, "type": j.type, "status": j.status, "attempts": j.attempts, "error": j.error}
                     for j in db.query(Job).filter_by(opportunity_id=o.id).order_by(Job.id)]
        d["decisions"] = [{"decision": x.decision, "notes": x.notes, "decided_by": x.decided_by, "at": x.created_at}
                          for x in db.query(Decision).filter_by(opportunity_id=o.id).order_by(Decision.id)]
    return d


def get_opp(db: Session, oid: int, lock=False) -> Opportunity:
    q = db.query(Opportunity).filter_by(id=oid)
    o = (q.with_for_update() if lock else q).first()
    if not o:
        raise HTTPException(404, "opportunity not found")
    return o


@router.get("/meta/statuses")
def statuses(user: str = Depends(frontend_key)):
    return {"statuses": STATUSES, "transitions": {k: sorted(v) for k, v in TRANSITIONS.items()}}


@router.get("/opportunities")
def list_opps(status: str | None = None, q: str | None = None, user: str = Depends(frontend_key),
              db: Session = Depends(get_db)):
    qry = db.query(Opportunity)
    if status:
        qry = qry.filter(Opportunity.status == status)
    if q:
        qry = qry.filter(Opportunity.title.ilike(f"%{q}%") | Opportunity.client.ilike(f"%{q}%"))
    return [opp_out(o, db) for o in qry.order_by(Opportunity.id.desc()).limit(500)]


@router.get("/queue", summary="Gate A queue for reviewers")
def gate_a_queue(user: str = Depends(frontend_key), db: Session = Depends(get_db)):
    rows = db.query(Opportunity).filter(Opportunity.status.in_(["gate_a_queue", "prospectus_running"])) \
        .order_by(Opportunity.due_date.asc().nullslast()).all()
    return [opp_out(o, db) for o in rows]


@router.post("/opportunities", status_code=201)
def create_opp(body: OpportunityCreate, user: str = Depends(frontend_key), db: Session = Depends(get_db)):
    o = Opportunity(**body.model_dump(), status="intake")
    db.add(o)
    db.flush()
    o.ga_code = f"GA-{o.id:04d}"
    audit(db, user, "opportunity_created", "opportunity", o.id)
    db.commit()
    return opp_out(o, db, True)


@router.get("/opportunities/{oid}")
def read_opp(oid: int, user: str = Depends(frontend_key), db: Session = Depends(get_db)):
    return opp_out(get_opp(db, oid), db, True)


@router.post("/opportunities/{oid}/documents", status_code=201)
async def upload(oid: int, file: UploadFile = File(...), doc_type: str = Form("source"),
                 user: str = Depends(frontend_key), db: Session = Depends(get_db)):
    o = get_opp(db, oid)
    if o.status not in ("intake", "in_review"):
        raise HTTPException(409, f"cannot upload in status {o.status}")
    data = await file.read()
    if not data or len(data) > MAX_UPLOAD:
        raise HTTPException(413, "file empty or over 50 MB")
    key, sha = storage.put(file.filename or "upload", data)
    d = Document(opportunity_id=oid, filename=file.filename or "upload", content_type=file.content_type,
                 size_bytes=len(data), sha256=sha, storage_key=key, doc_type=doc_type)
    db.add(d)
    db.flush()
    audit(db, user, "document_uploaded", "document", d.id, opportunity_id=oid, sha256=sha, filename=d.filename)
    db.commit()
    return {"id": d.id, "filename": d.filename, "sha256": sha, "size_bytes": d.size_bytes}


@router.post("/opportunities/{oid}/extract", status_code=202, summary="Queue Doc-Extraction (AI agent)")
def extract(oid: int, user: str = Depends(frontend_key), db: Session = Depends(get_db)):
    o = get_opp(db, oid, lock=True)
    docs = db.query(Document).filter_by(opportunity_id=oid).order_by(Document.id).all()
    if not docs:
        raise HTTPException(409, "upload a document first")
    transition(db, o, "extracting", user)
    combo = hashlib.sha256("".join(d.sha256 for d in docs).encode()).hexdigest()[:32]
    payload = {"opportunityId": oid, "schemaVersion": "opportunity-draft/1",
               "documents": [{"id": d.id, "filename": d.filename, "sha256": d.sha256, "docType": d.doc_type,
                              "signedUrl": f"{config.PUBLIC_BASE_URL}/ai/documents/{d.id}/download"} for d in docs]}
    job = queue.enqueue(db, "extract", o, f"extract:{oid}:{combo}:v1", payload, user)
    db.commit()
    return {"jobId": job.id, "status": job.status, "message": "Runs on the server; you can leave this page."}


@router.put("/opportunities/{oid}/draft", summary="Human edits the extracted draft")
def edit_draft(oid: int, body: DraftUpdate, user: str = Depends(frontend_key), db: Session = Depends(get_db)):
    o = get_opp(db, oid, lock=True)
    if o.status != "in_review":
        raise HTTPException(409, "draft is editable only in in_review")
    try:
        parsed = OpportunityDraft.model_validate(body.draft)
    except Exception as e:
        raise HTTPException(422, str(e)) from e
    o.draft = parsed.model_dump(mode="json", by_alias=True)
    db.query(OpportunityLine).filter_by(opportunity_id=oid).delete()
    for p in parsed.nsn_extract.nsn_part_number_pairs:
        db.add(OpportunityLine(opportunity_id=oid, nsn=p.nsn, part_number=p.part_number, quantity=p.quantity))
    audit(db, user, "draft_edited", "opportunity", oid)
    db.commit()
    return opp_out(o, db, True)


@router.post("/opportunities/{oid}/confirm", summary="Human confirms draft -> Gate A queue")
def confirm(oid: int, user: str = Depends(frontend_key), db: Session = Depends(get_db)):
    o = get_opp(db, oid, lock=True)
    if not o.draft:
        raise HTTPException(409, "no draft to confirm")
    o.draft_confirmed = True
    transition(db, o, "gate_a_queue", user)
    db.commit()
    return opp_out(o, db)


@router.post("/opportunities/{oid}/prospectus", status_code=202, summary="Queue Digital Prospectus (AI agent + Client MCP)")
def prospectus(oid: int, user: str = Depends(frontend_key), db: Session = Depends(get_db)):
    o = get_opp(db, oid, lock=True)
    lines = db.query(OpportunityLine).filter_by(opportunity_id=oid).order_by(OpportunityLine.id).all()
    if not lines:
        raise HTTPException(409, "no NSN/part lines")
    transition(db, o, "prospectus_running", user)
    pairs = [{"nsn": l.nsn, "part_number": l.part_number, "quantity": l.quantity} for l in lines]
    h = hashlib.sha256(repr(pairs).encode()).hexdigest()[:32]
    payload = {"opportunityGateAId": oid, "nsn_part_number_pairs": pairs, "clientJobRef": f"client-job-{h}"}
    job = queue.enqueue(db, "prospectus", o, f"prospectus:{oid}:{h}:v1", payload, user)
    db.commit()
    return {"jobId": job.id, "status": job.status}


@router.post("/opportunities/{oid}/decision", summary="Gate A decision (human; AI is advisory)")
def decide(oid: int, body: DecisionIn, user: str = Depends(frontend_key), db: Session = Depends(get_db)):
    o = get_opp(db, oid, lock=True)
    if not o.prospectus:
        raise HTTPException(409, "prospectus required before a decision")
    transition(db, o, "decided", user, decision=body.decision)
    db.add(Decision(opportunity_id=oid, decision=body.decision, notes=body.notes, decided_by=user,
                    ai_band=o.prospectus.get("band")))
    db.commit()
    return opp_out(o, db, True)


@router.post("/opportunities/{oid}/handoff", summary="Hand off to the Client system of record after decision")
def handoff(oid: int, user: str = Depends(frontend_key), db: Session = Depends(get_db)):
    o = get_opp(db, oid, lock=True)
    transition(db, o, "handed_off", user)  # Integration point: push to the Client's system of record
    db.commit()
    return opp_out(o, db)


@router.post("/opportunities/{oid}/reopen")
def reopen(oid: int, user: str = Depends(frontend_key), db: Session = Depends(get_db)):
    o = get_opp(db, oid, lock=True)
    transition(db, o, "gate_a_queue", user, reason="reopen")
    db.commit()
    return opp_out(o, db)


@router.get("/jobs/{job_id}", summary="Poll job status")
def job_status(job_id: int, user: str = Depends(frontend_key), db: Session = Depends(get_db)):
    j = db.get(Job, job_id)
    if not j:
        raise HTTPException(404)
    return {"id": j.id, "type": j.type, "status": j.status, "attempts": j.attempts, "error": j.error,
            "opportunityId": j.opportunity_id, "createdAt": j.created_at, "finishedAt": j.finished_at}


@router.get("/suppliers")
def suppliers(user: str = Depends(frontend_key), db: Session = Depends(get_db)):
    return [{"id": s.id, "name": s.name, "cage": s.cage, "status": s.status,
             "on_time_delivery_pct": s.on_time_delivery_pct, "notes": s.notes, "is_example": s.is_example}
            for s in db.query(Supplier).order_by(Supplier.name)]


@router.post("/suppliers", status_code=201)
def add_supplier(body: SupplierIn, user: str = Depends(frontend_key), db: Session = Depends(get_db)):
    s = Supplier(**body.model_dump())
    db.add(s)
    db.flush()
    audit(db, user, "supplier_created", "supplier", s.id)
    db.commit()
    return {"id": s.id}


@router.get("/audit")
def audit_log(entity: str | None = None, entity_id: int | None = None, limit: int = 200,
              user: str = Depends(frontend_key), db: Session = Depends(get_db)):
    q = db.query(AuditLog)
    if entity:
        q = q.filter_by(entity=entity)
    if entity_id is not None:
        q = q.filter_by(entity_id=entity_id)
    return [{"id": a.id, "actor": a.actor, "action": a.action, "entity": a.entity, "entity_id": a.entity_id,
             "detail": a.detail, "at": a.created_at} for a in q.order_by(AuditLog.id.desc()).limit(min(limit, 1000))]
