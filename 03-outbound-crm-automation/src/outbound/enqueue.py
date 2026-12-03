"""Load an approved list into Instantly (email) and HeyReach (LinkedIn), gate by gate.

  python -m outbound.enqueue --list approved.csv --instantly-campaign <id> \
      --heyreach-campaign <id> --linkedin-account <id> --approved-by <name>

Every lead is checked by compliance.check_email_lead first. Refused leads are
written to a sidecar file with their reasons; nothing refused is ever sent.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import yaml

from .compliance import Lead, Suppression, check_email_lead
from .heyreach import HeyReach
from .instantly import Instantly

CFG = yaml.safe_load((Path(__file__).resolve().parents[2] / "config" / "outbound.yaml").read_text())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", required=True)
    ap.add_argument("--suppression", help="one email per line")
    ap.add_argument("--approved-by", required=True, help="who approved this list")
    ap.add_argument("--instantly-campaign")
    ap.add_argument("--heyreach-campaign", type=int)
    ap.add_argument("--linkedin-account", type=int)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    sup = Suppression(Path(a.suppression).read_text().split() if a.suppression else [])
    ok_email, ok_li, refused = [], [], []
    with open(a.list, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            lead = Lead(email=row.get("email", ""), state=row.get("state", ""), country=row.get("country", "US"),
                        email_status=row.get("email_status", ""), list_approved_by=a.approved_by)
            v = check_email_lead(lead, CFG, sup)
            if v.ok:
                ok_email.append({"email": lead.email, "first_name": row.get("first_name", ""),
                                 "last_name": row.get("last_name", ""), "company_name": row.get("company", "")})
            else:
                refused.append({**row, "refused_because": "; ".join(v.reasons)})
            if row.get("linkedin_url") and not sup.blocks(lead):
                ok_li.append({"linkedin_url": row["linkedin_url"], "first_name": row.get("first_name", ""),
                              "last_name": row.get("last_name", ""), "company_name": row.get("company", ""),
                              "title": row.get("title", "")})
    print(f"email ok: {len(ok_email)}  linkedin ok: {len(ok_li)}  refused: {len(refused)}")
    if refused:
        out = Path(a.list).with_suffix(".refused.csv")
        with out.open("w", newline="", encoding="utf-8") as fo:
            w = csv.DictWriter(fo, fieldnames=list(refused[0].keys()))
            w.writeheader(); w.writerows(refused)
    if a.dry_run:
        return
    if a.instantly_campaign and ok_email:
        Instantly().add_many(a.instantly_campaign, ok_email)
    if a.heyreach_campaign and a.linkedin_account and ok_li:
        print(HeyReach().add_leads(a.heyreach_campaign, a.linkedin_account, ok_li))


if __name__ == "__main__":
    main()
