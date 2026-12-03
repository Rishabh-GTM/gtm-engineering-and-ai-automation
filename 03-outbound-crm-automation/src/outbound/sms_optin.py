"""Opt-in-first SMS on Twilio. Only numbers with recorded consent are ever texted.

Inbound webhook: YES/START confirms, STOP family suppresses, HELP answers.
Twilio's own Advanced Opt-Out stays on as a second layer.
"""
from __future__ import annotations

import os
from typing import Dict

from fastapi import FastAPI, Form, Header, HTTPException, Request
from fastapi.responses import Response
from twilio.request_validator import RequestValidator

from .compliance import Suppression

KEYWORDS = {
    "opt_in": {"YES", "START"},
    "opt_out": {"STOP", "UNSUBSCRIBE", "CANCEL", "END", "QUIT", "STOPALL"},
    "help": {"HELP", "INFO"},
}
BRAND = os.getenv("SMS_BRAND_NAME", "Our team")
REPLIES = {
    "opt_in": f"{BRAND}: You're opted in to marketing texts. Up to 4 msgs. Msg & data rates may apply. Reply STOP to opt out, HELP for help.",
    "opt_out": f"{BRAND}: You're unsubscribed and won't get more texts.",
    "help": f"{BRAND}: Reply STOP to opt out. Msg & data rates may apply.",
}

app = FastAPI(title="SMS opt-in", docs_url=None, redoc_url=None)
SUPPRESSION = Suppression()
CONSENT: Dict[str, str] = {}   # phone -> ISO timestamp + consent language version (persist in the CRM)


def twiml(msg: str) -> Response:
    return Response(f'<?xml version="1.0" encoding="UTF-8"?><Response><Message>{msg}</Message></Response>',
                    media_type="application/xml")


@app.post("/sms/inbound")
async def inbound(request: Request, From: str = Form(...), Body: str = Form(""),
                  x_twilio_signature: str = Header(default="")) -> Response:
    form = dict(await request.form())
    validator = RequestValidator(os.environ["TWILIO_AUTH_TOKEN"])
    if not validator.validate(str(request.url), form, x_twilio_signature):
        raise HTTPException(403, "invalid Twilio signature")
    word = (Body or "").strip().upper()
    if word in KEYWORDS["opt_out"]:
        SUPPRESSION.add_phone(From)
        CONSENT.pop(From, None)
        return twiml(REPLIES["opt_out"])
    if word in KEYWORDS["help"]:
        return twiml(REPLIES["help"])
    if word in KEYWORDS["opt_in"]:
        from datetime import datetime, timezone
        CONSENT[From] = datetime.now(timezone.utc).isoformat() + "|consent-v1"
        return twiml(REPLIES["opt_in"])
    return Response(status_code=204)   # anything else goes to a human, no auto-reply
