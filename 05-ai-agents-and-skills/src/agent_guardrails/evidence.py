"""Evidence checks for agent output: blank beats invented.

check_numbers_grounded   every number in a report must appear in the source facts
validate_research_json   Claygent-style research answers must be JSON with fixed keys
                         and an evidence URL, or the literal 'unknown'
"""
from __future__ import annotations

import json
import re
from typing import Iterable, List, Sequence, Tuple

NUM = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?%?")


def _norm(n: str) -> str:
    return n.replace(",", "").rstrip("%")


def check_numbers_grounded(report: str, sources: Iterable[str],
                           allow: Sequence[str] = ()) -> List[str]:
    """Return the numbers in `report` that no source contains. Empty list = grounded."""
    known = {_norm(n) for s in sources for n in NUM.findall(s)} | {_norm(a) for a in allow}
    return sorted({n for n in NUM.findall(report) if _norm(n) not in known})


def validate_research_json(answer: str, required_keys: Sequence[str]) -> Tuple[bool, str]:
    text = (answer or "").strip()
    if text.lower() == "unknown":
        return True, "unknown"
    try:
        data = json.loads(text)
    except ValueError:
        return False, "not JSON"
    missing = [k for k in required_keys if k not in data]
    if missing:
        return False, f"missing keys: {missing}"
    url = str(data.get("evidence_url", ""))
    if not url.startswith(("http://", "https://")):
        return False, "no evidence_url"
    return True, "ok"
