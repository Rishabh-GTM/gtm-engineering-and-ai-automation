"""Fit + intent scoring that a rep can read line by line.

fit    (0-100): ICP vertical, headcount band, US geography, persona title,
                technographic gaps and reputation gap. Weights live in icp.yaml.
intent (0-100): sum of live signals, each decayed by its half-life, capped at 100.
total         : 0.5 * fit + 0.5 * intent, then a tier from icp.yaml.

Every point comes with a reason string, because a score reps cannot explain is a
score reps will not trust.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable, List, Optional, Tuple

from . import config
from .models import Account, Score, Signal

US_STATES = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS",
    "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC",
    "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
}


def fit_score(acc: Account, icp: Optional[dict] = None) -> Tuple[int, List[str]]:
    icp = icp or config.load("icp.yaml")
    w, pts, why = icp["weights"], 0, []
    verticals = {v.lower() for group in icp["verticals"].values() for v in group}
    if acc.vertical and acc.vertical.lower() in verticals:
        pts += w["vertical"]; why.append(f"+{w['vertical']} ICP vertical ({acc.vertical})")
    if acc.headcount is not None:
        lo, hi = icp["headcount"]["sweet_spot"]
        alo, ahi = icp["headcount"]["acceptable"]
        if lo <= acc.headcount <= hi:
            pts += w["headcount"]; why.append(f"+{w['headcount']} headcount {acc.headcount} in sweet spot")
        elif alo <= acc.headcount <= ahi:
            half = w["headcount"] // 2
            pts += half; why.append(f"+{half} headcount {acc.headcount} acceptable")
    if acc.state.upper() in US_STATES:
        pts += w["geography"]; why.append(f"+{w['geography']} US ({acc.state.upper()})")
    titles = config.icp_titles()
    if any(t.lower() in titles for t in acc.contact_titles):
        pts += w["persona"]; why.append(f"+{w['persona']} ICP persona on file")
    if set(acc.technographics) & set(icp["technographic"]["positive"]):
        pts += w["technographic"]; why.append(f"+{w['technographic']} technographic gap")
    if acc.google_rating is not None and acc.google_rating <= icp["reputation"]["target_max_rating"]:
        pts += w["reputation"]; why.append(f"+{w['reputation']} rating {acc.google_rating} has room to grow")
    return min(pts, 100), why


def decayed(weight: float, age_days: float, half_life_days: float) -> float:
    return weight * 0.5 ** (max(age_days, 0) / half_life_days)


def intent_score(signals: Iterable[Signal], now: Optional[datetime] = None,
                 catalog: Optional[dict] = None) -> Tuple[int, List[str]]:
    now = now or datetime.now(timezone.utc)
    catalog = catalog or config.load("signals.yaml")
    defs, retired = catalog["signals"], set(catalog.get("retired") or [])
    total, why = 0.0, []
    best: dict = {}
    for s in signals:   # one signal per type counts: the freshest
        if s.type in retired or s.type not in defs:
            continue
        if s.type not in best or s.occurred_at > best[s.type].occurred_at:
            best[s.type] = s
    for stype, s in best.items():
        d = defs[stype]
        age = (now - s.occurred_at).total_seconds() / 86400
        pts = decayed(d["weight"], age, d["half_life_days"])
        if pts >= 1:
            total += pts
            why.append(f"+{pts:.0f} {stype} ({age:.0f}d old, via {s.source})")
    return min(int(round(total)), 100), why


def tier_for(total: int, icp: Optional[dict] = None) -> str:
    tiers = (icp or config.load("icp.yaml"))["tiers"]
    for name in ("A", "B", "C"):
        if total >= tiers[name]:
            return name
    return "D"


def score(acc: Account, signals: Iterable[Signal], now: Optional[datetime] = None) -> Score:
    fit, fwhy = fit_score(acc)
    intent, iwhy = intent_score(signals, now)
    total = round(0.5 * fit + 0.5 * intent)
    return Score(fit=fit, intent=intent, total=total, tier=tier_for(total), reasons=fwhy + iwhy)
