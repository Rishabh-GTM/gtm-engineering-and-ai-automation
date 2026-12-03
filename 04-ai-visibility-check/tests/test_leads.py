import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import leads  # noqa: E402


def test_row_shape_and_call_flag():
    row = leads._lead_row({"company": "Brand", "website": "https://b.invalid", "email": "a@b.invalid",
                           "request_call": True})
    assert row["request_call"] == "yes" and row["phone"] == "" and list(row) == list(leads.FIELDS)


def test_capture_never_raises(monkeypatch):
    monkeypatch.setenv("LEAD_WEBHOOK_URL", "http://127.0.0.1:9/unreachable")
    monkeypatch.setenv("INBOUND_ROUTER_URL", "http://127.0.0.1:9")
    monkeypatch.setenv("WEBHOOK_SECRET", "x")
    leads.capture_lead({"company": "Brand", "website": "b.invalid", "email": "a@b.invalid"})


def test_scan_request_accepts_lead_fields():
    import main
    body = main.ScanRequest(company="Brand", email="a@b.invalid", phone="000", request_call=True)
    assert body.request_call is True
