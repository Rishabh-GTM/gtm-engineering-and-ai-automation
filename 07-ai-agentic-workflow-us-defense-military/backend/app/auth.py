import hmac
from fastapi import Header, HTTPException
from . import config


def _check(given: str | None, expected: str):
    if not given or not hmac.compare_digest(given, expected):
        raise HTTPException(401, "invalid or missing X-API-Key")


def frontend_key(x_api_key: str | None = Header(None), x_user: str | None = Header(None)) -> str:
    """Frontend/operator key. X-User names the human for the audit log (real SSO later)."""
    _check(x_api_key, config.FRONTEND_API_KEY)
    return x_user or "frontend"


def worker_key(x_api_key: str | None = Header(None)) -> str:
    _check(x_api_key, config.WORKER_API_KEY)
    return "worker"
