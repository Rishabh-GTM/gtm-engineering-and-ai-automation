"""Mock Client MCP server (EXAMPLE data only).

Stands in for the Defense Procurement Client's MCP server so the full loop runs locally with zero
external accounts. It exposes the same four tools the Digital Prospectus agent uses in production:

    get_opportunity_nsn_pairs   build_digital_prospectus   get_prospectus_job   save_prospectus_narrative

Two transports are offered:
  * POST /mcp            - minimal JSON-RPC 2.0 ("tools/list", "tools/call"), the shape an MCP client speaks
  * POST /tools/{name}   - plain REST convenience used by worker/agent_worker.py and the tests

All supplier facts are generated deterministically from a hash of the NSN, so the same input always gives
the same prospectus. Nothing here is real Client, supplier or solicitation data.
"""
from __future__ import annotations

import hashlib
import os
import threading
import time
import uuid
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

PUBLIC_URL = os.getenv("MOCK_MCP_PUBLIC_URL", "http://localhost:8001")
BUILD_SECONDS = float(os.getenv("MOCK_MCP_BUILD_SECONDS", "1.0"))
EXAMPLE_PAIRS = [
    {"nsn": "0000-00-000-0001", "partNumber": "EX-76001-A", "quantity": "5"},
    {"nsn": "0000-00-000-0002", "partNumber": "EX-76002-B", "quantity": "5"},
    {"nsn": "0000-00-000-0003", "partNumber": "EX-11402-C", "quantity": "10"},
]
SUPPLIERS_ON_BENCH = [
    ("EX-S1", "Example Aero Parts Co", "0EXMP", "Active", 96.5, "30"),
    ("EX-S2", "Example Defense Supply LLC", "0EXM2", "Active", 88.0, "45"),
    ("EX-S3", "Example Precision Machining", "0EXM3", "Active", 72.0, None),
    ("EX-S4", "Example Ordnance Components", "0EXM4", "Active", None, None),
    ("EX-S5", "Example Legacy Fabrication", "0EXM5", "Inactive", None, None),
]
TOOLS = [
    {"name": "get_opportunity_nsn_pairs", "description": "Get NSN / part number / quantity pairs for an opportunity.",
     "inputSchema": {"type": "object", "required": ["opportunityId"], "properties": {"opportunityId": {"type": "integer"}}}},
    {"name": "build_digital_prospectus", "description": "Start one scored prospectus build. Returns a jobId.",
     "inputSchema": {"type": "object", "required": ["opportunityId", "pairs"],
                     "properties": {"opportunityId": {"type": "integer"}, "pairs": {"type": "array"}}}},
    {"name": "get_prospectus_job", "description": "Poll a build. When succeeded, factPack holds the narrative counts.",
     "inputSchema": {"type": "object", "required": ["jobId"], "properties": {"jobId": {"type": "string"}}}},
    {"name": "save_prospectus_narrative", "description": "Write the 4 narrative fields; returns downloadUrl.",
     "inputSchema": {"type": "object", "required": ["jobId", "recommendedAction", "rationale", "signals",
                                                    "humanReviewQuestions"]}},
    {"name": "register_opportunity_pairs", "description": "MOCK ONLY: seed the pairs a later get_opportunity_nsn_pairs returns.",
     "inputSchema": {"type": "object", "required": ["opportunityId", "pairs"]}},
]

app = FastAPI(title="Mock Client MCP server (EXAMPLE data)", version="1.0.0")
_lock = threading.Lock()
_pairs: dict[int, list[dict]] = {}
_jobs: dict[str, dict] = {}
_docs: dict[str, dict] = {}


def _h(s: str) -> int:
    return int(hashlib.sha256(s.encode()).hexdigest()[:8], 16)


def _norm_pair(p: dict) -> dict:
    nsn = str(p.get("nsn", "")).strip()
    pn = str(p.get("partNumber", p.get("part_number", "")) or "").strip() or nsn  # partNumber fallback = NSN
    return {"nsn": nsn, "partNumber": pn, "quantity": str(p.get("quantity", "")).strip()}


# Fixed facts for the three published EXAMPLE NSNs, so the demo reproduces
# examples/REQ-US-DEF-2026-EXAMPLE/digital_prospectus.EXAMPLE.json (Pursue, 100% coverage).
EXAMPLE_FACTS = {
    "0000-00-000-0001": dict(knownSource=True, quoteMatched=True, purchaseHistory=True, soleSource=False,
                             estimatedUnitPrice=3250, suppliers=["EX-S1", "EX-S5"]),
    "0000-00-000-0002": dict(knownSource=True, quoteMatched=True, purchaseHistory=True, soleSource=False,
                             estimatedUnitPrice=3750, suppliers=["EX-S1", "EX-S3"]),
    "0000-00-000-0003": dict(knownSource=True, quoteMatched=False, purchaseHistory=True, soleSource=False,
                             estimatedUnitPrice=1375, suppliers=["EX-S2", "EX-S4"]),
}


def _nsn_facts(p: dict) -> dict:
    qty = int(p["quantity"]) if str(p["quantity"]).isdigit() else 1
    if p["nsn"] in EXAMPLE_FACTS:
        f = dict(EXAMPLE_FACTS[p["nsn"]])
        return {"nsn": p["nsn"], "partNumber": p["partNumber"], "quantity": qty,
                "estimatedRevenue": f["estimatedUnitPrice"] * qty, **f}
    h = _h(p["nsn"])
    unit = 500 + (h % 46) * 100
    return {"nsn": p["nsn"], "partNumber": p["partNumber"], "quantity": qty,
            "knownSource": h % 10 < 8, "quoteMatched": h % 3 != 0, "purchaseHistory": h % 4 != 0,
            "soleSource": h % 17 == 0, "estimatedUnitPrice": unit, "estimatedRevenue": unit * qty,
            "suppliers": [SUPPLIERS_ON_BENCH[(h >> i) % len(SUPPLIERS_ON_BENCH)][0] for i in (0, 3)]}


def _fact_pack(pairs: list[dict]) -> dict:
    facts = [_nsn_facts(p) for p in pairs]
    n = len(facts) or 1
    known = sum(f["knownSource"] for f in facts)
    verified = sum(f["knownSource"] and (f["quoteMatched"] or f["purchaseHistory"]) for f in facts)
    quote = sum(f["quoteMatched"] for f in facts)
    po = sum(f["purchaseHistory"] for f in facts)
    sole = sum(f["soleSource"] for f in facts)
    used = {s for f in facts for s in f["suppliers"]}
    active = sum(1 for s in SUPPLIERS_ON_BENCH if s[0] in used and s[3] == "Active")
    revenue = sum(f["estimatedRevenue"] for f in facts)
    coverage = round(verified / n * 100, 2)
    score = round(min(100.0, coverage * 0.7 + (quote / n) * 20 + (po / n) * 10), 2)
    band = "Pursue" if coverage > 75 and score >= 70 else "Partial" if coverage >= 50 else "Weak"
    conf = "High" if coverage >= 90 else "Medium" if coverage >= 60 else "Low"
    return {"_EXAMPLE": True, "totalPairs": len(facts), "knownSourceNsnCount": known, "newSourceNsnCount": len(facts) - known,
            "verifiedLineItems": verified, "quoteMatchedNsnCount": quote, "purchaseHistoryNsnCount": po,
            "noQuoteNsnCount": len(facts) - quote, "missingQuoteNsnCount": len(facts) - quote,
            "soleSourceNsnCount": sole, "activeSuppliers": active, "knownSuppliers": len(used),
            "evidenceCoveragePercentage": coverage, "overallScore": score, "band": band, "confidence": conf,
            "estimatedRevenue": revenue, "estimatedGrossProfit": round(revenue * 0.2), "bpHours": max(2, len(facts) * 2),
            "strategicFactor": 7, "_facts": facts, "_suppliers": sorted(used)}


def _job_view(job: dict) -> dict:
    if job["state"] == "queued" and time.time() - job["createdAt"] >= BUILD_SECONDS:
        job["state"] = "succeeded"
        job["factPack"] = _fact_pack(job["pairs"])
    out = {"jobId": job["jobId"], "state": job["state"], "opportunityId": job["opportunityId"], "nsnCount": len(job["pairs"])}
    if job["state"] == "succeeded":
        out["factPack"] = {k: v for k, v in job["factPack"].items() if not k.startswith("_")}
    return out


def _document(job: dict, narrative: dict) -> dict:
    fp = job["factPack"]
    facts, used = fp["_facts"], set(fp["_suppliers"])
    sup = [dict(supplierId=s[0], name=s[1], cage=s[2], status=s[3], onTimeDeliveryPct=s[4], termCode=s[5],
                matchedNsns=[f["nsn"] for f in facts if s[0] in f["suppliers"]])
           for s in SUPPLIERS_ON_BENCH if s[0] in used]
    for s in sup:
        s["score"] = round(40 + 10 * len(s["matchedNsns"]) + (s["onTimeDeliveryPct"] or 0) / 4, 2)
    metrics = {k: v for k, v in fp.items() if not k.startswith("_") and k not in ("band", "confidence", "overallScore")}
    qs = list(narrative["humanReviewQuestions"])
    return {
        "overallScore": fp["overallScore"], "band": fp["band"], "confidence": fp["confidence"],
        "calculationMethod": "Verified evidence count / total line items x 100",
        "evidenceStatus": f"{fp['evidenceCoveragePercentage']:g}% verified",
        "recommendedAction": narrative["recommendedAction"], "rationale": narrative["rationale"],
        "signals": narrative["signals"], "metricsUsed": metrics, "metricsExcludedAsUnavailable": [],
        "knownSources": {"count": fp["knownSourceNsnCount"], "sources": sup},
        "newSources": {"count": fp["newSourceNsnCount"],
                       "nsns": [f["nsn"] for f in facts if not f["knownSource"]]},
        "kpiSnapshot": {"lineItems": [{k: f[k] for k in ("nsn", "partNumber", "quantity", "estimatedUnitPrice",
                                                          "estimatedRevenue")} for f in facts],
                        "totalEstimatedRevenue": fp["estimatedRevenue"]},
        "supplierOverview": {"activeSuppliers": fp["activeSuppliers"], "knownSuppliers": fp["knownSuppliers"],
                             "topSuppliers": sorted(sup, key=lambda s: -s["score"])[:5]},
        "supplierPerformance": {"label": "Strong" if fp["activeSuppliers"] >= 3 else "Mixed"},
        "scoredSuppliers": sup,
        "nsnScores": [{"nsn": f["nsn"], "knownSource": f["knownSource"], "quoteMatched": f["quoteMatched"],
                       "purchaseHistory": f["purchaseHistory"], "soleSource": f["soleSource"]} for f in facts],
        "topPartsByValue": {"items": sorted(({"nsn": f["nsn"], "estimatedRevenue": f["estimatedRevenue"]} for f in facts),
                                            key=lambda x: -x["estimatedRevenue"])[:10]},
        "winVsBid": {"bids": 4, "wins": 3, "winRatePct": 75.0},
        "dataGaps": [] if fp["newSourceNsnCount"] == 0 else ["new-source NSNs need sourcing research"],
        "humanReviewQuestions": qs, "programId": None,
        "digitalProspect": {"opportunityGateAId": job["opportunityId"], "jobId": job["jobId"], "isExample": True,
                            "humanReviewQuestions": qs},
    }


def call_tool(name: str, args: dict[str, Any]) -> dict:
    if name == "register_opportunity_pairs":
        with _lock:
            _pairs[int(args["opportunityId"])] = [_norm_pair(p) for p in args["pairs"]]
        return {"ok": True, "count": len(args["pairs"])}
    if name == "get_opportunity_nsn_pairs":
        return {"opportunityId": int(args["opportunityId"]),
                "nsn_part_number_pairs": _pairs.get(int(args["opportunityId"]), EXAMPLE_PAIRS)}
    if name == "build_digital_prospectus":
        pairs = [_norm_pair(p) for p in args.get("pairs") or []]
        if not pairs or any(not p["nsn"] or not p["quantity"] for p in pairs):
            raise HTTPException(400, "pairs must be non-empty and every pair needs nsn and quantity")
        jid = str(uuid.uuid4())
        with _lock:
            _jobs[jid] = {"jobId": jid, "opportunityId": int(args["opportunityId"]), "pairs": pairs,
                          "state": "queued", "createdAt": time.time()}
        return {"jobId": jid, "state": "queued"}
    if name == "get_prospectus_job":
        job = _jobs.get(str(args["jobId"]))
        if not job:
            raise HTTPException(404, "Prospectus job was not found.")
        return _job_view(job)
    if name == "save_prospectus_narrative":
        job = _jobs.get(str(args["jobId"]))
        if not job or _job_view(job)["state"] != "succeeded":
            raise HTTPException(404, "Prospectus job was not found or not finished.")
        sig, qs = args.get("signals"), args.get("humanReviewQuestions")
        if not isinstance(sig, list) or len(sig) != 6:
            raise HTTPException(422, "signals must be an inline array of exactly 6")
        if not isinstance(qs, list) or len(qs) != 10 or not all(isinstance(q, str) and q.strip() for q in qs):
            raise HTTPException(422, "humanReviewQuestions must be an inline array of 10 non-empty strings")
        doc = _document(job, args)
        _docs[job["jobId"]] = doc
        return {"jobId": job["jobId"], "downloadUrl": f"{PUBLIC_URL}/downloads/{job['jobId']}.json",
                "bytes": len(str(doc))}
    raise HTTPException(404, f"unknown tool {name}")


@app.get("/health")
def health():
    return {"ok": True, "mock": True}


@app.get("/tools")
def list_tools():
    return {"tools": TOOLS}


@app.post("/tools/{name}")
def rest_call(name: str, args: dict):
    return call_tool(name, args)


@app.post("/mcp")
def jsonrpc(msg: dict):
    rid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
    try:
        if method == "initialize":
            result = {"protocolVersion": "2025-03-26", "serverInfo": {"name": "mock-client-mcp", "version": "1.0.0"},
                      "capabilities": {"tools": {}}}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            out = call_tool(params["name"], params.get("arguments") or {})
            import json as _json
            result = {"content": [{"type": "text", "text": _json.dumps(out)}], "structuredContent": out}
        else:
            return JSONResponse({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "method not found"}})
    except HTTPException as e:
        return JSONResponse({"jsonrpc": "2.0", "id": rid, "error": {"code": e.status_code, "message": e.detail}})
    return {"jsonrpc": "2.0", "id": rid, "result": result}


@app.get("/downloads/{job_id}.json")
def download(job_id: str):
    if job_id not in _docs:
        raise HTTPException(404, "no saved prospectus for this job")
    return _docs[job_id]
