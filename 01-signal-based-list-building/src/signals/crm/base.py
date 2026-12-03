"""One CRM interface so the pipeline does not care whether it writes to Salesforce or HubSpot."""
from __future__ import annotations

import os
from typing import Optional, Protocol

from ..models import Account, Assignment, Score


class CRM(Protocol):
    def upsert_account(self, acc: Account, score: Score) -> str: ...
    def set_owner(self, crm_id: str, owner_id: str) -> None: ...
    def create_task(self, crm_id: str, a: Assignment, subject: str, body: str) -> str: ...
    def find_owner(self, domain: str) -> Optional[str]: ...


def get_crm() -> CRM:
    kind = os.getenv("CRM_PROVIDER", "hubspot").lower()
    if kind == "salesforce":
        from .salesforce import Salesforce
        return Salesforce()
    from .hubspot import HubSpot
    return HubSpot()


def task_body(acc: Account, score: Score) -> str:
    lines = [f"Tier {score.tier} | fit {score.fit} | intent {score.intent}", "", "Why this account:"]
    lines += [f"- {r}" for r in score.reasons]
    return "\n".join(lines)
