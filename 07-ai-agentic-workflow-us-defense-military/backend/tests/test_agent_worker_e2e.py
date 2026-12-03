"""Full local loop: Operator API -> queue -> AI agent worker -> mock Client MCP -> validated results -> decision."""
import pathlib
from fastapi.testclient import TestClient
from mock_mcp.server import app as mcp_app
from worker.agent_worker import process_one
from tests.conftest import FE, WK

RFQ = pathlib.Path(__file__).resolve().parent.parent / "examples" / "REQ-US-DEF-2026-EXAMPLE" / "client_requirement.EXAMPLE.txt"


def test_end_to_end_with_reference_worker(client):
    api = TestClient(client.app, headers=WK)
    mcp = TestClient(mcp_app)
    oid = client.post("/api/opportunities", json={"title": "EXAMPLE e2e"}, headers=FE).json()["id"]
    client.post(f"/api/opportunities/{oid}/documents", headers=FE,
                files={"file": (RFQ.name, RFQ.read_bytes(), "text/plain")})
    client.post(f"/api/opportunities/{oid}/extract", headers=FE)
    assert process_one(api, mcp, "test-agent") is True
    o = client.get(f"/api/opportunities/{oid}", headers=FE).json()
    assert o["status"] == "in_review" and len(o["lines"]) == 3
    assert o["draft"]["RFQ Number"] == "REQ-US-DEF-2026-EXAMPLE" and o["draft"]["Proj. Due Date"] == "2026-12-04"
    assert o["lines"][0]["part_number"] == "EX-76001-A"
    client.post(f"/api/opportunities/{oid}/confirm", headers=FE)
    client.post(f"/api/opportunities/{oid}/prospectus", headers=FE)
    assert process_one(api, mcp, "test-agent") is True
    o = client.get(f"/api/opportunities/{oid}", headers=FE).json()
    assert o["status"] == "gate_a_queue" and len(o["prospectus"]["humanReviewQuestions"]) == 10
    assert process_one(api, mcp, "test-agent") is False  # queue empty -> 204
    r = client.post(f"/api/opportunities/{oid}/decision", headers=FE, json={"decision": "pass"})
    assert r.json()["status"] == "decided"


def test_binary_source_fails_non_retryable(client):
    api = TestClient(client.app, headers=WK)
    oid = client.post("/api/opportunities", json={"title": "EXAMPLE bad"}, headers=FE).json()["id"]
    client.post(f"/api/opportunities/{oid}/documents", headers=FE,
                files={"file": ("scan.pdf", b"\xff\xfe\x00binary", "application/pdf")})
    jid = client.post(f"/api/opportunities/{oid}/extract", headers=FE).json()["jobId"]
    process_one(api, TestClient(mcp_app), "test-agent")
    assert client.get(f"/api/jobs/{jid}", headers=FE).json()["status"] == "failed"
    assert client.get(f"/api/opportunities/{oid}", headers=FE).json()["status"] == "intake"
