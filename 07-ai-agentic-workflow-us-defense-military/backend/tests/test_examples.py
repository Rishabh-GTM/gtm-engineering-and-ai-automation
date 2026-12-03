"""The published EXAMPLE JSONs must satisfy (or, for the invalid one, violate) the backend contracts."""
import pytest
from pydantic import ValidationError
from app.examples import example_draft, example_prospectus, example_invalid_prospectus, DRAFT_FIELDS
from app.schemas import OpportunityDraft, Prospectus

PROSPECTUS_KEYS = ["overallScore", "band", "confidence", "calculationMethod", "evidenceStatus", "recommendedAction",
                   "rationale", "signals", "metricsUsed", "metricsExcludedAsUnavailable", "knownSources", "newSources",
                   "kpiSnapshot", "supplierOverview", "supplierPerformance", "scoredSuppliers", "nsnScores",
                   "topPartsByValue", "winVsBid", "dataGaps", "humanReviewQuestions", "programId", "digitalProspect"]


def test_draft_example_has_exactly_25_fields_plus_extract():
    d = example_draft()
    assert len(DRAFT_FIELDS) == 25 and all(k in d for k in DRAFT_FIELDS)
    parsed = OpportunityDraft.model_validate(d)
    assert len(parsed.nsn_extract.nsn_part_number_pairs) == 3


def test_prospectus_example_has_the_23_keys_and_passes():
    p = example_prospectus()
    assert list(p.keys()) == PROSPECTUS_KEYS
    parsed = Prospectus.model_validate(p)
    assert parsed.evidenceCoveragePercentage == 100 and len(parsed.signals) == 6
    assert p["digitalProspect"]["humanReviewQuestions"] == p["humanReviewQuestions"]


def test_invalid_example_is_rejected():
    with pytest.raises(ValidationError):
        Prospectus.model_validate(example_invalid_prospectus())


def test_examples_are_clearly_fake():
    import json
    blob = json.dumps([example_draft(), example_prospectus()])
    assert "0000-00-000-000" in blob and "EXAMPLE" in blob
