"""Webhook receiver for Clay, n8n, Zapier, the scanner and CRM activity.

POST /webhooks/signal   one signal from n8n / Zapier / any tool (HMAC-signed)
POST /webhooks/clay     a finished Clay row (HTTP API column)
POST /webhooks/inbound  a hand-raiser (form or scanner lead) -> inbound SLA
POST /webhooks/touch    first rep touch from the CRM or sequencer -> stops the SLA clock
GET  /health
"""
from __future__ import annotations

import hashlib
import hmac
import os
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, Header, HTTPException, Request

from .clay import from_clay_row
from .crm.base import get_crm
from .models import Account
from .normalize import from_payload, normalize_domain
from .routing import Router
from .pipeline import handle
from .store import Store

app = FastAPI(title="Signal router", docs_url=None, redoc_url=None)
STORE = Store(os.getenv("SIGNAL_DB", "signals.db"))
ROUTER = Router()
CRM = get_crm() if os.getenv("CRM_PROVIDER") else None   # dry run when unset


async def verify(request: Request, x_signature: str = Header(default="")) -> dict:
    secret = os.getenv("WEBHOOK_SECRET", "")
    body = await request.body()
    if not secret:
        raise HTTPException(503, "WEBHOOK_SECRET is not set")
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, x_signature.removeprefix("sha256=")):
        raise HTTPException(401, "bad signature")
    return await request.json()


@app.get("/health")
def health() -> dict:
    return {"ok": True, "crm": os.getenv("CRM_PROVIDER", "dry-run")}


@app.post("/webhooks/signal")
def signal(payload: dict = Depends(verify), x_source: str = Header(default="n8n")) -> dict:
    try:
        s = from_payload(payload, source=x_source.lower())
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    acc = Account(domain=s.domain, name=payload.get("company_name", ""), state=payload.get("state", ""))
    return handle(acc, [s], STORE, ROUTER, CRM)


@app.post("/webhooks/clay")
def clay(payload: dict = Depends(verify)) -> dict:
    acc, signals = from_clay_row(payload)
    if not acc.domain:
        raise HTTPException(422, "row has no domain")
    return handle(acc, signals, STORE, ROUTER, CRM)


@app.post("/webhooks/inbound")
def inbound(payload: dict = Depends(verify)) -> dict:
    s = from_payload({**payload, "signal": "form_submit"}, source=payload.get("source", "website"))
    acc = Account(domain=s.domain, name=payload.get("company_name", ""), state=payload.get("state", ""))
    return handle(acc, [s], STORE, ROUTER, CRM, inbound=True)


@app.post("/webhooks/touch")
def touch(payload: dict = Depends(verify)) -> dict:
    domain = normalize_domain(payload.get("domain") or payload.get("email") or "")
    STORE.mark_touched(domain, datetime.now(timezone.utc))
    return {"ok": True, "domain": domain}
