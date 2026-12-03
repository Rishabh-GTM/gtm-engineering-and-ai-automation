import pytest
from pydantic import ValidationError
from app.schemas import Prospectus, OpportunityDraft
from app.examples import example_prospectus, example_draft


def test_valid_examples():
    Prospectus.model_validate(example_prospectus())
    Prospectus.model_validate(example_prospectus(60))
    d = OpportunityDraft.model_validate(example_draft())
    assert d.nsn_extract.nsn_part_number_pairs[0].part_number == "EX-76001-A"  # PN: stripped


@pytest.mark.parametrize("mutate", [
    lambda p: p.update(recommendedAction="Proceed to Gate A. " + "x" * 400),
    lambda p: p.update(signals=p["signals"][:5]),
    lambda p: p.update(signals=p["signals"] + p["signals"][:1]),
    lambda p: p.update(humanReviewQuestions=p["humanReviewQuestions"][:9]),
    lambda p: p.update(humanReviewQuestions=p["humanReviewQuestions"] + ["11?"]),
    lambda p: p["signals"][0].update(quote="q" * 140),
    lambda p: p["signals"][0].update(polarity="?"),
    lambda p: p.update(recommendedAction="More research is needed before Gate A. x"),  # wrong phrase for 91%
    lambda p: p.pop("rationale"),
    lambda p: p.update(signals=[dict(s, label="Sourceability") for s in p["signals"]]),
])
def test_invalid_prospectus(mutate):
    p = example_prospectus()
    mutate(p)
    with pytest.raises(ValidationError):
        Prospectus.model_validate(p)


def test_low_coverage_phrase():
    p = example_prospectus(60)
    p["recommendedAction"] = "Proceed to Gate A. nope"
    with pytest.raises(ValidationError):
        Prospectus.model_validate(p)


def test_draft_missing_field():
    d = example_draft(); d.pop("Client")
    with pytest.raises(ValidationError):
        OpportunityDraft.model_validate(d)
    d = example_draft(); d.pop("NSN Part Number Extract")
    with pytest.raises(ValidationError):
        OpportunityDraft.model_validate(d)


def test_live_mcp_prospectus_shape():
    """Live MCP uses source/direction and nests coverage under metricsUsed (GA-995 sample)."""
    live = {
        "overallScore": 100, "band": "Pursue", "confidence": "High",
        "evidenceStatus": "100% verified",
        "metricsUsed": {"evidenceCoveragePercentage": 100, "quoteMatchedNsnCount": 0, "purchaseHistoryNsnCount": 2},
        "recommendedAction": "Proceed to Gate A. 2 known-source vs 0 new-source NSNs. [EXAMPLE]",
        "rationale": "EXAMPLE: evidence coverage is 100% with 2 verified line items.",
        "signals": [
            {"direction": "+", "source": "Sourceability", "quote": "2 NSNs already have a known source."},
            {"direction": "-", "source": "Sourceability", "quote": "0 NSNs need a new source."},
            {"direction": "+", "source": "Supplier / quote / PO", "quote": "2 NSNs show purchase history."},
            {"direction": "-", "source": "Supplier / quote / PO", "quote": "0 NSNs are quote-matched."},
            {"direction": "+", "source": "Evidence", "quote": "Evidence coverage is 100% with 2 verified items."},
            {"direction": "-", "source": "Evidence", "quote": "No unverified NSNs in this pack."},
        ],
        "humanReviewQuestions": [f"EXAMPLE question {i}?" for i in range(1, 11)],
        "knownSources": {"count": 2},
        "newSources": {"count": 0},
    }
    p = Prospectus.model_validate(live)
    assert p.evidenceCoveragePercentage == 100
    assert p.signals[0].label == "Sourceability"
    assert p.signals[0].polarity == "+"
    assert "metricsUsed" in p.factPack
