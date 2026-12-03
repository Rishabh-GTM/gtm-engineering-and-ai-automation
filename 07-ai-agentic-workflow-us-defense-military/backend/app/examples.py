"""EXAMPLE DATA ONLY. Loads the sanitized sample AI outputs from examples/REQ-US-DEF-2026-EXAMPLE.

Nothing here is real Client, supplier or solicitation data.
"""
import copy
import json
import pathlib

EXAMPLE_DIR = pathlib.Path(__file__).resolve().parent.parent / "examples" / "REQ-US-DEF-2026-EXAMPLE"
DRAFT_FIELDS = ["Business Unit", "Client", "Bidding Company", "Contact", "Parts Estimation", "Part Number",
                "Description", "Opportunity Description", "Quantity", "Proj. Due Date", "Proj. Due Time",
                "Est. REV ($)", "Est. GP ($)", "Project Length", "B&P Hours", "One Time", "Programmatic",
                "Proposal Required", "Bid Before", "Won Before", "RFQ Number", "Strategic Factor",
                "Risk Factor", "Why?", "Opportunity Notes"]


def _load(name: str) -> dict:
    return json.loads((EXAMPLE_DIR / name).read_text())


def example_draft() -> dict:
    """25-field Opportunity Draft. The first part number keeps a raw 'PN:' prefix to show the backend strips it."""
    d = _load("opportunity_draft.EXAMPLE.json")
    pairs = d["NSN Part Number Extract"]["nsn_part_number_pairs"]
    pairs[0]["part_number"] = "PN: " + pairs[0]["part_number"]
    return d


def example_prospectus(coverage: float = 100) -> dict:
    """23-key Digital Prospectus. coverage <= 75 switches the required opening phrase."""
    p = copy.deepcopy(_load("digital_prospectus.EXAMPLE.json"))
    p["metricsUsed"]["evidenceCoveragePercentage"] = coverage
    if coverage <= 75:
        for key in ("recommendedAction", "rationale"):
            p[key] = p[key].replace("Proceed to Gate A", "More research is needed before Gate A", 1)
        p["band"], p["confidence"] = "Partial", "Medium"
    return p


def example_invalid_prospectus() -> dict:
    return _load("prospectus_invalid.EXAMPLE.json")
