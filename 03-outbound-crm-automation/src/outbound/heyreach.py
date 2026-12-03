"""HeyReach public API: add approved leads to a LinkedIn campaign (max 100 per request)."""
from __future__ import annotations

import os
from typing import List, Optional

import httpx

BASE = "https://api.heyreach.io/api/public"


class HeyReach:
    def __init__(self, api_key: Optional[str] = None):
        self.h = {"X-API-KEY": api_key or os.environ["HEYREACH_API_KEY"], "Content-Type": "application/json"}

    def check(self) -> bool:
        return httpx.get(f"{BASE}/auth/CheckApiKey", headers=self.h, timeout=15).status_code == 200

    def add_leads(self, campaign_id: int, linkedin_account_id: int, leads: List[dict]) -> dict:
        totals = {"addedLeadsCount": 0, "updatedLeadsCount": 0, "failedLeadsCount": 0}
        for i in range(0, len(leads), 100):
            pairs = [{"linkedInAccountId": linkedin_account_id, "lead": {
                "firstName": l.get("first_name", ""), "lastName": l.get("last_name", ""),
                "profileUrl": l["linkedin_url"], "companyName": l.get("company_name", ""),
                "position": l.get("title", ""), "location": l.get("location", "United States"),
                "emailAddress": l.get("email", ""), "summary": "", "about": "",
                "customUserFields": [{"name": k, "value": str(v)} for k, v in (l.get("custom") or {}).items()],
            }} for l in leads[i:i + 100]]
            r = httpx.post(f"{BASE}/campaign/AddLeadsToCampaignV2", headers=self.h, json={
                "campaignId": campaign_id, "accountLeadPairs": pairs,
                "resumeFinishedCampaign": False, "resumePausedCampaign": False}, timeout=60)
            r.raise_for_status()
            for k in totals:
                totals[k] += int(r.json().get(k, 0))
        return totals
