"""Pydantic contracts. AI output schemas are the contracts in ../contracts; fields marked ASSUMED are agreed with the Client during UAT."""
from datetime import date
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


# ---------- AI output: Doc-Extraction (Opportunity Draft) ----------
class NsnPair(BaseModel):
    model_config = ConfigDict(extra="allow")
    nsn: str = ""
    part_number: str = ""
    quantity: str = ""

    @field_validator("part_number")
    @classmethod
    def strip_pn(cls, v: str) -> str:
        v = v.strip()
        return v[3:].strip() if v.upper().startswith("PN:") else v


class NsnExtract(BaseModel):
    model_config = ConfigDict(extra="allow")
    nsn_part_number_pairs: list[NsnPair]
    nsns: list[str] = []
    part_numbers: list[str] = []


_DRAFT_FIELDS = ["Business Unit", "Client", "Bidding Company", "Contact", "Parts Estimation", "Part Number",
                 "Description", "Opportunity Description", "Quantity", "Proj. Due Date", "Proj. Due Time",
                 "Est. REV ($)", "Est. GP ($)", "Project Length", "B&P Hours", "One Time", "Programmatic",
                 "Proposal Required", "Bid Before", "Won Before", "RFQ Number", "Strategic Factor",
                 "Risk Factor", "Why?", "Opportunity Notes"]


class OpportunityDraft(BaseModel):
    """Fixed-format draft. Every listed key must be present (empty string allowed), as in the demo."""
    model_config = ConfigDict(extra="allow", populate_by_name=True)
    nsn_extract: NsnExtract = Field(alias="NSN Part Number Extract")
    evidenceMap: dict = {}        # ASSUMED key
    summary: str = ""             # ASSUMED key

    @model_validator(mode="before")
    @classmethod
    def all_fields_present(cls, data):
        if isinstance(data, dict):
            missing = [k for k in _DRAFT_FIELDS if k not in data]
            if missing:
                raise ValueError(f"missing draft fields: {missing}")
            bad = [k for k in _DRAFT_FIELDS if not isinstance(data[k], str)]
            if bad:
                raise ValueError(f"draft fields must be strings: {bad}")
        return data


# ---------- AI output: Digital Prospectus ----------
SIGNAL_LABELS = {"Sourceability", "Supplier / quote / PO", "Evidence"}


class Signal(BaseModel):
    """Live MCP uses source/direction; older examples used label/polarity. Both accepted."""
    model_config = ConfigDict(extra="allow")
    label: str
    polarity: Literal["+", "-"]
    quote: str = Field(max_length=139)

    @model_validator(mode="before")
    @classmethod
    def normalize_mcp_keys(cls, data):
        if isinstance(data, dict):
            if "label" not in data and "source" in data:
                data = {**data, "label": data["source"]}
            if "polarity" not in data and "direction" in data:
                data = {**data, "polarity": data["direction"]}
        return data


class Prospectus(BaseModel):
    model_config = ConfigDict(extra="allow")
    overallScore: float | None = None
    band: str | None = None
    confidence: str | None = None
    evidenceCoveragePercentage: float = Field(ge=0, le=100)
    recommendedAction: str = Field(min_length=1, max_length=399)
    rationale: str = Field(min_length=1)
    signals: list[Signal] = Field(min_length=6, max_length=6)
    humanReviewQuestions: list[str] = Field(min_length=10, max_length=10)
    factPack: dict = {}  # optional; live MCP packs metrics under metricsUsed/knownSources/...

    @model_validator(mode="before")
    @classmethod
    def normalize_mcp_shape(cls, data):
        """Live MCP JSON nests coverage under metricsUsed and has no factPack key."""
        if isinstance(data, dict):
            data = dict(data)
            if "evidenceCoveragePercentage" not in data:
                metrics = data.get("metricsUsed") or {}
                if isinstance(metrics, dict) and "evidenceCoveragePercentage" in metrics:
                    data["evidenceCoveragePercentage"] = metrics["evidenceCoveragePercentage"]
            if "factPack" not in data:
                # Preserve structured MCP sections so callers can still read them via extra fields.
                pack = {}
                for key in ("metricsUsed", "knownSources", "newSources", "kpiSnapshot",
                            "supplierOverview", "supplierPerformance", "winVsBid", "dataGaps"):
                    if key in data:
                        pack[key] = data[key]
                if pack:
                    data["factPack"] = pack
        return data

    @model_validator(mode="after")
    def rules(self):
        want = "Proceed to Gate A." if self.evidenceCoveragePercentage > 75 else "More research is needed before Gate A."
        if not self.recommendedAction.startswith(want):
            raise ValueError(f'recommendedAction must start with "{want}" for coverage {self.evidenceCoveragePercentage}')
        pairs = {(s.label, s.polarity) for s in self.signals}
        need = {(l, p) for l in SIGNAL_LABELS for p in "+-"}
        if pairs != need:
            raise ValueError(f"signals must be one + and one - row for each of {sorted(SIGNAL_LABELS)}")
        if any(not q.strip() for q in self.humanReviewQuestions):
            raise ValueError("humanReviewQuestions must be non-empty")
        return self


RESULT_SCHEMAS = {"extract": OpportunityDraft, "prospectus": Prospectus}


# ---------- worker API ----------
class ClaimRequest(BaseModel):
    workerId: str = Field(min_length=1, max_length=100)
    types: list[Literal["extract", "prospectus"]] | None = None
    leaseSeconds: int | None = Field(None, ge=1, le=3600)


class ResultRequest(BaseModel):
    workerId: str
    idempotencyKey: str
    output: dict
    durationMs: int | None = None


class FailRequest(BaseModel):
    workerId: str
    idempotencyKey: str
    error: str = Field(min_length=1)
    detail: str | None = None
    retryable: bool = True


class HeartbeatRequest(BaseModel):
    workerId: str
    idempotencyKey: str
    extendSeconds: int = Field(600, ge=1, le=3600)


# ---------- frontend API ----------
class OpportunityCreate(BaseModel):
    title: str
    client: str | None = None
    rfq_number: str | None = None
    due_date: date | None = None
    est_revenue: float | None = None


class DraftUpdate(BaseModel):
    draft: dict


class DecisionIn(BaseModel):
    decision: Literal["pass", "partial", "no_bid"]
    notes: str | None = None


class SupplierIn(BaseModel):
    name: str
    cage: str | None = None
    status: str = "active"
    on_time_delivery_pct: float | None = None
    notes: str | None = None
