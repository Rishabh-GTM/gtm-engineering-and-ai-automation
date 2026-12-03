"""Plan US-wide coverage from public Census files: the top metros in every state.

Inputs (public, downloaded once into ./geo):
  - CBSA delineation file (list1_<year>.xlsx) from census.gov
  - CBSA population estimates (cbsa-est<year>-alldata.csv) from census.gov
Output: geo/metros.json  ->  {state_fips: [{name, cbsa, pop, counties: [5-digit FIPS]}]}

For each state I kept the 3 largest Metropolitan Statistical Areas, preferring
metros whose principal city sits in that state. County FIPS lists then drive the
point-in-polygon geofence in geo.CountyFence, and the same file fed a drill-down
coverage map (US -> state -> county/ZIP) for planning territory by territory.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

STATE_ABBR = {
    "01": "AL", "02": "AK", "04": "AZ", "05": "AR", "06": "CA", "08": "CO", "09": "CT", "10": "DE",
    "11": "DC", "12": "FL", "13": "GA", "15": "HI", "16": "ID", "17": "IL", "18": "IN", "19": "IA",
    "20": "KS", "21": "KY", "22": "LA", "23": "ME", "24": "MD", "25": "MA", "26": "MI", "27": "MN",
    "28": "MS", "29": "MO", "30": "MT", "31": "NE", "32": "NV", "33": "NH", "34": "NJ", "35": "NM",
    "36": "NY", "37": "NC", "38": "ND", "39": "OH", "40": "OK", "41": "OR", "42": "PA", "44": "RI",
    "45": "SC", "46": "SD", "47": "TN", "48": "TX", "49": "UT", "50": "VT", "51": "VA", "53": "WA",
    "54": "WV", "55": "WI", "56": "WY",
}


def plan(delineation_xlsx: Path, population_csv: Path, per_state: int = 3) -> dict:
    df = pd.read_excel(delineation_xlsx, header=2, dtype=str)
    df = df[df["Metropolitan/Micropolitan Statistical Area"] == "Metropolitan Statistical Area"]
    df["fips"] = df["FIPS State Code"].str.zfill(2) + df["FIPS County Code"].str.zfill(3)

    pop = pd.read_csv(population_csv, encoding="latin1", dtype=str)
    pop = pop[pop["LSAD"] == "Metropolitan Statistical Area"]
    pop_col = [c for c in pop.columns if c.startswith("POPESTIMATE")][-1]
    population = dict(zip(pop["CBSA"], pop[pop_col].astype(int)))

    out: dict = {}
    for cbsa, group in df.groupby("CBSA Code"):
        title = group["CBSA Title"].iloc[0]
        for state_fips, sg in group.groupby(group["FIPS State Code"].str.zfill(2)):
            if state_fips not in STATE_ABBR:
                continue
            out.setdefault(state_fips, []).append(
                {"name": title, "cbsa": cbsa, "pop": population.get(cbsa, 0), "counties": sorted(sg["fips"])}
            )
    for state_fips, metros in out.items():
        abbr = STATE_ABBR[state_fips]
        # Principal-state metros first, then by population.
        metros.sort(key=lambda m: (m["name"].split(", ")[-1].split("-")[0] != abbr, -m["pop"]))
        out[state_fips] = metros[:per_state]
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--delineation", type=Path, required=True)
    ap.add_argument("--population", type=Path, required=True)
    ap.add_argument("--per-state", type=int, default=3)
    ap.add_argument("--out", type=Path, default=Path("geo/metros.json"))
    a = ap.parse_args()
    metros = plan(a.delineation, a.population, a.per_state)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(metros, indent=1))
    print(f"{len(metros)} states, {sum(len(v) for v in metros.values())} metros -> {a.out}")


if __name__ == "__main__":
    main()
