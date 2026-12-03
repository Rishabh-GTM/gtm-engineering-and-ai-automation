"""Inbound lead capture for the free AI visibility check, with speed-to-lead routing.

Every form submit is captured BEFORE the scan runs, in a background thread:
  1. LEAD_WEBHOOK_URL    Apps Script web app: append the row to the receiving sheet
                         and email an alert to the SDR inbox (apps-script/lead-webhook.gs)
  2. INBOUND_ROUTER_URL  signal router /webhooks/inbound: upsert into Salesforce / HubSpot,
                         assign the SDR and start the inbound SLA clock
Either step can fail without affecting the other, and neither can fail the scan.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import threading
from typing import Any, Dict

import httpx

log = logging.getLogger("leads")
FIELDS = ("website", "company", "email", "phone", "request_call", "industry", "competitors", "city", "keyword")


def _lead_row(data: Dict[str, Any]) -> Dict[str, Any]:
    row = {k: data.get(k) for k in FIELDS}
    row["request_call"] = "yes" if data.get("request_call") else "no"
    return {k: ("" if v is None else v) for k, v in row.items()}


def _post_sheet(row: Dict[str, Any]) -> None:
    url = os.getenv("LEAD_WEBHOOK_URL", "").strip()
    if not url:
        return
    token = os.getenv("LEAD_WEBHOOK_TOKEN", "")
    r = httpx.post(url, json={**row, "source": "ai_visibility_check", "token": token}, timeout=15, follow_redirects=True)
    log.info("lead sheet webhook -> %s", r.status_code)


def _post_router(row: Dict[str, Any]) -> None:
    url = os.getenv("INBOUND_ROUTER_URL", "").strip()
    secret = os.getenv("WEBHOOK_SECRET", "")
    if not url or not secret:
        return
    body = json.dumps({
        "id": f"scanner:{row['email']}:{row['website']}",
        "source": "scanner",
        "domain": row["website"] or row["email"],
        "company_name": row["company"],
        "email": row["email"],
        "detail": {"request_call": row["request_call"], "city": row["city"], "ranks_for": row["keyword"]},
    }).encode()
    sig = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    r = httpx.post(url.rstrip("/") + "/webhooks/inbound", content=body, timeout=15,
                   headers={"content-type": "application/json", "x-signature": sig})
    log.info("inbound router -> %s", r.status_code)


def capture_lead(data: Dict[str, Any]) -> None:
    if not data.get("email"):
        return
    row = _lead_row(data)
    for step in (_post_sheet, _post_router):
        try:
            step(row)
        except Exception as exc:      # never let capture break the scan
            log.warning("%s failed: %s", step.__name__, type(exc).__name__)


def capture_lead_async(data: Dict[str, Any]) -> None:
    threading.Thread(target=capture_lead, args=(dict(data),), daemon=True).start()
