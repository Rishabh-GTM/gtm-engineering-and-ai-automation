#!/usr/bin/env python3
"""Validate the published EXAMPLE JSONs against the contracts. Zero dependencies (stdlib only).

    python3 contracts/validate.py

Checks:
  1. opportunity_draft.EXAMPLE.json      -> opportunity-draft.schema.json      (must PASS, 25 fields)
  2. digital_prospectus.EXAMPLE.json     -> digital-prospectus.schema.json     (must PASS, 23 keys, 6 signals, 10 questions)
  3. prospectus_invalid.EXAMPLE.json     -> digital-prospectus.schema.json     (must FAIL -> the backend answers HTTP 422)
  4. webhook_*.EXAMPLE.json              -> webhook-payload.schema.json        (must PASS)
Business rules that JSON Schema cannot express (opening phrase vs. 75% coverage, one + and one - signal per
source, questions mirrored into digitalProspect) are checked here and in backend/app/schemas.py.
If the `jsonschema` package is installed, every schema result is cross-checked with it as well.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent
EX = ROOT.parent / "backend" / "examples" / "REQ-US-DEF-2026-EXAMPLE"
TYPES = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float), "boolean": bool,
         "null": type(None)}


def _is(value, t: str) -> bool:
    if t in ("integer", "number") and isinstance(value, bool):
        return False
    return isinstance(value, TYPES[t])


def check(value, schema: dict, path: str = "$") -> list[str]:
    """Small JSON Schema subset validator (the keywords used in contracts/*.schema.json)."""
    errs: list[str] = []
    if "oneOf" in schema:
        ok = [s for s in schema["oneOf"] if not check(value, s, path)]
        return [] if len(ok) == 1 else [f"{path}: matches {len(ok)} of oneOf (need exactly 1)"]
    t = schema.get("type")
    if t and not any(_is(value, x) for x in ([t] if isinstance(t, str) else t)):
        return [f"{path}: expected {t}, got {type(value).__name__}"]
    if "const" in schema and value != schema["const"]:
        errs.append(f"{path}: must equal {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        errs.append(f"{path}: {value!r} not in {schema['enum']}")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            errs.append(f"{path}: shorter than {schema['minLength']}")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errs.append(f"{path}: {len(value)} chars > maxLength {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errs.append(f"{path}: does not match {schema['pattern']}")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errs.append(f"{path}: < minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errs.append(f"{path}: > maximum {schema['maximum']}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errs.append(f"{path}: {len(value)} items < minItems {schema['minItems']}")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errs.append(f"{path}: {len(value)} items > maxItems {schema['maxItems']}")
        if "items" in schema:
            for i, item in enumerate(value):
                errs += check(item, schema["items"], f"{path}[{i}]")
    if isinstance(value, dict):
        for k in schema.get("required", []):
            if k not in value:
                errs.append(f"{path}: missing required key {k!r}")
        props = schema.get("properties", {})
        for k, v in value.items():
            if k in props:
                errs += check(v, props[k], f"{path}.{k}")
            elif schema.get("additionalProperties") is False:
                errs.append(f"{path}: unexpected key {k!r}")
            elif isinstance(schema.get("additionalProperties"), dict):
                errs += check(v, schema["additionalProperties"], f"{path}.{k}")
    return errs


def prospectus_rules(p: dict) -> list[str]:
    errs = []
    cov = (p.get("metricsUsed") or {}).get("evidenceCoveragePercentage", p.get("evidenceCoveragePercentage"))
    if isinstance(cov, (int, float)):
        want = "Proceed to Gate A." if cov > 75 else "More research is needed before Gate A."
        if not str(p.get("recommendedAction", "")).startswith(want):
            errs.append(f'rule: recommendedAction must start with "{want}" at {cov}% coverage')
    pairs = sorted((s.get("source"), s.get("direction")) for s in p.get("signals", []) if isinstance(s, dict))
    need = sorted((src, d) for src in ("Sourceability", "Supplier / quote / PO", "Evidence") for d in "+-")
    if pairs != need:
        errs.append("rule: signals must be exactly one + and one - for each source")
    if (p.get("digitalProspect") or {}).get("humanReviewQuestions") != p.get("humanReviewQuestions"):
        errs.append("rule: digitalProspect.humanReviewQuestions must mirror humanReviewQuestions")
    return errs


def cross_check(doc, schema) -> bool | None:
    try:
        import jsonschema
    except ImportError:
        return None
    return jsonschema.Draft202012Validator(schema).is_valid(doc)


def main() -> int:
    def load(p):
        return json.loads(p.read_text())

    s_draft, s_pros, s_hook = (load(ROOT / n) for n in
                               ("opportunity-draft.schema.json", "digital-prospectus.schema.json", "webhook-payload.schema.json"))
    cases = [("opportunity_draft.EXAMPLE.json", s_draft, True, None),
             ("digital_prospectus.EXAMPLE.json", s_pros, True, prospectus_rules),
             ("prospectus_invalid.EXAMPLE.json", s_pros, False, prospectus_rules),
             ("webhook_prospectus_request.EXAMPLE.json", s_hook, True, None),
             ("webhook_jobs_waiting.EXAMPLE.json", s_hook, True, None)]
    failed = 0
    for name, schema, expect_valid, rules in cases:
        doc = load(EX / name)
        errs = check(doc, schema) + (rules(doc) if rules else [])
        ok = (not errs) == expect_valid
        js = cross_check(doc, schema)
        if js is not None and rules is None and js != expect_valid:
            ok = False
            errs.append(f"jsonschema cross-check disagrees (valid={js})")
        failed += not ok
        verdict = "valid" if not errs else f"invalid ({len(errs)} errors)"
        print(f"[{'PASS' if ok else 'FAIL'}] {name:42} {verdict:22} expected {'valid' if expect_valid else 'invalid'}"
              + (" | jsonschema: " + ("valid" if js else "invalid") if js is not None else ""))
        for e in errs[:6] if not expect_valid or not ok else []:
            print(f"         - {e}")
    d = load(EX / "opportunity_draft.EXAMPLE.json")
    p = load(EX / "digital_prospectus.EXAMPLE.json")
    facts = [("draft has exactly 25 fixed fields", len(s_draft["required"]) - 1 == 25 and all(k in d for k in s_draft["required"])),
             ("prospectus has exactly 23 top-level keys", len(p) == 23 == len(s_pros["required"])),
             ("6 signals / 10 review questions", len(p["signals"]) == 6 and len(p["humanReviewQuestions"]) == 10)]
    for label, ok in facts:
        failed += not ok
        print(f"[{'PASS' if ok else 'FAIL'}] {label}")
    print(f"\n{'ALL CONTRACT CHECKS PASSED' if not failed else f'{failed} CHECK(S) FAILED'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
