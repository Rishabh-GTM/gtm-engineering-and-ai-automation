"""Provider adapters for the contact waterfall. Keys come from the environment only."""
from __future__ import annotations

import os
import time
from typing import Optional

import httpx

from .base import Match, Person

TIMEOUT = httpx.Timeout(30.0)


class Apollo:
    """People Match: name + company domain -> person, title and email."""
    name, cost_per_lookup = "apollo", 1
    URL = "https://api.apollo.io/api/v1/people/match"

    def __init__(self, api_key: Optional[str] = None):
        self.key = api_key or os.environ["APOLLO_API_KEY"]

    def find(self, p: Person) -> Optional[Match]:
        r = httpx.post(self.URL, headers={"X-Api-Key": self.key, "Content-Type": "application/json"},
                       json={"first_name": p.first_name, "last_name": p.last_name,
                             "domain": p.domain, "organization_name": p.company,
                             "linkedin_url": p.linkedin_url or None}, timeout=TIMEOUT)
        if r.status_code != 200:
            return None
        person = (r.json() or {}).get("person") or {}
        if not person:
            return None
        status = "valid" if person.get("email_status") == "verified" else ("unknown" if person.get("email") else "")
        return Match(email=person.get("email") or "", email_status=status,
                     linkedin_url=person.get("linkedin_url") or "", title=person.get("title") or "",
                     source=self.name, raw={"id": person.get("id")})


class Amplemarket:
    """Single person find by name + company domain (or LinkedIn URL)."""
    name, cost_per_lookup = "amplemarket", 1
    URL = "https://api.amplemarket.com/people/find"

    def __init__(self, api_key: Optional[str] = None):
        self.key = api_key or os.environ["AMPLEMARKET_API_KEY"]

    def find(self, p: Person) -> Optional[Match]:
        params = {"reveal_email": "true"}
        if p.linkedin_url:
            params["linkedin_url"] = p.linkedin_url
        else:
            params.update(name=f"{p.first_name} {p.last_name}".strip(), company_domain=p.domain)
            if p.title:
                params["title"] = p.title
        r = httpx.get(self.URL, params=params, headers={"Authorization": f"Bearer {self.key}"}, timeout=TIMEOUT)
        if r.status_code != 200:
            return None
        d = r.json() or {}
        email = d.get("email") or ""
        return Match(email=email, email_status="unknown" if email else "",
                     linkedin_url=d.get("linkedin_url") or "", title=d.get("title") or "",
                     source=self.name) if (email or d.get("linkedin_url")) else None


class Prospeo:
    """Enrich Person, verified emails only, so a credit is spent only on a usable result."""
    name, cost_per_lookup = "prospeo", 1
    URL = "https://api.prospeo.io/enrich-person"

    def __init__(self, api_key: Optional[str] = None):
        self.key = api_key or os.environ["PROSPEO_API_KEY"]

    def find(self, p: Person) -> Optional[Match]:
        data = {"linkedin_url": p.linkedin_url} if p.linkedin_url else {
            "first_name": p.first_name, "last_name": p.last_name,
            "company_website": p.domain, "company_name": p.company}
        r = httpx.post(self.URL, headers={"X-KEY": self.key, "Content-Type": "application/json"},
                       json={"only_verified_email": True, "data": data}, timeout=TIMEOUT)
        if r.status_code != 200:
            return None
        body = r.json() or {}
        if body.get("error"):
            return None
        person = body.get("person") or {}
        email = (person.get("email") or {}).get("email") if isinstance(person.get("email"), dict) else person.get("email")
        return Match(email=email or "", email_status="valid" if email else "",
                     linkedin_url=person.get("linkedin_url") or "", title=person.get("current_job_title") or "",
                     source=self.name) if email else None


class Snov:
    """Email finder (name + domain) and email verifier. Both are async: start a task, poll the result."""
    name, cost_per_lookup = "snov", 1
    BASE = "https://api.snov.io"

    def __init__(self, client_id: Optional[str] = None, client_secret: Optional[str] = None):
        self.client_id = client_id or os.environ["SNOV_CLIENT_ID"]
        self.client_secret = client_secret or os.environ["SNOV_CLIENT_SECRET"]
        self._token, self._exp = "", 0.0

    def _auth(self) -> dict:
        if time.time() > self._exp - 60:
            r = httpx.post(f"{self.BASE}/v1/oauth/access_token", data={
                "grant_type": "client_credentials", "client_id": self.client_id,
                "client_secret": self.client_secret}, timeout=TIMEOUT)
            r.raise_for_status()
            d = r.json()
            self._token, self._exp = d["access_token"], time.time() + int(d.get("expires_in", 3600))
        return {"Authorization": f"Bearer {self._token}"}

    def _poll(self, path: str, task_hash: str, tries: int = 10) -> dict:
        for _ in range(tries):
            r = httpx.get(f"{self.BASE}{path}", params={"task_hash": task_hash}, headers=self._auth(), timeout=TIMEOUT)
            d = r.json() if r.status_code == 200 else {}
            if d.get("status") == "completed":
                return d
            if d.get("status") == "not_enough_credits":
                raise RuntimeError("Snov.io: not enough credits")
            time.sleep(3)
        return {}

    def find(self, p: Person) -> Optional[Match]:
        if not (p.first_name and p.domain):
            return None
        r = httpx.post(f"{self.BASE}/v2/emails-by-domain-by-name/start", headers=self._auth(),
                       json={"rows": [{"first_name": p.first_name, "last_name": p.last_name, "domain": p.domain}]},
                       timeout=TIMEOUT)
        if r.status_code != 200:
            return None
        task = (r.json().get("data") or {}).get("task_hash")
        res = self._poll("/v2/emails-by-domain-by-name/result", task) if task else {}
        for row in res.get("data") or []:
            for hit in row.get("result") or []:
                if hit.get("email"):
                    return Match(email=hit["email"], email_status=hit.get("smtp_status", ""), source=self.name)
        return None

    def verify(self, email: str) -> str:
        r = httpx.post(f"{self.BASE}/v2/email-verification/start", headers=self._auth(),
                       data={"emails[]": [email]}, timeout=TIMEOUT)
        if r.status_code != 200:
            return ""
        task = (r.json().get("data") or {}).get("task_hash")
        res = self._poll("/v2/email-verification/result", task) if task else {}
        for row in res.get("data") or []:
            status = (row.get("result") or {}).get("smtp_status") if isinstance(row.get("result"), dict) else row.get("smtp_status")
            if status:
                return status
        return ""
