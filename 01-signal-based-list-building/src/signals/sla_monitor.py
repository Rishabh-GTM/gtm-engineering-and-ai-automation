"""Speed-to-lead monitor. Run every few minutes (cron, n8n schedule or a Zapier schedule).

Any routed account with no first touch by its due time is a breach. Breaches are
posted to an alert webhook (Slack, Teams or an n8n flow) so a lead can reassign.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone

import httpx

from .store import Store


def check(store: Store, alert_url: str | None = None) -> list:
    now = datetime.now(timezone.utc)
    breaches = store.breaches(now)
    url = alert_url or os.getenv("SLA_ALERT_WEBHOOK_URL")
    for domain, owner, due, tier in breaches:
        late = int((now - datetime.fromisoformat(due)).total_seconds() // 60)
        msg = f"SLA breach: tier {tier} account {domain}, owner {owner}, {late} min past due"
        if url:
            httpx.post(url, json={"text": msg}, timeout=15)
        else:
            print(msg)
    return breaches


if __name__ == "__main__":
    check(Store(os.getenv("SIGNAL_DB", "signals.db")))
