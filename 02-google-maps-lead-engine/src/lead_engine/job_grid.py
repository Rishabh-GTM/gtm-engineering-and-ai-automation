"""Build the (city x vertical) job grid that a batch runs through."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, Iterable, List


@dataclass
class Place:
    city: str
    metro: str
    lat: float
    lon: float
    radius_m: int | None = None


@dataclass
class Job:
    name: str
    city: str
    metro: str
    vertical: str
    lat: float
    lon: float
    keywords: List[str]
    radius_m: int | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def build_grid(prefix: str, places: Iterable[Place], verticals: Dict[str, List[str]]) -> List[Job]:
    """One job per (place, vertical). Job names are stable so a rerun skips finished jobs."""
    jobs = []
    for p in places:
        for vertical, keywords in verticals.items():
            name = f"{prefix}_{p.city.replace(' ', '_')}_{vertical}"
            jobs.append(Job(name, p.city, p.metro, vertical, p.lat, p.lon, list(keywords), p.radius_m))
    return jobs
