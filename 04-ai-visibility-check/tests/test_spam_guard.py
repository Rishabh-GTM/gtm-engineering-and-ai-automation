import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))

from spam_guard import SpamGuard, client_ip  # noqa: E402

OK = {"company": "Brand", "email": "owner@brand.invalid", "elapsed_ms": 9000}


def test_honeypot_and_fill_time_are_bots():
    g = SpamGuard()
    assert g.check({**OK, "hp": "filled"}, "1.1.1.1").reason == "honeypot"
    assert g.check({**OK, "elapsed_ms": 400}, "1.1.1.1").reason == "too_fast"
    assert g.check(OK, "1.1.1.1").ok


def test_bad_email_and_link_stuffing():
    g = SpamGuard()
    assert g.check({**OK, "email": "nope"}, "ip").reason == "bad_email"
    spam = {**OK, "competitors": "https://a.invalid https://b.invalid", "industry": "www.c.invalid"}
    assert g.check(spam, "ip").reason == "link_stuffing"


def test_rate_limits_per_ip_and_email():
    g = SpamGuard(per_ip=2, per_email=10)
    assert g.check(OK, "ip", now=0).ok and g.check(OK, "ip", now=1).ok
    v = g.check(OK, "ip", now=2)
    assert (v.ok, v.status, v.reason) == (False, 429, "ip_rate")
    assert g.check(OK, "ip", now=700).ok          # window slid
    g2 = SpamGuard(per_ip=10, per_email=1)
    assert g2.check(OK, "a", now=0).ok
    assert g2.check(OK, "b", now=1).reason == "email_rate"


def test_client_ip_uses_first_forwarded_hop():
    assert client_ip({"x-forwarded-for": "9.9.9.9, 10.0.0.1"}, "127.0.0.1") == "9.9.9.9"
    assert client_ip({}, "127.0.0.1") == "127.0.0.1"


def test_api_rejects_bot_before_capture(monkeypatch):
    from fastapi.testclient import TestClient
    import main

    captured = []
    monkeypatch.setattr(main, "capture_lead_async", captured.append)
    monkeypatch.setattr(main, "run_scan", lambda body: {"score": 0})
    client = TestClient(main.app)
    r = client.post("/api/scan", json={**OK, "hp": "bot"})
    assert r.status_code == 400 and captured == []
    r = client.post("/api/scan", json={**OK, "request_call": True})
    assert r.status_code == 200 and len(captured) == 1
    assert "hp" not in captured[0] and "elapsed_ms" not in captured[0]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_apps_script_backend_under_node():
    out = subprocess.run(["node", "--test", str(ROOT / "apps-script/test/lead-webhook.test.js")],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr
