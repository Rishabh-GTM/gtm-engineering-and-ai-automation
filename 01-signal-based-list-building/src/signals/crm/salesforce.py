"""Salesforce REST: upsert Account on an external id (Domain__c), set owner, create a Task.

Custom Account fields used: Domain__c (External ID, unique), GTM_Fit_Score__c,
GTM_Intent_Score__c, GTM_Tier__c, GTM_Score_Reasons__c.
Auth: an access token from a Connected App (client-credentials flow) in SF_ACCESS_TOKEN.
"""
from __future__ import annotations

import os
from typing import Optional
from urllib.parse import quote

import httpx

from ..models import Account, Assignment, Score

API = "v60.0"


class Salesforce:
    def __init__(self, instance_url: Optional[str] = None, token: Optional[str] = None):
        self.base = (instance_url or os.environ["SF_INSTANCE_URL"]).rstrip("/") + f"/services/data/{API}"
        self.h = {"Authorization": f"Bearer {token or os.environ['SF_ACCESS_TOKEN']}",
                  "Content-Type": "application/json"}

    def find_owner(self, domain: str) -> Optional[str]:
        soql = f"SELECT Id, OwnerId FROM Account WHERE Domain__c = '{domain.replace(chr(39), '')}' LIMIT 1"
        r = httpx.get(f"{self.base}/query", params={"q": soql}, headers=self.h, timeout=30)
        r.raise_for_status()
        recs = r.json().get("records") or []
        return recs[0]["OwnerId"] if recs else None

    def upsert_account(self, acc: Account, score: Score) -> str:
        body = {"Name": acc.name or acc.domain, "BillingState": acc.state, "Industry": acc.vertical,
                "GTM_Fit_Score__c": score.fit, "GTM_Intent_Score__c": score.intent,
                "GTM_Tier__c": score.tier, "GTM_Score_Reasons__c": "\n".join(score.reasons)[:32000]}
        if acc.headcount is not None:
            body["NumberOfEmployees"] = acc.headcount
        r = httpx.patch(f"{self.base}/sobjects/Account/Domain__c/{quote(acc.domain)}",
                        headers=self.h, json=body, timeout=30)
        r.raise_for_status()
        if r.status_code == 201:
            return r.json()["id"]
        return self._id_for(acc.domain)

    def _id_for(self, domain: str) -> str:
        r = httpx.get(f"{self.base}/sobjects/Account/Domain__c/{quote(domain)}", params={"fields": "Id"},
                      headers=self.h, timeout=30)
        r.raise_for_status()
        return r.json()["Id"]

    def set_owner(self, crm_id: str, owner_id: str) -> None:
        httpx.patch(f"{self.base}/sobjects/Account/{crm_id}", headers=self.h,
                    json={"OwnerId": owner_id}, timeout=30).raise_for_status()

    def create_task(self, crm_id: str, a: Assignment, subject: str, body: str) -> str:
        r = httpx.post(f"{self.base}/sobjects/Task", headers=self.h, json={
            "Subject": subject, "Description": body, "WhatId": crm_id, "OwnerId": a.owner_id,
            "ActivityDate": a.due_at.date().isoformat(), "Priority": "High", "Status": "Not Started"},
            timeout=30)
        r.raise_for_status()
        return r.json()["id"]
