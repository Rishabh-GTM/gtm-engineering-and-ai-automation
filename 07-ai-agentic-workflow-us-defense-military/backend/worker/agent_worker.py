"""Reference AI-agent worker: the loop a Cursor AI Agent runs against the Gate A backend.

    claim job  ->  do the work  ->  POST /ai/jobs/{id}/result   (or /fail)   ->  repeat until 204

* extract jobs:    read the Client Requirement documents and build the 25-field Opportunity Draft.
                   (This simulator parses plain-text EXAMPLE packages deterministically; in production
                   the Doc-Extraction agent reads PDF / Excel / email using agent-instructions/doc-extraction-instructions.md.)
* prospectus jobs: call the Client MCP server (mock_mcp locally) exactly like
                   agent-instructions/digital-prospectus-webhook-instructions.md:
                   get_opportunity_nsn_pairs -> build_digital_prospectus -> poll get_prospectus_job ->
                   write narrative from the factPack (991 templates) -> save_prospectus_narrative -> download once.

The backend validates everything this worker posts (HTTP 422 on a contract violation, 409 on a lost lease).

Usage:
    python -m worker.agent_worker            # loop forever (poll every POLL_SECONDS)
    python -m worker.agent_worker --once     # drain the queue, then exit
"""
from __future__ import annotations

import argparse
import logging
import os
import re
import socket
import sys
import time
from urllib.parse import urlparse

import httpx

API_URL = os.getenv("API_URL", "http://localhost:8000")
MCP_URL = os.getenv("MCP_URL", "http://localhost:8001")
WORKER_API_KEY = os.getenv("WORKER_API_KEY", "dev-worker-key")
WORKER_ID = os.getenv("WORKER_ID", f"cursor-ai-agent-{socket.gethostname()}")
POLL_SECONDS = float(os.getenv("POLL_SECONDS", "2"))
log = logging.getLogger("agent_worker")

DRAFT_FIELDS = ["Business Unit", "Client", "Bidding Company", "Contact", "Parts Estimation", "Part Number",
                "Description", "Opportunity Description", "Quantity", "Proj. Due Date", "Proj. Due Time",
                "Est. REV ($)", "Est. GP ($)", "Project Length", "B&P Hours", "One Time", "Programmatic",
                "Proposal Required", "Bid Before", "Won Before", "RFQ Number", "Strategic Factor",
                "Risk Factor", "Why?", "Opportunity Notes"]
LINE_RE = re.compile(r"^\s*(\d{4})\s+(\d{4}-\d{2}-\d{3}-\d{4})\s+(?:PN:\s*)?(\S+)\s+(.+?)\s+(\d+)\s+[A-Z]{2}\s*$", re.M)


class SourceUnreadable(Exception):
    pass


# ---------------------------------------------------------------- Doc-Extraction (25-field Opportunity Draft)
def _find(pattern: str, text: str) -> tuple[str, int | None]:
    for i, line in enumerate(text.splitlines(), 1):
        m = re.search(pattern, line, re.I)
        if m:
            return m.group(1).strip(), i
    return "", None


def extract_draft(files: list[tuple[str, bytes]]) -> dict:
    draft = {k: "" for k in DRAFT_FIELDS}
    evidence, pairs = {}, []
    for name, raw in files:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as e:
            raise SourceUnreadable(f"{name}: not a text package in this simulator") from e
        for field, pat in [("RFQ Number", r"(?:Client Requirement|Demand Request)[^:]*:\s*(\S+)"),
                           ("Client", r"Issued by:\s*([^(]+)"), ("Contact", r"contact:\s*(\S+@\S+)"),
                           ("Project Length", r"Delivery:\s*(\d+ days[^)]*\))"),
                           ("Proj. Due Date", r"Quotes due:\s*(\d{4}-\d{2}-\d{2})"),
                           ("Opportunity Description", r"Request type:\s*(.+)$"),
                           ("Proj. Due Time", r"Quotes due:\s*\d{4}-\d{2}-\d{2}\s+(\d{2}:\d{2}\s*\w+)")]:
            val, line = _find(pat, text)
            if val and not draft[field]:
                draft[field], evidence[field] = val, f"{name} line {line}"
        for m in LINE_RE.finditer(text):
            pairs.append({"nsn": m.group(2), "part_number": m.group(3), "quantity": m.group(5),
                          "description": m.group(4).strip()})
    if not pairs:
        raise SourceUnreadable("no NSN / part number lines found")
    if len(pairs) > 1:
        draft["Quantity"] = pairs[0]["quantity"]
        draft["Parts Estimation"] = f"{len(pairs)} line items - full NSN+PN list in NSN Part Number Extract"
    else:
        draft.update({"Part Number": pairs[0]["part_number"], "Description": pairs[0]["description"],
                      "Quantity": pairs[0]["quantity"], "Parts Estimation": "1 line item"})
    if re.search(r"one-time buy", "\n".join(f[1].decode("utf-8", "ignore") for f in files), re.I):
        draft["One Time"], draft["Programmatic"] = "Yes", "No"
    draft["Opportunity Notes"] = "EXAMPLE extraction by the reference worker."
    draft["NSN Part Number Extract"] = {
        "nsn_part_number_pairs": [{k: p[k] for k in ("nsn", "part_number", "quantity")} for p in pairs],
        "nsns": [p["nsn"] for p in pairs], "part_numbers": [p["part_number"] for p in pairs]}
    evidence["NSN Part Number Extract"] = f"{files[0][0]} part lines"
    draft["evidenceMap"] = evidence
    draft["summary"] = f"Extracted {len(pairs)} NSN/PN/qty pairs and {len(evidence) - 1} header fields."
    return draft


# ---------------------------------------------------------------- Digital Prospectus narrative (991 templates)
def money(v) -> str:
    return f"{int(round(float(v))):,}"


def write_narrative(fp: dict) -> dict:
    v = {"known": fp["knownSourceNsnCount"], "new": fp["newSourceNsnCount"], "active": fp["activeSuppliers"],
         "ks": fp["knownSuppliers"], "quote": fp["quoteMatchedNsnCount"], "po": fp["purchaseHistoryNsnCount"],
         "rev": money(fp["estimatedRevenue"]), "gp": money(fp.get("estimatedGrossProfit", 0)),
         "miss": fp.get("missingQuoteNsnCount", 0), "noq": fp.get("noQuoteNsnCount", 0),
         "sole": fp.get("soleSourceNsnCount", 0), "cov": f'{float(fp["evidenceCoveragePercentage"]):g}',
         "ver": fp["verifiedLineItems"], "band": fp["band"], "conf": fp["confidence"],
         "strategic": fp.get("strategicFactor", "not in this pack"), "bp": fp.get("bpHours", "not in this pack")}
    go = float(fp["evidenceCoveragePercentage"]) > 75
    lead = "Proceed to Gate A" if go else "More research is needed before Gate A"
    action = (f"{lead}. {v['known']} known-source vs {v['new']} new-source NSNs; {v['active']} of {v['ks']} known "
              f"suppliers active; {v['quote']} quote-matched and {v['po']} purchase-history NSNs; estimated revenue "
              f"${v['rev']}" + (f"; {v['miss']} NSNs missing quotes" if v["miss"] else "")
              + (f"; {v['sole']} sole-source NSNs" if v["sole"] else "") + ".")
    rationale = (f"{lead} because evidence coverage is {v['cov']}% with {v['ver']} verified line items: {v['known']} "
                 f"known-source and {v['new']} new-source NSNs, {v['active']} of {v['ks']} known suppliers active, "
                 f"{v['quote']} quote-matched NSNs and {v['po']} with purchase history, estimated revenue ${v['rev']}"
                 + (f", and {v['miss']} NSNs still missing quotes" if v["miss"] else "") + ".")
    evidence_for = "all" if v["po"] == fp["totalPairs"] else str(v["po"])
    signals = [
        {"direction": "+", "source": "Sourceability", "quote": f"{v['known']} NSNs already have a known source on file for this opportunity."},
        {"direction": "-", "source": "Sourceability", "quote": f"{v['new']} NSNs need a new source; sourcing research is still open."
         if v["new"] else "0 NSNs need a new source; no fresh sourcing gap in this pack."},
        {"direction": "+", "source": "Supplier / quote / PO", "quote": f"{v['po']} NSNs show purchase history; quote or purchase evidence exists for {evidence_for}."},
        {"direction": "-", "source": "Supplier / quote / PO", "quote": f"{v['quote']} NSNs are quote-matched; {v['noq']} NSNs have no quote on file."},
        {"direction": "+", "source": "Evidence", "quote": f"Evidence coverage is {v['cov']}% with {v['ver']} verified line items in this pack."},
        {"direction": "-", "source": "Evidence", "quote": f"{v['miss']} unverified-quote gaps remain; sole-source risk count is {v['sole']}."},
    ]
    questions = [
        f"Is Strategic Factor {v['strategic']} justified for this {v['band']}-band opportunity?",
        f"Is supplier risk acceptable with {v['active']} of {v['ks']} suppliers active and {v['cov']}% evidence coverage?",
        f"Are revenue ${v['rev']} and GP ${v['gp']} assumptions still valid?",
        f"Are B&P hours {v['bp']} aligned with expected return on ${v['rev']} revenue?",
        f"Which of the {v['ver']} verified parts should we fast-track first?",
        f"Which parts among {v['new']} new-source NSNs still need sourceability research?",
        f"Which parts need TSR or no-bid prep given {v['sole']} sole-source NSNs?",
        f"With {v['active']} of {v['ks']} suppliers active, where is outreach fatigue a concern?",
        f"Is {v['cov']}% evidence coverage the minimum threshold for the next gate?",
        f"Who owns the next review checkpoint for this {v['conf']}-confidence {v['band']} case?",
    ]
    assert len(action) < 400 and len(signals) == 6 and len(questions) == 10
    return {"recommendedAction": action, "rationale": rationale, "signals": signals, "humanReviewQuestions": questions}


def build_prospectus(mcp: httpx.Client, opportunity_id: int, payload_pairs: list[dict], timeout_s: float = 1200) -> dict:
    def tool(name, **args):
        r = mcp.post(f"/tools/{name}", json=args)
        r.raise_for_status()
        return r.json()

    # Local mock only: production Client MCP already holds the pairs for the opportunity.
    tool("register_opportunity_pairs", opportunityId=opportunity_id, pairs=payload_pairs)
    pairs = tool("get_opportunity_nsn_pairs", opportunityId=opportunity_id)["nsn_part_number_pairs"]
    if not pairs or any(not p.get("nsn") or not p.get("quantity") for p in pairs):
        raise ValueError("invalid pairs from MCP (missing nsn or quantity)")
    job = tool("build_digital_prospectus", opportunityId=opportunity_id, pairs=pairs)
    deadline = time.time() + timeout_s
    while True:
        st = tool("get_prospectus_job", jobId=job["jobId"])
        if st["state"] == "succeeded":
            break
        if st["state"] == "failed" or time.time() > deadline:
            raise RuntimeError(f"prospectus build {st['state']}")
        time.sleep(0.5)
    saved = tool("save_prospectus_narrative", jobId=job["jobId"], **write_narrative(st["factPack"]))
    # Download once. Use the path so the same code works on localhost and inside docker compose.
    doc = mcp.get(urlparse(saved["downloadUrl"]).path)
    doc.raise_for_status()
    return doc.json()


# ---------------------------------------------------------------- queue loop
def process_one(api: httpx.Client, mcp: httpx.Client, worker_id: str = WORKER_ID) -> bool:
    """Claim and finish one job. Returns False when the queue is empty (HTTP 204)."""
    r = api.post("/ai/jobs/claim", json={"workerId": worker_id})
    if r.status_code == 204:
        return False
    r.raise_for_status()
    job = r.json()
    ident = {"workerId": worker_id, "idempotencyKey": job["idempotencyKey"]}
    started = time.time()
    try:
        if job["type"] == "extract":
            files = []
            for d in job["payload"]["documents"]:
                dl = api.get(f"/ai/documents/{d['id']}/download")
                dl.raise_for_status()
                files.append((d["filename"], dl.content))
            output = extract_draft(files)
        else:
            p = job["payload"]
            output = build_prospectus(mcp, p["opportunityGateAId"], p["nsn_part_number_pairs"])
    except SourceUnreadable as e:
        api.post(f"/ai/jobs/{job['jobId']}/fail", json={**ident, "error": "source_unreadable", "detail": str(e),
                                                         "retryable": False})
        log.warning("job %s failed: source_unreadable (%s)", job["jobId"], e)
        return True
    except Exception as e:  # retryable: the backend re-queues until max attempts
        api.post(f"/ai/jobs/{job['jobId']}/fail", json={**ident, "error": type(e).__name__, "detail": str(e)[:300]})
        log.exception("job %s failed", job["jobId"])
        return True
    res = api.post(f"/ai/jobs/{job['jobId']}/result",
                   json={**ident, "output": output, "durationMs": int((time.time() - started) * 1000)})
    if res.status_code == 409:
        log.warning("job %s: lease lost (409) - stopping, not retrying", job["jobId"])
    elif res.status_code == 422:
        log.error("job %s rejected by contract (422): %s", job["jobId"], res.text[:300])
    else:
        res.raise_for_status()
        log.info("job %s (%s) done in %d ms", job["jobId"], job["type"], (time.time() - started) * 1000)
    return True


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="drain the queue and exit")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    api = httpx.Client(base_url=API_URL, headers={"X-API-Key": WORKER_API_KEY}, timeout=60)
    mcp = httpx.Client(base_url=MCP_URL, timeout=60)
    log.info("worker %s polling %s (MCP %s)", WORKER_ID, API_URL, MCP_URL)
    while True:
        try:
            busy = process_one(api, mcp)
        except httpx.HTTPError as e:
            log.warning("backend/MCP not reachable yet: %s", e)
            busy = False
        if not busy:
            if a.once:
                return 0
            time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    sys.exit(main())
