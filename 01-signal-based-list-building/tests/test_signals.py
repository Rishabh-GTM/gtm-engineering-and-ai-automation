import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone

import pytest

from signals.clay import from_clay_row
from signals.models import Account, Signal
from signals.normalize import from_payload, normalize_domain
from signals.pipeline import handle
from signals.routing import Router
from signals.scoring import decayed, fit_score, intent_score, score
from signals.store import Store

NOW = datetime(2026, 1, 15, tzinfo=timezone.utc)


def test_normalize_domain():
    assert normalize_domain("https://www.Example.org/about") == "example.org"
    assert normalize_domain("owner@example.org") == "example.org"


def test_unknown_signal_rejected():
    with pytest.raises(ValueError):
        from_payload({"signal": "weather", "domain": "x.org"}, "n8n")


def test_decay_halves_at_half_life():
    assert decayed(20, 7, 7) == pytest.approx(10)


def test_intent_uses_freshest_signal_per_type():
    old = Signal("hiring", "x.org", "clay", NOW - timedelta(days=42))
    new = Signal("hiring", "x.org", "clay", NOW - timedelta(days=0))
    pts, why = intent_score([old, new], NOW)
    assert pts == 20 and len(why) == 1


def test_fit_score_explains_itself():
    acc = Account("x.org", vertical="Dental", headcount=12, state="TX", contact_titles=["Owner"], google_rating=4.1)
    pts, why = fit_score(acc)
    assert pts == 90 and any("headcount" in w for w in why)


def test_router_prefers_existing_owner_then_lowest_load():
    r = Router()
    a = r.assign(Account("x.org", state="CA", headcount=10), "A", now=NOW)
    assert a.owner_id == "sdr_west_1" and a.sla_minutes == 15
    b = r.assign(Account("y.org", state="CA", owner_id="rep_owner"), "B", now=NOW)
    assert b.owner_id == "rep_owner"
    c = r.assign(Account("z.org", state="ZZ"), "C", now=NOW)
    assert c.owner_id == "sdr_queue"


def test_inbound_uses_inbound_sla():
    a = Router().assign(Account("x.org", state="NY", headcount=5), "D", inbound=True, now=NOW)
    assert a.sla_minutes == 5 and a.due_at == NOW + timedelta(minutes=5)


def test_clay_row_to_signals():
    acc, sigs = from_clay_row({"domain": "x.org", "state": "tx", "headcount": "8",
                               "open_roles": "front desk", "recent_funding": "", "row_id": "r1"})
    assert acc.state == "TX" and acc.headcount == 8
    assert [s.type for s in sigs] == ["hiring"]


def test_pipeline_is_idempotent_and_opens_sla(tmp_path):
    store, router = Store(tmp_path / "t.db"), Router()
    acc = Account("x.org", vertical="Dental", headcount=12, state="TX", contact_titles=["Owner"], google_rating=4.1)
    sigs = [Signal("intent_spike", "x.org", "clay", NOW, external_id="e1"),
            Signal("job_change", "x.org", "clay", NOW, external_id="e2"),
            Signal("hiring", "x.org", "clay", NOW, external_id="e3")]
    out = handle(acc, sigs, store, router, crm=None, now=NOW)
    assert out["status"] == "routed" and out["tier"] == "A" and out["owner"] == "sdr_central_1"
    again = handle(acc, sigs, store, router, crm=None, now=NOW)
    assert again["status"] == "duplicate"
    assert store.breaches(NOW + timedelta(hours=1))


def test_webhook_signature(monkeypatch, tmp_path):
    monkeypatch.setenv("WEBHOOK_SECRET", "s3cret-for-tests")
    monkeypatch.setenv("SIGNAL_DB", str(tmp_path / "w.db"))
    from fastapi.testclient import TestClient
    import importlib, signals.webhook as wh
    importlib.reload(wh)
    client = TestClient(wh.app)
    body = json.dumps({"signal": "hiring", "domain": "x.org", "state": "CA"}).encode()
    bad = client.post("/webhooks/signal", content=body, headers={"x-signature": "nope"})
    assert bad.status_code == 401
    sig = hmac.new(b"s3cret-for-tests", body, hashlib.sha256).hexdigest()
    ok = client.post("/webhooks/signal", content=body, headers={"x-signature": sig, "content-type": "application/json"})
    assert ok.status_code == 200 and ok.json()["domain"] == "x.org"
