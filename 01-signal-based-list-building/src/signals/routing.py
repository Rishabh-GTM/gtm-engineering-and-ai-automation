"""Routing and assignment by territory, segment and capacity, with a speed-to-lead SLA.

Rules, in order:
1. Existing owner in the CRM keeps the account (no ping-pong between reps).
2. Otherwise pick reps whose territory covers the state and whose segment covers
   the headcount; SDRs first, AEs only for mid-market.
3. Among eligible reps, lowest load today wins; ties go round-robin.
4. Nobody eligible or everyone at capacity -> fallback queue, flagged for a lead.
SLA minutes come from the tier (A/B/C) or 'inbound' for hand-raisers.
"""
from __future__ import annotations

import itertools
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional

from . import config
from .models import Account, Assignment


class Router:
    def __init__(self, cfg: Optional[dict] = None):
        self.cfg = cfg or config.load("routing.yaml")
        self.state_to_territory = {s: t for t, states in self.cfg["territories"].items() for s in states}
        self.load_today: Dict[str, int] = defaultdict(int)
        self._rr = itertools.count()

    def segment_for(self, acc: Account) -> str:
        hc = acc.headcount or 0
        for name, rule in self.cfg["segments"].items():
            if hc <= rule["max_headcount"]:
                return name
        return list(self.cfg["segments"])[-1]

    def assign(self, acc: Account, tier: str, inbound: bool = False,
               now: Optional[datetime] = None) -> Assignment:
        now = now or datetime.now(timezone.utc)
        sla = self.cfg["sla_minutes"].get("inbound" if inbound else tier, 24 * 60)
        territory = self.state_to_territory.get((acc.state or "").upper(), "Unassigned")
        segment = self.segment_for(acc)
        due = now + timedelta(minutes=sla)

        if acc.owner_id:
            self.load_today[acc.owner_id] += 1
            return Assignment(acc.owner_id, territory, segment, sla, due, "existing CRM owner")

        eligible = [r for r in self.cfg["reps"]
                    if territory in r["territories"] and segment in r["segments"]
                    and self.load_today[r["id"]] < r["capacity_per_day"]]
        sdrs = [r for r in eligible if r["role"] == "SDR"]
        pool = sdrs or eligible
        if not pool:
            return Assignment(self.cfg["fallback_owner"], territory, segment, sla, due,
                              "no eligible rep with capacity; fallback queue")
        low = min(self.load_today[r["id"]] for r in pool)
        tied = [r for r in pool if self.load_today[r["id"]] == low]
        rep = tied[next(self._rr) % len(tied)]
        self.load_today[rep["id"]] += 1
        return Assignment(rep["id"], territory, segment, sla, due,
                          f"{rep['role']} for {territory}/{segment}, lowest load")
