from datetime import datetime, timezone
from pathlib import Path

import yaml

from outbound.compliance import (Lead, MailboxCaps, Suppression, check_email_content, check_email_lead,
                                 check_sms_lead, in_send_window)
from outbound.replies import classify

CFG = yaml.safe_load((Path(__file__).resolve().parents[1] / "config" / "outbound.yaml").read_text())


def lead(**kw):
    base = dict(email="a@x.org", state="CA", email_status="valid", list_approved_by="reviewer")
    base.update(kw)
    return Lead(**base)


def test_verified_approved_us_lead_passes():
    assert check_email_lead(lead(), CFG, Suppression()).ok


def test_gates_refuse_with_reasons():
    v = check_email_lead(lead(country="CA", email_status="unknown", list_approved_by=None), CFG, Suppression(["a@x.org"]))
    assert not v.ok and len(v.reasons) == 4


def test_send_window_uses_recipient_local_time():
    # 16:00 UTC Tue = 08:00 PT (closed) and 11:00 ET (open)
    t = datetime(2026, 1, 6, 16, 0, tzinfo=timezone.utc)
    assert not in_send_window(lead(state="CA"), CFG, t)
    assert in_send_window(lead(state="NY"), CFG, t)


def test_sms_requires_consent():
    t = datetime(2026, 1, 6, 20, 0, tzinfo=timezone.utc)
    v = check_sms_lead(Lead(phone="0000000000", state="TX"), CFG, Suppression(), t)
    assert not v.ok and "consent" in v.reasons[0]


def test_content_rules():
    bad = check_email_content("RE: quick one", "Hi, see https://other.invalid/a and https://x.org/b", "x.org", CFG)
    assert not bad.ok and len(bad.reasons) >= 4
    good = check_email_content("Quick question", "Hi.\n\n{{postal_address}}\nReply STOP to opt out.", "x.org", CFG)
    assert good.ok


def test_mailbox_caps_spread_and_stop():
    caps = MailboxCaps(["m1", "m2"], cap=1)
    assert {caps.next_mailbox(), caps.next_mailbox()} == {"m1", "m2"}
    assert caps.next_mailbox() is None


def test_reply_classifier():
    assert classify("Please unsubscribe me") == "opt_out"
    assert classify("I'm out of the office until Monday") == "out_of_office"
    assert classify("Sure, let's talk Thursday") == "positive"
