"""Geofences. Maps results bleed outside the search circle, so every row is re-checked."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Iterable, Optional, Set, Tuple


class ZipFence:
    """Town mode: allow-listed ZIPs only, with a reject list for look-alike neighbours."""

    def __init__(self, cities: Iterable[dict], reject_zips: Iterable[str]):
        self.zip_to_city: Dict[str, Tuple[str, str, str]] = {}
        for c in cities:
            for z in c["zips"]:
                self.zip_to_city[str(z)] = (c["name"], c.get("state", ""), c.get("county", ""))
        self.reject: Set[str] = {str(z) for z in reject_zips}

    def __call__(self, row: dict) -> bool:
        z = row.get("zip", "")
        if z in self.reject or z not in self.zip_to_city:
            return False
        row["city"], row["state"], row["county"] = self.zip_to_city[z]
        return True


class CountyFence:
    """Metro mode: point-in-polygon on Census county shapes, keep counties inside target metros."""

    def __init__(self, shapefile_path: Path, state_fips: str, county_to_metro: Dict[str, str],
                 state_abbr: str):
        import shapefile  # pyshp
        from shapely.geometry import Point, shape
        from shapely.strtree import STRtree

        self._Point = Point
        self.geoms, self.info = [], []
        for sr in shapefile.Reader(str(shapefile_path)).iterShapeRecords():
            rec = sr.record.as_dict()
            if rec["STATEFP"] != state_fips:
                continue
            self.geoms.append(shape(sr.shape.__geo_interface__))
            self.info.append((rec["STATEFP"] + rec["COUNTYFP"], rec["NAME"]))
        self.tree = STRtree(self.geoms)
        self.county_to_metro = county_to_metro
        self.state_abbr = state_abbr

    def county_of(self, lat: str, lon: str) -> Optional[Tuple[str, str]]:
        try:
            p = self._Point(float(lon), float(lat))
        except (TypeError, ValueError):
            return None
        for i in self.tree.query(p):
            if self.geoms[i].contains(p):
                return self.info[i]
        return None

    def __call__(self, row: dict) -> bool:
        hit = self.county_of(row.get("latitude"), row.get("longitude"))
        if not hit or hit[0] not in self.county_to_metro:
            return False
        st = (row.get("state") or "").strip()
        if len(st) == 2 and st.upper() != self.state_abbr:
            return False
        row["state"], row["county"] = self.state_abbr, hit[1]
        row["notes"] = (row.get("notes") + ";" if row.get("notes") else "") + "metro=" + self.county_to_metro[hit[0]]
        return True


def county_to_metro_from_file(metros_file: Path, state_fips: str) -> Dict[str, str]:
    metros = json.loads(metros_file.read_text())
    return {fips: m["name"] for m in metros.get(state_fips, []) for fips in m["counties"]}
