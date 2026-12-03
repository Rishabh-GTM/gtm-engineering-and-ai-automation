"""Reply handling for email (Instantly webhook) and LinkedIn (HeyReach webhook).

opt-out words  -> suppress everywhere at once, log it, never contact again
positive       -> CRM task for the owner + a drafted response that waits for approval
out of office  -> pause, retry after the return date
anything else  -> drafted response for approval, nothing auto-sent
"""
from __future__ import annotations

import os
import re
from typing import Callable, Optional

from fastapi import FastAPI, Header, HTTPException, Request

from .compliance import Suppression
from .crm_log import log_touch

OPT_OUT = re.compile(r"\b(stop|unsubscribe|remove me|take me off|do not (contact|email)|not interested)\b", re.I)
POSITIVE = re.compile(r"\b(interested|let'?s talk|book|schedule|call me|send (me )?(more|details)|demo|pricing|yes)\b", re.I)
OOO = re.compile(r"\b(out of (the )?office|on vacation|on leave|auto.?reply)\b", re.I)


def classify(text: str) -> str:
    if OPT_OUT.search(text or ""):
        return "opt_out"
    if OOO.search(text or ""):
        return "out_of_office"
    if POSITIVE.search(text or ""):
        return "positive"
    return "other"


def handle_reply(email: str, text: str, channel: str, suppression: Suppression,
                 draft: Optional[Callable[[str, str], str]] = None) -> dict:
    kind = classify(text)
    if kind == "opt_out":
        suppression.add_email(email)
        log_touch(email, channel, "Opt-out received. Suppressed across all channels.")
        return {"kind": kind, "action": "suppressed"}
    if kind == "out_of_office":
        log_touch(email, channel, "Out-of-office reply. Sequence paused.")
        return {"kind": kind, "action": "paused"}
    reply_draft = draft(email, text) if draft else ""
    log_touch(email, channel, f"Reply ({kind}). Draft waiting for approval:\n{reply_draft}")
    return {"kind": kind, "action": "draft_for_approval"}


app = FastAPI(title="Reply router", docs_url=None, redoc_url=None)
SUPPRESSION = Suppression()


def _auth(token: str) -> None:
    if not os.getenv("REPLY_WEBHOOK_TOKEN") or token != os.environ["REPLY_WEBHOOK_TOKEN"]:
        raise HTTPException(401, "bad token")


@app.post("/hooks/instantly")
async def instantly_hook(request: Request, x_webhook_token: str = Header(default="")) -> dict:
    _auth(x_webhook_token)
    ev = await request.json()
    if ev.get("event_type") not in ("reply_received", "lead_unsubscribed"):
        return {"ignored": ev.get("event_type")}
    text = "unsubscribe" if ev["event_type"] == "lead_unsubscribed" else (ev.get("reply_text") or "")
    return handle_reply(ev.get("lead_email", ""), text, "email", SUPPRESSION)


@app.post("/hooks/heyreach")
async def heyreach_hook(request: Request, x_webhook_token: str = Header(default="")) -> dict:
    _auth(x_webhook_token)
    ev = await request.json()
    lead = ev.get("lead") or {}
    return handle_reply(lead.get("emailAddress") or lead.get("profileUrl", ""), ev.get("message", ""),
                        "linkedin", SUPPRESSION)
