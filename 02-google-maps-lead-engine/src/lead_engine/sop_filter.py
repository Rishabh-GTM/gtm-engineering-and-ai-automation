"""SOP filters for raw gosom CSVs. Never invents data: a field Maps did not return stays blank.

Filter order (SOP v1.0):
  1. Geofence      ZIP allow/reject list, or county point-in-polygon for metros
  2. Reputation    rating <= 4.4 is the target bucket; no rating or < 3 reviews goes to
                   a separate Visibility list; >= 4.5 is dropped or tagged (config)
  3. Chains        national chain/franchise denylist; 5,000+ reviews -> manual review
  4. Dedupe        place_id, then normalized name + phone digits; keep the most complete row;
                   then drop any name seen at 3+ addresses (multi-location operator)
  5. Priority      Hot = target rating, 20+ reviews and a website; otherwise Warm
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Tuple

from .schema import HEADERS

BAD_EMAIL_PARTS = (
    "domain.com", "example.", "sentry", "wixpress", "godaddy", "@2x", ".png", ".jpg", ".webp",
    "yourname", "email.com", "name@", "user@", "test@", "squarespace", "wordpress", "mysite",
)
EMAIL_RE = re.compile(r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}")


def norm(s: Optional[str]) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def digits(s: Optional[str]) -> str:
    return re.sub(r"\D", "", s or "")


def pick(row: dict, *keys: str) -> str:
    lower = {k.lower(): v for k, v in row.items()}
    for k in keys:
        v = row.get(k, lower.get(k.lower()))
        if v not in (None, ""):
            return str(v).strip()
    return ""


def clean_email(raw: str) -> str:
    """gosom scrapes emails off websites; drop placeholders, image names and platform addresses."""
    for e in re.split(r"[,;\s]+", (raw or "").lower()):
        e = e.strip()
        if e and EMAIL_RE.fullmatch(e) and not any(b in e for b in BAD_EMAIL_PARTS):
            return e
    return ""


def parse_complete_address(raw: dict) -> Tuple[str, str, str]:
    try:
        ca = json.loads(raw.get("complete_address") or "{}")
        return ca.get("city", ""), ca.get("state", ""), (ca.get("postal_code") or "")[:5]
    except (ValueError, TypeError):
        return "", "", ""


def map_row(raw: dict, vertical: str, source_query: str, scrape_date: str) -> dict:
    address = pick(raw, "address", "full_address")
    city, state, zip5 = parse_complete_address(raw)
    if not zip5:
        m = re.findall(r"\b(\d{5})(?:-\d{4})?\b", address)
        zip5 = m[-1] if m else ""
    rating_s = pick(raw, "review_rating", "rating", "google_rating")
    reviews_s = pick(raw, "review_count", "reviews", "reviews_count")
    try:
        rating = float(rating_s) if rating_s else None
    except ValueError:
        rating = None
    try:
        reviews = int(float(reviews_s)) if reviews_s else 0
    except ValueError:
        reviews = 0
    return {
        "business_name": pick(raw, "title", "name", "business_name"),
        "industry_vertical": vertical,
        "category": pick(raw, "category", "categories", "type"),
        "city": city, "state": state, "zip": zip5, "county": "",
        "phone": pick(raw, "phone", "phone_number"),
        "website": pick(raw, "website", "web_site"),
        "email": clean_email(pick(raw, "emails", "email")),
        "google_rating": "" if rating is None else rating,
        "review_count": reviews if reviews_s else "",
        "rating_bucket": "", "priority": "",
        "full_address": address,
        "latitude": pick(raw, "latitude", "lat"),
        "longitude": pick(raw, "longitude", "lon", "lng"),
        "google_maps_url": pick(raw, "link", "google_maps_url"),
        "place_id": pick(raw, "place_id", "cid", "data_id"),
        "headcount": "", "headcount_source": "", "lead_status": "",
        "source_city_query": source_query, "scrape_date": scrape_date, "notes": "",
        "_rating": rating, "_reviews": reviews,
    }


class ChainMatcher:
    """Substring match for long names, word-boundary match for short tokens."""

    def __init__(self, names: Iterable[str]):
        self.long, self.short = [], []
        for n in names:
            n = norm(n)
            if not n:
                continue
            if len(re.sub(r"[^a-z0-9]", "", n)) <= 4:
                self.short.append(re.compile(r"(?:^|[^a-z0-9])" + re.escape(n) + r"(?:[^a-z0-9]|$)"))
            else:
                self.long.append(n)

    def __call__(self, business_name: str) -> bool:
        n = norm(business_name)
        return any(c in n for c in self.long) or any(p.search(n) for p in self.short)


def filled_score(r: dict) -> int:
    return sum(1 for k in ("website", "email", "phone", "google_rating", "google_maps_url") if r.get(k))


def _np_key(r: dict) -> Optional[str]:
    return norm(r["business_name"]) + "|" + digits(r["phone"]) if r.get("phone") else None


def dedupe(rows: List[dict], stats: Counter) -> List[dict]:
    seen_pid, seen_np, out = set(), set(), []
    for r in sorted(rows, key=lambda r: -filled_score(r)):
        pid, np_ = r.get("place_id"), _np_key(r)
        if (pid and pid in seen_pid) or (np_ and np_ in seen_np):
            stats["dupe"] += 1
            continue
        if pid:
            seen_pid.add(pid)
        if np_:
            seen_np.add(np_)
        out.append(r)
    return out


@dataclass
class SopRules:
    in_geofence: Callable[[dict], bool]
    is_chain: Callable[[str], bool]
    drop_high_rating: bool = True        # SOP v1.0 drops >= 4.5; metro runs kept them tagged
    target_max_rating: float = 4.4
    min_reviews_for_rating: int = 3
    hot_min_reviews: int = 20
    manual_review_reviews: int = 5000
    multi_location_threshold: int = 3


@dataclass
class FilterResult:
    main: List[dict] = field(default_factory=list)
    visibility: List[dict] = field(default_factory=list)
    stats: Counter = field(default_factory=Counter)


def apply_sop(rows: Iterable[dict], rules: SopRules) -> FilterResult:
    res = FilterResult()
    st = res.stats
    main, vis = [], []
    for r in rows:
        st["raw"] += 1
        if not rules.in_geofence(r):
            st["geo_out"] += 1
            continue
        rating, reviews = r["_rating"], r["_reviews"]
        if rating is None or reviews < rules.min_reviews_for_rating:
            r["rating_bucket"], r["priority"] = "no_reputation_data", "Visibility"
            vis.append(r)
        elif rating > rules.target_max_rating:
            if rules.drop_high_rating:
                st["high_rating_dropped"] += 1
                continue
            r["rating_bucket"], r["notes"] = "high_rating", "high_rating"
            main.append(r)
        else:
            r["rating_bucket"] = "target"
            main.append(r)

    def drop_chains(lst: List[dict]) -> List[dict]:
        kept = []
        for r in lst:
            if rules.is_chain(r["business_name"]):
                st["chain"] += 1
            elif r["_reviews"] >= rules.manual_review_reviews:
                st["manual_review"] += 1
            else:
                kept.append(r)
        return kept

    main, vis = dedupe(drop_chains(main), st), dedupe(drop_chains(vis), st)

    # A business already on the main list never also sits on the Visibility list.
    main_keys = {r["place_id"] for r in main if r["place_id"]} | {k for k in map(_np_key, main) if k}
    vis = [r for r in vis if r["place_id"] not in main_keys and _np_key(r) not in main_keys]

    # Same name at 3+ addresses = a multi-location operator, not owner-operated.
    addrs: Dict[str, set] = defaultdict(set)
    for r in main + vis:
        addrs[norm(r["business_name"])].add(norm(r["full_address"]) or r["place_id"])
    multi = {n for n, a in addrs.items() if len(a) >= rules.multi_location_threshold}
    before = len(main) + len(vis)
    main = [r for r in main if norm(r["business_name"]) not in multi]
    vis = [r for r in vis if norm(r["business_name"]) not in multi]
    st["multi_location"] = before - len(main) - len(vis)

    for r in main:
        hot = (r["rating_bucket"] == "target" and r["_reviews"] >= rules.hot_min_reviews and r["website"])
        r["priority"] = "Hot" if hot else "Warm"
    for r in main + vis:
        r.pop("_rating", None)
        r.pop("_reviews", None)
    res.main, res.visibility = main, vis
    st["main"], st["visibility"] = len(main), len(vis)
    return res


def read_raw(path: Path) -> List[dict]:
    with path.open(newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def write_csv(path: Path, rows: List[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=HEADERS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({h: r.get(h, "") for h in HEADERS})
