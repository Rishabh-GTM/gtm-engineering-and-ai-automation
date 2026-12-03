"""Turn payloads from Clay, n8n, Zapier, the scanner and the CRM into one Signal shape."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Dict
from urllib.parse import urlparse

from .models import Signal

# Clay column / event names -> catalog signal types
ALIASES = {
    "intent": "intent_spike", "intent_spike": "intent_spike", "website_visit": "web_engagement",
    "job_change": "job_change", "new_role": "job_change", "hiring": "hiring", "job_posting": "hiring",
    "funding": "funding_news", "news": "funding_news", "press": "funding_news",
    "web_engagement": "web_engagement", "form_submit": "web_engagement", "scan": "web_engagement",
    "email_click": "web_engagement", "tech_change": "technographic_change",
    "technographic": "technographic_change", "reputation_gap": "review_reputation_gap",
    "opportunity_reengaged": "lapsed_opportunity_reengaged",
}


def normalize_domain(value: str) -> str:
    """'https://www.Example.com/about' -> 'example.com'. Emails map to their domain."""
    v = (value or "").strip().lower()
    if "@" in v and "/" not in v:
        v = v.split("@", 1)[1]
    if "://" not in v:
        v = "http://" + v
    host = urlparse(v).hostname or ""
    host = re.sub(r"^www\d?\.", "", host)
    return host.strip(".")


def _ts(value: Any) -> datetime:
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=timezone.utc)
    if isinstance(value, str) and value:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc)


def from_payload(payload: Dict[str, Any], source: str) -> Signal:
    raw_type = str(payload.get("signal") or payload.get("type") or payload.get("event") or "").lower()
    stype = ALIASES.get(raw_type)
    if not stype:
        raise ValueError(f"unknown signal type: {raw_type!r}")
    domain = normalize_domain(payload.get("domain") or payload.get("website") or payload.get("email") or "")
    if not domain:
        raise ValueError("signal has no company domain")
    detail = {k: str(v) for k, v in (payload.get("detail") or {}).items()}
    return Signal(type=stype, domain=domain, source=source, occurred_at=_ts(payload.get("occurred_at")),
                  detail=detail, contact_email=payload.get("email"), external_id=payload.get("id"))
