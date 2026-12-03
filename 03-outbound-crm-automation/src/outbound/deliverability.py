"""Pre-flight deliverability checks for a sending domain, run before a campaign starts.

When a seed test landed in spam, the fix list came from checks like these:
authentication records present, the link domain matching the sending domain,
and a plain-text signature with no links or images.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

import dns.resolver


@dataclass
class Report:
    domain: str
    passed: List[str] = field(default_factory=list)
    failed: List[str] = field(default_factory=list)


def _txt(name: str) -> List[str]:
    try:
        return [b"".join(r.strings).decode() for r in dns.resolver.resolve(name, "TXT")]
    except Exception:
        return []


def check_domain(domain: str, dkim_selectors: List[str] = ("google", "selector1", "selector2", "default")) -> Report:
    rep = Report(domain)
    spf = [t for t in _txt(domain) if t.lower().startswith("v=spf1")]
    (rep.passed if len(spf) == 1 else rep.failed).append(f"SPF records: {len(spf)} (want exactly 1)")
    dmarc = [t for t in _txt(f"_dmarc.{domain}") if t.lower().startswith("v=dmarc1")]
    (rep.passed if dmarc else rep.failed).append("DMARC present" if dmarc else "DMARC missing")
    dkim = [s for s in dkim_selectors if any("v=dkim1" in t.lower() or "p=" in t for t in _txt(f"{s}._domainkey.{domain}"))]
    (rep.passed if dkim else rep.failed).append(f"DKIM selectors found: {dkim or 'none'}")
    try:
        mx = dns.resolver.resolve(domain, "MX")
        rep.passed.append(f"MX records: {len(mx)}")
    except Exception:
        rep.failed.append("MX missing")
    return rep


def check_signature(signature_html: str) -> List[str]:
    issues = []
    low = signature_html.lower()
    if "<img" in low:
        issues.append("signature has an image")
    if "href=" in low or "http" in low:
        issues.append("signature has a link")
    if "@" in low:
        issues.append("signature repeats an email address")
    return issues
