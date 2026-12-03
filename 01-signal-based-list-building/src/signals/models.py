from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Signal:
    type: str                    # key in config/signals.yaml
    domain: str                  # account key: normalised company domain
    source: str                  # clay | n8n | zapier | scanner | crm | maps
    occurred_at: datetime = field(default_factory=utcnow)
    detail: Dict[str, str] = field(default_factory=dict)
    contact_email: Optional[str] = None
    external_id: Optional[str] = None   # idempotency key from the sender

    @property
    def dedupe_key(self) -> str:
        return self.external_id or f"{self.source}:{self.type}:{self.domain}:{self.occurred_at.date()}"


@dataclass
class Account:
    domain: str
    name: str = ""
    state: str = ""              # US state code
    vertical: str = ""
    headcount: Optional[int] = None
    google_rating: Optional[float] = None
    technographics: List[str] = field(default_factory=list)
    contact_titles: List[str] = field(default_factory=list)
    crm_id: Optional[str] = None
    owner_id: Optional[str] = None


@dataclass
class Score:
    fit: int
    intent: int
    total: int
    tier: str                    # A | B | C | D
    reasons: List[str]


@dataclass
class Assignment:
    owner_id: str
    territory: str
    segment: str
    sla_minutes: int
    due_at: datetime
    reason: str
