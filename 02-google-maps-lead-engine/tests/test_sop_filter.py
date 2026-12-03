from collections import Counter

from lead_engine.enrich.base import CreditBudget, Match, Person
from lead_engine.enrich.waterfall import run_waterfall
from lead_engine.geo import ZipFence
from lead_engine.sop_filter import ChainMatcher, SopRules, apply_sop, clean_email, dedupe


def row(i, **kw):
    base = {
        "business_name": f"biz-{i}", "phone": f"000000{i:04d}", "place_id": f"pid-{i}",
        "zip": "00001", "full_address": f"addr-{i} 00001", "website": "", "email": "",
        "google_rating": "", "google_maps_url": "", "notes": "", "state": "", "city": "",
        "county": "", "latitude": "", "longitude": "", "rating_bucket": "", "priority": "",
        "_rating": 4.0, "_reviews": 25,
    }
    base.update(kw)
    return base


FENCE = ZipFence([{"name": "Town A", "state": "XX", "county": "County A", "zips": ["00001"]}], ["00009"])
RULES = SopRules(in_geofence=FENCE, is_chain=ChainMatcher(["arco", "olive garden"]))


def test_geofence_and_reject_list():
    res = apply_sop([row(1), row(2, zip="00009"), row(3, zip="00002")], RULES)
    assert [r["business_name"] for r in res.main] == ["biz-1"]
    assert res.stats["geo_out"] == 2


def test_rating_buckets():
    res = apply_sop([row(1, _rating=4.6), row(2, _rating=None, _reviews=0), row(3, _rating=4.4)], RULES)
    assert [r["business_name"] for r in res.main] == ["biz-3"]
    assert [r["priority"] for r in res.visibility] == ["Visibility"]


def test_short_chain_tokens_use_word_boundaries():
    m = ChainMatcher(["arco"])
    assert m("ARCO station 12")
    assert not m("calicarcomobile")


def test_dedupe_keeps_most_complete_row():
    a = row(1, website="", place_id="same")
    b = row(2, website="https://x.invalid", place_id="same")
    out = dedupe([a, b], Counter())
    assert len(out) == 1 and out[0]["website"]


def test_multi_location_operator_dropped():
    rows = [row(i, business_name="same-name", phone=f"1{i}", place_id=f"p{i}", full_address=f"a{i}") for i in range(3)]
    res = apply_sop(rows, RULES)
    assert res.main == [] and res.stats["multi_location"] == 3


def test_hot_needs_reviews_and_website():
    res = apply_sop([row(1, website="https://x.invalid"), row(2)], RULES)
    assert {r["business_name"]: r["priority"] for r in res.main} == {"biz-1": "Hot", "biz-2": "Warm"}


def test_email_hygiene():
    assert clean_email("logo@2x.png, test@x.org, owner@site.invalid") == "owner@site.invalid"
    assert clean_email("info@realsite.example") == "info@realsite.example"


class Fake:
    def __init__(self, name, match):
        self.name, self.cost_per_lookup, self._m = name, 1, match

    def find(self, _):
        return self._m


def test_waterfall_stops_at_first_verified_and_respects_cap():
    providers = [Fake("a", None), Fake("b", Match(email="x@y.org", email_status="valid", source="b")), Fake("c", None)]
    res = run_waterfall(Person(first_name="f", domain="y.org"), providers, CreditBudget(10))
    assert res.match.source == "b" and res.tried == ["a", "b"]
    res = run_waterfall(Person(), providers, CreditBudget(1))
    assert res.stopped_by_budget and res.tried == ["a"]
