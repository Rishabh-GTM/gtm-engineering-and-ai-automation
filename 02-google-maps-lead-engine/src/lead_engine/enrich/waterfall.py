"""Waterfall contact discovery: try providers cheapest-first, stop at the first verified email.

Order I ran: Apollo -> Amplemarket -> Prospeo -> Snov.io finder, then the Snov.io
verifier on anything not already verified. Every lookup draws from one CreditBudget,
so a batch can never spend more than the cap that was approved for it.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import List, Optional, Sequence

from .base import BudgetExceeded, CreditBudget, Match, Person, Provider

log = logging.getLogger("waterfall")


@dataclass
class WaterfallResult:
    match: Optional[Match]
    tried: List[str]
    stopped_by_budget: bool = False


def run_waterfall(person: Person, providers: Sequence[Provider], budget: CreditBudget,
                  verifier=None) -> WaterfallResult:
    tried: List[str] = []
    best: Optional[Match] = None
    for provider in providers:
        try:
            budget.spend(provider.cost_per_lookup)
        except BudgetExceeded:
            return WaterfallResult(best, tried, stopped_by_budget=True)
        tried.append(provider.name)
        try:
            m = provider.find(person)
        except Exception as exc:  # one provider failing never stops the waterfall
            log.info("%s failed: %s", provider.name, type(exc).__name__)
            continue
        if m and m.verified:
            return WaterfallResult(m, tried)
        if m and m.email and not best:
            best = m
    if best and verifier is not None and not best.verified:
        try:
            budget.spend(1)
            best.email_status = verifier(best.email) or best.email_status
        except BudgetExceeded:
            return WaterfallResult(best, tried, stopped_by_budget=True)
    return WaterfallResult(best, tried)
