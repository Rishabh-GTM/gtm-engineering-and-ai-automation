"""Compliance gates. A lead must pass every gate before it can be enqueued anywhere.

Covers: US-only audience, suppression (do-not-contact) list, verified email,
CAN-SPAM content rules (unsubscribe, postal address, honest sender, link count),
send window in the recipient's local time, per-mailbox daily caps, SMS consent
(TCPA) and human approval of the list. Every refusal returns a reason, and the
reasons are logged next to the lead in the CRM.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable, List, Optional, Set
from zoneinfo import ZoneInfo

from .timezones import STATE_TZ

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
LINK_RE = re.compile(r"https?://[^\s\"'<>)]+", re.I)


@dataclass
class Lead:
    email: str = ""
    phone: str = ""
    state: str = ""
    country: str = "US"
    email_status: str = ""          # from the verifier
    sms_consent_at: Optional[str] = None
    list_approved_by: Optional[str] = None


@dataclass
class Verdict:
    ok: bool
    reasons: List[str] = field(default_factory=list)


class Suppression:
    """Do-not-contact list: unsubscribes, STOP replies, bounces, complaints, and anyone who asked."""

    def __init__(self, emails: Iterable[str] = (), phones: Iterable[str] = (), domains: Iterable[str] = ()):
        self.emails: Set[str] = {e.strip().lower() for e in emails}
        self.phones: Set[str] = {re.sub(r"\D", "", p)[-10:] for p in phones}
        self.domains: Set[str] = {d.strip().lower() for d in domains}

    def add_email(self, email: str) -> None:
        self.emails.add(email.strip().lower())

    def add_phone(self, phone: str) -> None:
        self.phones.add(re.sub(r"\D", "", phone)[-10:])

    def blocks(self, lead: Lead) -> bool:
        e = lead.email.strip().lower()
        if e and (e in self.emails or e.split("@")[-1] in self.domains):
            return True
        p = re.sub(r"\D", "", lead.phone)[-10:]
        return bool(p) and p in self.phones


def check_email_lead(lead: Lead, cfg: dict, suppression: Suppression) -> Verdict:
    why = []
    if lead.country.upper() != cfg["audience_country"]:
        why.append("outside US audience")
    if lead.state.upper() not in STATE_TZ:
        why.append("unknown US state, cannot compute send window")
    if suppression.blocks(lead):
        why.append("on suppression list")
    if cfg["email"]["require_verified_email"] and lead.email_status != "valid":
        why.append(f"email not verified ({lead.email_status or 'none'})")
    if cfg["approvals"]["list_to_campaign"] == "human" and not lead.list_approved_by:
        why.append("list not approved by a human")
    return Verdict(not why, why)


def check_email_content(subject: str, body: str, from_domain: str, cfg: dict) -> Verdict:
    """CAN-SPAM and deliverability rules for a sequence step."""
    why = []
    low = body.lower()
    if cfg["email"]["require_unsubscribe"] and not re.search(r"unsubscribe|opt out|reply stop", low):
        why.append("no unsubscribe / opt-out instruction")
    if cfg["email"]["require_postal_address"] and "{{postal_address}}" not in body and not re.search(r"\b\d{5}(-\d{4})?\b", body):
        why.append("no physical postal address")
    links = LINK_RE.findall(body)
    if len(links) > cfg["email"]["max_links"]:
        why.append(f"{len(links)} links (max {cfg['email']['max_links']})")
    for url in links:   # a link domain that does not match the sending domain hurts placement
        host = re.sub(r"^https?://", "", url).split("/")[0].lower()
        if not host.endswith(from_domain.lower()):
            why.append(f"link domain {host} does not match sending domain {from_domain}")
    if re.search(r"^\s*(re|fwd?):", subject, re.I):
        why.append("deceptive subject prefix (RE:/FW:)")
    return Verdict(not why, why)


def in_send_window(lead: Lead, cfg: dict, now_utc: datetime) -> bool:
    tz = ZoneInfo(STATE_TZ[lead.state.upper()])
    local = now_utc.astimezone(tz)
    if DAYS[local.weekday()] not in cfg["email"]["send_days"]:
        return False
    start, end = cfg["email"]["send_window_local"]
    return start <= local.strftime("%H:%M") < end


def in_sms_hours(lead: Lead, cfg: dict, now_utc: datetime) -> bool:
    local = now_utc.astimezone(ZoneInfo(STATE_TZ[lead.state.upper()]))
    start, end = cfg["sms"]["quiet_hours_local"]
    return start <= local.strftime("%H:%M") < end


def check_sms_lead(lead: Lead, cfg: dict, suppression: Suppression, now_utc: datetime) -> Verdict:
    why = []
    if cfg["sms"]["consent_required"] and not lead.sms_consent_at:
        why.append("no recorded SMS consent (TCPA): scraped or cold numbers are never texted")
    if suppression.blocks(lead):
        why.append("on suppression list")
    if lead.state.upper() in STATE_TZ and not in_sms_hours(lead, cfg, now_utc):
        why.append("outside recipient quiet hours")
    return Verdict(not why, why)


class MailboxCaps:
    """Spread sends across mailboxes without passing the per-mailbox daily cap."""

    def __init__(self, mailboxes: List[str], cap: int):
        self.cap, self.sent = cap, {m: 0 for m in mailboxes}

    def next_mailbox(self) -> Optional[str]:
        free = [m for m, n in self.sent.items() if n < self.cap]
        if not free:
            return None
        m = min(free, key=lambda k: self.sent[k])
        self.sent[m] += 1
        return m
