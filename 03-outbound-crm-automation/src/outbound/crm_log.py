"""Log every outbound touch and reply against the CRM record (HubSpot notes or Salesforce Tasks).

Channel tools only export: they never write across into each other. The CRM is
the one record per prospect: stage, owner, next step, last touch.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone

import httpx


def log_touch(email: str, channel: str, summary: str) -> None:
    provider = os.getenv("CRM_PROVIDER", "hubspot")
    if provider == "salesforce":
        base = os.environ["SF_INSTANCE_URL"].rstrip("/") + "/services/data/v60.0"
        h = {"Authorization": f"Bearer {os.environ['SF_ACCESS_TOKEN']}"}
        q = httpx.get(f"{base}/query", headers=h, timeout=30, params={
            "q": f"SELECT Id FROM Lead WHERE Email = '{email.replace(chr(39), '')}' LIMIT 1"}).json()
        who = (q.get("records") or [{}])[0].get("Id")
        httpx.post(f"{base}/sobjects/Task", headers=h, timeout=30, json={
            "Subject": f"{channel}: {summary[:80]}", "Description": summary, "WhoId": who,
            "Status": "Completed", "ActivityDate": datetime.now(timezone.utc).date().isoformat()}).raise_for_status()
        return
    h = {"Authorization": f"Bearer {os.environ['HUBSPOT_PRIVATE_APP_TOKEN']}", "Content-Type": "application/json"}
    found = httpx.post("https://api.hubapi.com/crm/v3/objects/contacts/search", headers=h, timeout=30, json={
        "filterGroups": [{"filters": [{"propertyName": "email", "operator": "EQ", "value": email}]}], "limit": 1}).json()
    results = found.get("results") or []
    assoc = [{"to": {"id": results[0]["id"]},
              "types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": 202}]}] if results else []
    httpx.post("https://api.hubapi.com/crm/v3/objects/notes", headers=h, timeout=30, json={
        "properties": {"hs_note_body": f"[{channel}] {summary}",
                       "hs_timestamp": datetime.now(timezone.utc).isoformat()},
        "associations": assoc}).raise_for_status()
