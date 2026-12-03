"""Mock Client MCP + the agent's narrative writer (no database needed)."""
import time
from fastapi.testclient import TestClient
from mock_mcp.server import app
from worker.agent_worker import write_narrative, build_prospectus
from app.schemas import Prospectus

PAIRS = [{"nsn": "0000-00-000-0001", "part_number": "EX-76001-A", "quantity": "5"},
         {"nsn": "0000-00-000-0002", "part_number": "", "quantity": "5"}]


def test_tools_list_and_jsonrpc():
    c = TestClient(app)
    names = {t["name"] for t in c.get("/tools").json()["tools"]}
    assert {"get_opportunity_nsn_pairs", "build_digital_prospectus", "get_prospectus_job",
            "save_prospectus_narrative"} <= names
    r = c.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                             "params": {"name": "get_opportunity_nsn_pairs", "arguments": {"opportunityId": 999}}})
    assert len(r.json()["result"]["structuredContent"]["nsn_part_number_pairs"]) == 3


def test_build_poll_save_download_gives_valid_23_key_prospectus():
    doc = build_prospectus(TestClient(app), 42, PAIRS)
    assert len(doc) == 23
    p = Prospectus.model_validate(doc)
    assert len(p.signals) == 6 and len(p.humanReviewQuestions) == 10
    assert doc["kpiSnapshot"]["lineItems"][1]["partNumber"] == "0000-00-000-0002"  # partNumber fallback = NSN


def test_save_rejects_wrong_counts():
    c = TestClient(app)
    jid = c.post("/tools/build_digital_prospectus", json={"opportunityId": 1, "pairs": PAIRS}).json()["jobId"]
    time.sleep(0.3)
    fp = c.post("/tools/get_prospectus_job", json={"jobId": jid}).json()["factPack"]
    n = write_narrative(fp)
    n["signals"] = n["signals"][:5]
    assert c.post("/tools/save_prospectus_narrative", json={"jobId": jid, **n}).status_code == 422


def test_unknown_job_is_404():
    c = TestClient(app)
    assert c.post("/tools/get_prospectus_job", json={"jobId": "nope"}).status_code == 404


def test_low_coverage_uses_more_research_phrase():
    fp = {"knownSourceNsnCount": 1, "newSourceNsnCount": 3, "activeSuppliers": 2, "knownSuppliers": 4,
          "quoteMatchedNsnCount": 1, "purchaseHistoryNsnCount": 1, "estimatedRevenue": 1000,
          "evidenceCoveragePercentage": 25.0, "verifiedLineItems": 1, "band": "Weak", "confidence": "Low",
          "totalPairs": 4, "missingQuoteNsnCount": 3, "noQuoteNsnCount": 3, "soleSourceNsnCount": 0}
    n = write_narrative(fp)
    assert n["recommendedAction"].startswith("More research is needed before Gate A.")


def test_reference_worker_reproduces_the_published_example_narrative():
    """Mock MCP facts + the 991 templates in the worker == examples/.../digital_prospectus.EXAMPLE.json narrative."""
    from app.examples import example_prospectus, example_draft
    pairs = example_draft()["NSN Part Number Extract"]["nsn_part_number_pairs"]
    doc = build_prospectus(TestClient(app), 7, pairs)
    ex = example_prospectus()
    for key in ("band", "confidence", "overallScore", "recommendedAction", "rationale", "signals", "humanReviewQuestions"):
        assert doc[key] == ex[key], key
