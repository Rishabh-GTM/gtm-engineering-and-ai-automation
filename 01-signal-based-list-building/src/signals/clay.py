"""Clay in and out.

OUT: push an account into a Clay table through the table's Webhook source URL.
     Clay then runs the waterfall, signal columns and Claygent research columns.
IN:  Clay's HTTP API column posts the finished row back to /webhooks/clay, where
     it becomes an Account update plus one Signal per signal column that fired.
"""
from __future__ import annotations

import os
from typing import Any, Dict, List, Tuple

import httpx

from .models import Account, Signal
from .normalize import from_payload, normalize_domain

# Clay column -> signal type. A column "fires" when it holds a non-empty value.
SIGNAL_COLUMNS = {
    "intent_topic_surge": "intent",
    "job_change_detected": "job_change",
    "open_roles": "hiring",
    "recent_funding": "funding",
    "recent_news": "news",
    "tech_stack_change": "tech_change",
}


def push_to_clay(rows: List[Dict[str, Any]], webhook_url: str | None = None) -> int:
    url = webhook_url or os.environ["CLAY_TABLE_WEBHOOK_URL"]
    headers = {"Content-Type": "application/json"}
    token = os.getenv("CLAY_WEBHOOK_AUTH_TOKEN")
    if token:
        headers["x-clay-webhook-auth"] = token
    sent = 0
    with httpx.Client(timeout=30) as client:
        for row in rows:   # Clay webhook sources take one record per request
            client.post(url, json=row, headers=headers).raise_for_status()
            sent += 1
    return sent


def _as_list(v: Any) -> List[str]:
    if isinstance(v, list):
        return [str(x) for x in v if x]
    return [x.strip() for x in str(v or "").split(",") if x.strip()]


def from_clay_row(row: Dict[str, Any]) -> Tuple[Account, List[Signal]]:
    domain = normalize_domain(row.get("domain") or row.get("website") or "")
    hc = row.get("headcount")
    rating = row.get("google_rating")
    acc = Account(
        domain=domain, name=row.get("company_name", ""), state=(row.get("state") or "").upper(),
        vertical=row.get("vertical", ""), headcount=int(hc) if str(hc or "").isdigit() else None,
        google_rating=float(rating) if rating not in (None, "") else None,
        technographics=_as_list(row.get("technographic_flags")),
        contact_titles=_as_list(row.get("contact_titles")),
    )
    signals = []
    for col, stype in SIGNAL_COLUMNS.items():
        val = row.get(col)
        if val not in (None, "", [], False, "false", "no", "none"):
            signals.append(from_payload({"signal": stype, "domain": domain, "detail": {col: str(val)[:500]},
                                         "id": f"clay:{row.get('row_id', domain)}:{col}"}, source="clay"))
    return acc, signals
