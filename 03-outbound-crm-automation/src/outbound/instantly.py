"""Instantly API v2: add approved, compliant leads to a campaign."""
from __future__ import annotations

import os
from typing import Dict, List, Optional

import httpx

BASE = "https://api.instantly.ai/api/v2"


class Instantly:
    def __init__(self, api_key: Optional[str] = None):
        self.h = {"Authorization": f"Bearer {api_key or os.environ['INSTANTLY_API_KEY']}",
                  "Content-Type": "application/json"}

    def add_lead(self, campaign_id: str, email: str, first_name: str = "", last_name: str = "",
                 company_name: str = "", personalization: str = "",
                 custom_variables: Optional[Dict[str, str]] = None) -> dict:
        r = httpx.post(f"{BASE}/leads", headers=self.h, json={
            "campaign": campaign_id, "email": email, "first_name": first_name, "last_name": last_name,
            "company_name": company_name, "personalization": personalization,
            "custom_variables": custom_variables or {}, "skip_if_in_workspace": True,
        }, timeout=30)
        r.raise_for_status()
        return r.json()

    def add_many(self, campaign_id: str, leads: List[dict]) -> int:
        return sum(1 for lead in leads if self.add_lead(campaign_id, **lead))
