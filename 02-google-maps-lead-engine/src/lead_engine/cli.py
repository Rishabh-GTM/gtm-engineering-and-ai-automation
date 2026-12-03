"""Command line: plan -> scrape -> filter -> enrich.

  python -m lead_engine.cli scrape  --places places.yaml --prefix TX --ports 8080 8081 8082
  python -m lead_engine.cli filter  --raw data/raw --geofence config/geofence.yaml --out data/clean
  python -m lead_engine.cli enrich  --contacts data/contacts.csv --cap 300 --out data/enriched.csv
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
from pathlib import Path

import yaml

from . import config
from .enrich.base import CreditBudget, Person
from .enrich.waterfall import run_waterfall
from .geo import CountyFence, ZipFence, county_to_metro_from_file
from .job_grid import Place, build_grid
from .runner import run
from .sop_filter import ChainMatcher, SopRules, apply_sop, map_row, read_raw, write_csv


def cmd_scrape(a: argparse.Namespace) -> None:
    places_cfg = yaml.safe_load(Path(a.places).read_text())
    places = [Place(**p) for p in places_cfg["places"]]
    jobs = build_grid(a.prefix, places, config.verticals())
    print(f"{len(jobs)} jobs ({len(places)} places x {len(config.verticals())} verticals)")
    run(jobs, a.ports, config.job_defaults(), Path(a.raw), Path(a.status))


def _fence(cfg: dict):
    if cfg["mode"] == "zip":
        return ZipFence(cfg["zip"]["cities"], cfg["zip"].get("reject_zips", []))
    m = cfg["metro"]
    c2m = county_to_metro_from_file(Path(m["metros_file"]), m["state_fips"])
    return CountyFence(Path(m["county_shapefile"]), m["state_fips"], c2m, m["state_abbr"])


def cmd_filter(a: argparse.Namespace) -> None:
    gcfg = yaml.safe_load(Path(a.geofence).read_text())
    rules = SopRules(in_geofence=_fence(gcfg), is_chain=ChainMatcher(config.chain_denylist()),
                     drop_high_rating=gcfg.get("drop_high_rating", True))
    status = json.loads(Path(a.status).read_text()) if a.status and Path(a.status).exists() else {}
    today = dt.date.today().isoformat()
    rows = []
    for path in sorted(Path(a.raw).glob("*.csv")):
        meta = status.get(path.stem, {})
        vertical = meta.get("vertical") or path.stem.split("_", 2)[-1]
        query = meta.get("city", "")
        rows += [map_row(r, vertical.replace("_", " "), query, today) for r in read_raw(path)]
    res = apply_sop(rows, rules)
    out = Path(a.out)
    write_csv(out / f"master_{today}.csv", res.main)
    write_csv(out / f"visibility_{today}.csv", res.visibility)
    (out / f"report_{today}.json").write_text(json.dumps(dict(res.stats), indent=1))
    print(json.dumps(dict(res.stats), indent=1))


def cmd_enrich(a: argparse.Namespace) -> None:
    from .enrich.providers import Amplemarket, Apollo, Prospeo, Snov

    titles = {t.lower() for t in Path(config.CONFIG_DIR / "icp_titles.txt").read_text().splitlines()
              if t and not t.startswith("#")}
    snov = Snov()
    providers = [Apollo(), Amplemarket(), Prospeo(), snov]
    budget = CreditBudget(a.cap)
    with open(a.contacts, newline="", encoding="utf-8") as fh, open(a.out, "w", newline="", encoding="utf-8") as fo:
        reader = csv.DictReader(fh)
        fields = list(reader.fieldnames or []) + ["email", "email_status", "email_source", "providers_tried"]
        w = csv.DictWriter(fo, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for row in reader:
            if row.get("title", "").lower() not in titles:
                continue  # ICP titles only: C-suite through Manager
            p = Person(row.get("first_name", ""), row.get("last_name", ""), row.get("title", ""),
                       row.get("company", ""), row.get("domain", ""), row.get("linkedin_url", ""))
            res = run_waterfall(p, providers, budget, verifier=snov.verify)
            if res.match:
                row.update(email=res.match.email, email_status=res.match.email_status,
                           email_source=res.match.source)
            row["providers_tried"] = ">".join(res.tried)
            w.writerow(row)
            if res.stopped_by_budget:
                print(f"credit cap {a.cap} reached; stopping")
                break
    print(f"credits spent: {budget.spent}/{a.cap}")


def main() -> None:
    ap = argparse.ArgumentParser(prog="lead_engine")
    sub = ap.add_subparsers(required=True)
    s = sub.add_parser("scrape")
    s.add_argument("--places", required=True)
    s.add_argument("--prefix", required=True)
    s.add_argument("--ports", type=int, nargs="+", default=[8080])
    s.add_argument("--raw", default="data/raw")
    s.add_argument("--status", default="data/jobs_status.json")
    s.set_defaults(fn=cmd_scrape)
    f = sub.add_parser("filter")
    f.add_argument("--raw", default="data/raw")
    f.add_argument("--geofence", required=True)
    f.add_argument("--status", default="data/jobs_status.json")
    f.add_argument("--out", default="data/clean")
    f.set_defaults(fn=cmd_filter)
    e = sub.add_parser("enrich")
    e.add_argument("--contacts", required=True)
    e.add_argument("--cap", type=int, required=True, help="hard credit cap for this batch")
    e.add_argument("--out", required=True)
    e.set_defaults(fn=cmd_enrich)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
