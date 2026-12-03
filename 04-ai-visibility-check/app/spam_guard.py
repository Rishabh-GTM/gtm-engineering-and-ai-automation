"""Spam and abuse checks for the free AI visibility check form.

The form is public and every submit triggers a sheet row, an email alert and a
paid-per-call model scan, so bots are expensive. Checks run before capture and
before the scan, cheapest first:

  1. honeypot     a hidden field people never see; anything in it is a bot
  2. fill time    a human needs more than a couple of seconds to fill the form
  3. email shape  one @, a dotted domain, no spaces
  4. link stuffing free-text fields with several URLs are spam
  5. rate limits  per client IP and per email, sliding window, in memory

Bots get a generic 400 so they learn nothing. Rate-limited people get a 429
with a plain retry message. In-memory limits are per instance, which is enough
for one container; behind several serverless instances, move the counters to
a shared store (Redis / KV) with the same keys.
"""
from __future__ import annotations

import re
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Deque, Dict, Optional

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
URL = re.compile(r"https?://|www\.", re.I)
MIN_FILL_MS = 2500
FREE_TEXT = ("industry", "competitors", "city", "keyword")


@dataclass
class Verdict:
    ok: bool
    status: int = 200
    reason: str = ""
    message: str = ""


BOT = "Check the form and try again."


class SlidingWindow:
    def __init__(self, limit: int, window_s: int):
        self.limit, self.window = limit, window_s
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, now: Optional[float] = None) -> bool:
        now = time.time() if now is None else now
        with self._lock:
            q = self._hits[key]
            while q and now - q[0] > self.window:
                q.popleft()
            if len(q) >= self.limit:
                return False
            q.append(now)
            return True


class SpamGuard:
    def __init__(self, per_ip: int = 5, per_ip_window_s: int = 600,
                 per_email: int = 3, per_email_window_s: int = 3600):
        self.ip = SlidingWindow(per_ip, per_ip_window_s)
        self.email = SlidingWindow(per_email, per_email_window_s)

    def check(self, data: dict, client_ip: str, now: Optional[float] = None) -> Verdict:
        if (data.get("hp") or "").strip():
            return Verdict(False, 400, "honeypot", BOT)
        elapsed = data.get("elapsed_ms")
        if elapsed is not None and elapsed < MIN_FILL_MS:
            return Verdict(False, 400, "too_fast", BOT)
        email = (data.get("email") or "").strip().lower()
        if not EMAIL.match(email):
            return Verdict(False, 400, "bad_email", "Enter a valid email address.")
        if sum(len(URL.findall(str(data.get(k) or ""))) for k in FREE_TEXT) > 2:
            return Verdict(False, 400, "link_stuffing", BOT)
        if not self.ip.allow(client_ip or "unknown", now):
            return Verdict(False, 429, "ip_rate", "Too many checks from this network. Try again in a few minutes.")
        if not self.email.allow(email, now):
            return Verdict(False, 429, "email_rate", "You've run a few checks already. Try again later.")
        return Verdict(True)


def client_ip(headers, fallback: str = "") -> str:
    """First hop of X-Forwarded-For when behind a proxy or a serverless edge."""
    fwd = headers.get("x-forwarded-for", "") if headers else ""
    return fwd.split(",")[0].strip() or fallback
