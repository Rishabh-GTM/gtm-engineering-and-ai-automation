"""HubSpot CRM v3: upsert company by domain, owner, and a task due at the SLA deadline.

Custom company properties used (create them once in HubSpot):
  gtm_fit_score, gtm_intent_score, gtm_tier, gtm_score_reasons, gtm_last_signal
"""
from __future__ import annotations

import os
from typing import Optional

import httpx

from ..models import Account, Assignment, Score

BASE = "https://api.hubapi.com"


class HubSpot:
    def __init__(self, token: Optional[str] = None):
        self.h = {"Authorization": f"Bearer {token or os.environ['HUBSPOT_PRIVATE_APP_TOKEN']}",
                  "Content-Type": "application/json"}

    def _search_company(self, domain: str) -> Optional[dict]:
        r = httpx.post(f"{BASE}/crm/v3/objects/companies/search", headers=self.h, json={
            "filterGroups": [{"filters": [{"propertyName": "domain", "operator": "EQ", "value": domain}]}],
            "properties": ["domain", "hubspot_owner_id"], "limit": 1}, timeout=30)
        r.raise_for_status()
        results = r.json().get("results") or []
        return results[0] if results else None

    def find_owner(self, domain: str) -> Optional[str]:
        c = self._search_company(domain)
        return (c or {}).get("properties", {}).get("hubspot_owner_id") or None

    def upsert_account(self, acc: Account, score: Score) -> str:
        props = {"domain": acc.domain, "name": acc.name or acc.domain, "state": acc.state,
                 "industry_vertical": acc.vertical,
                 "gtm_fit_score": score.fit, "gtm_intent_score": score.intent, "gtm_tier": score.tier,
                 "gtm_score_reasons": "\n".join(score.reasons)[:5000]}
        if acc.headcount is not None:
            props["numberofemployees"] = acc.headcount
        existing = self._search_company(acc.domain)
        if existing:
            r = httpx.patch(f"{BASE}/crm/v3/objects/companies/{existing['id']}", headers=self.h,
                            json={"properties": props}, timeout=30)
            r.raise_for_status()
            return existing["id"]
        r = httpx.post(f"{BASE}/crm/v3/objects/companies", headers=self.h, json={"properties": props}, timeout=30)
        r.raise_for_status()
        return r.json()["id"]

    def set_owner(self, crm_id: str, owner_id: str) -> None:
        httpx.patch(f"{BASE}/crm/v3/objects/companies/{crm_id}", headers=self.h,
                    json={"properties": {"hubspot_owner_id": owner_id}}, timeout=30).raise_for_status()

    def create_task(self, crm_id: str, a: Assignment, subject: str, body: str) -> str:
        r = httpx.post(f"{BASE}/crm/v3/objects/tasks", headers=self.h, json={
            "properties": {"hs_task_subject": subject, "hs_task_body": body,
                           "hs_timestamp": a.due_at.isoformat(), "hs_task_priority": "HIGH",
                           "hubspot_owner_id": a.owner_id, "hs_task_status": "NOT_STARTED"},
            "associations": [{"to": {"id": crm_id},
                              "types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": 192}]}],
        }, timeout=30)
        r.raise_for_status()
        return r.json()["id"]
