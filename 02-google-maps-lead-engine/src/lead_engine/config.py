"""Load the YAML and text configs that drive every run."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import yaml

CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"


def load_yaml(name: str) -> dict:
    with (CONFIG_DIR / name).open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def job_defaults() -> dict:
    return load_yaml("job_defaults.yaml")


def verticals() -> Dict[str, List[str]]:
    return load_yaml("verticals.yaml")


def chain_denylist(path: Path | None = None) -> List[str]:
    path = path or CONFIG_DIR / "chain_denylist.txt"
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip().lower()
        if line and not line.startswith("#"):
            out.append(line)
    return out
