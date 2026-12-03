"""Opportunity status machine + audit helper."""
from fastapi import HTTPException
from sqlalchemy.orm import Session
from .models import Opportunity, AuditLog

STATUSES = ["intake", "extracting", "in_review", "gate_a_queue", "prospectus_running", "decided", "handed_off"]
TRANSITIONS: dict[str, set[str]] = {
    "intake": {"extracting"},
    "extracting": {"in_review", "intake"},          # intake = extraction failed for good
    "in_review": {"gate_a_queue", "extracting"},    # extracting = re-run extraction
    "gate_a_queue": {"prospectus_running", "decided", "in_review"},
    "prospectus_running": {"gate_a_queue"},         # prospectus done or failed -> back to queue
    "decided": {"handed_off", "gate_a_queue"},      # gate_a_queue = reopen
    "handed_off": set(),
}


def audit(db: Session, actor: str, action: str, entity: str, entity_id: int | None, **detail):
    db.add(AuditLog(actor=actor, action=action, entity=entity, entity_id=entity_id, detail=detail or None))


def transition(db: Session, opp: Opportunity, new: str, actor: str, **detail):
    if new not in TRANSITIONS[opp.status]:
        raise HTTPException(409, f"illegal status transition {opp.status} -> {new}")
    old, opp.status = opp.status, new
    audit(db, actor, "status_change", "opportunity", opp.id, frm=old, to=new, **detail)
