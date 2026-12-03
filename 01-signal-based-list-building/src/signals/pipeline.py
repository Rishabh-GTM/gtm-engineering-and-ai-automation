"""Signal -> score -> route -> CRM. One function, called by every webhook."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import List, Optional

from .crm.base import CRM, task_body
from .models import Account, Signal
from .routing import Router
from .scoring import score
from .store import Store

log = logging.getLogger("pipeline")
ACTIONABLE_TIERS = {"A", "B", "C"}


def handle(account: Account, new_signals: List[Signal], store: Store, router: Router, crm: Optional[CRM],
           inbound: bool = False, now: Optional[datetime] = None) -> dict:
    now = now or datetime.now(timezone.utc)
    fresh = [s for s in new_signals if store.add_signal(s)]
    if not fresh and not inbound:
        return {"status": "duplicate", "domain": account.domain}

    cached = store.get_account(account.domain)
    if cached:   # keep CRM id and owner, take newer firmographics
        for k, v in account.__dict__.items():
            if v not in (None, "", []):
                setattr(cached, k, v)
        account = cached

    sc = score(account, store.signals_for(account.domain), now)
    result = {"status": "scored", "domain": account.domain, "tier": sc.tier,
              "fit": sc.fit, "intent": sc.intent, "reasons": sc.reasons}
    if sc.tier not in ACTIONABLE_TIERS and not inbound:
        store.put_account(account)
        return result     # stays in Clay; re-scored when the next signal lands

    if crm and not account.owner_id:
        account.owner_id = crm.find_owner(account.domain)
    a = router.assign(account, sc.tier, inbound=inbound, now=now)
    result.update(owner=a.owner_id, sla_minutes=a.sla_minutes, due_at=a.due_at.isoformat(), route=a.reason)

    if crm:
        account.crm_id = crm.upsert_account(account, sc)
        if a.owner_id != account.owner_id:
            crm.set_owner(account.crm_id, a.owner_id)
        top = ", ".join(sorted({s.type for s in fresh})) or "inbound"
        crm.create_task(account.crm_id, a, f"[{sc.tier}] {top}: {account.name or account.domain}",
                        task_body(account, sc))
    account.owner_id = a.owner_id
    store.put_account(account)
    store.open_sla(account.domain, a, sc.tier, now)
    result["status"] = "routed"
    return result
