"""Thin client for the gosom google-maps-scraper REST API (/api/v1/jobs)."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Optional, Tuple


@dataclass
class GosomClient:
    base_url: str = "http://127.0.0.1:8080"
    timeout: int = 60

    def _call(self, method: str, path: str, body: Optional[dict] = None,
              timeout: Optional[int] = None) -> Tuple[int, Any]:
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(
            self.base_url + path, data=data, method=method,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout) as resp:
                raw = resp.read()
                return resp.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode(errors="replace")
        except Exception as exc:  # network down, container stopped
            return 0, str(exc)

    def alive(self) -> bool:
        code, _ = self._call("GET", "/api/v1/jobs")
        return code == 200

    def submit(self, name: str, keywords: list, lat: float, lon: float, settings: dict) -> str:
        body = {
            "name": name,
            "keywords": keywords,
            "lang": settings.get("lang", "en"),
            "zoom": settings.get("zoom", 14),
            "lat": str(lat),
            "lon": str(lon),
            "fast_mode": settings.get("fast_mode", False),
            "radius": settings.get("radius_m", 15000),
            "depth": settings.get("depth", 10),
            "email": settings.get("email", True),
            "max_time": settings.get("max_time_s", 600),
            "proxies": settings.get("proxies", []),
        }
        code, resp = self._call("POST", "/api/v1/jobs", body)
        if code != 201 or not isinstance(resp, dict):
            raise RuntimeError(f"submit failed ({code}): {str(resp)[:300]}")
        return resp["id"]

    def status(self, job_id: str) -> Optional[str]:
        code, resp = self._call("GET", f"/api/v1/jobs/{job_id}")
        if code != 200 or not isinstance(resp, dict):
            return None
        return resp.get("Status") or resp.get("status")

    def download(self, job_id: str) -> bytes:
        req = urllib.request.Request(self.base_url + f"/api/v1/jobs/{job_id}/download")
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.read()
