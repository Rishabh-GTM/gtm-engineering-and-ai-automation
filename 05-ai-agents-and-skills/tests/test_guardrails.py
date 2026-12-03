import pytest

from agent_guardrails import (ApprovalGate, ApprovalRequired, CreditLedger, check_numbers_grounded,
                              validate_research_json)
from agent_guardrails.budget import CapReached


def test_relayed_or_vague_approval_does_not_count():
    g = ApprovalGate(owner="owner", owning_channel="outbound-chat")
    assert not g.record("camp-1", "owner", "other-chat", "yes")
    assert not g.record("camp-1", "someone", "outbound-chat", "yes")
    assert not g.record("camp-1", "owner", "outbound-chat", "looks fine i guess")
    with pytest.raises(ApprovalRequired):
        g.require("send_email", "camp-1")


def test_one_approval_one_action():
    g = ApprovalGate(owner="owner", owning_channel="outbound-chat")
    assert g.record("camp-1", "owner", "outbound-chat", "Yes, send it")
    assert g.require("send_email", "camp-1")
    with pytest.raises(ApprovalRequired):
        g.require("send_email", "camp-1")
    assert g.require("draft_email", "anything") is None


def test_ledger_survives_restart(tmp_path):
    p = tmp_path / "ledger.json"
    CreditLedger(p, "run-a", cap=3).spend(2, "lookup")
    again = CreditLedger(p, "run-a", cap=3)
    assert again.spent == 2
    with pytest.raises(CapReached):
        again.spend(2, "lookup")


def test_invented_numbers_are_flagged():
    assert check_numbers_grounded("Sent 120 emails, 27 opens", ["sent: 120", "opens: 27"]) == []
    assert check_numbers_grounded("Reply rate 12%", ["sent: 120"]) == ["12%"]


def test_research_json_needs_evidence():
    assert validate_research_json("unknown", ["ownership"])[0]
    assert not validate_research_json('{"ownership": "independent"}', ["ownership"])[0]
    ok = '{"ownership": "independent", "evidence_url": "https://x.invalid/about"}'
    assert validate_research_json(ok, ["ownership"]) == (True, "ok")
