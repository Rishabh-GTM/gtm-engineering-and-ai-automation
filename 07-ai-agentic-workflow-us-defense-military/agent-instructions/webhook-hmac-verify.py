#!/usr/bin/env python3
"""Verify (or produce) the HMAC-SHA256 signature on a webhook body.

The backend signs its optional "jobs_waiting" wake-up webhook with JOB_WEBHOOK_SECRET:
    X-Client-Signature: hex(hmac_sha256(secret, raw_body))
Receivers must verify against the RAW body bytes (before JSON parsing) with a constant-time compare.

Usage:
    python3 webhook-hmac-verify.py sign   --secret "$JOB_WEBHOOK_SECRET" --body body.json
    python3 webhook-hmac-verify.py verify --secret "$JOB_WEBHOOK_SECRET" --body body.json --signature <hex>
    python3 webhook-hmac-verify.py selftest
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import pathlib
import sys

HEADER = "X-Client-Signature"


def sign(secret: str, body: bytes) -> str:
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def verify(secret: str, body: bytes, signature: str) -> bool:
    if not secret or not signature:
        return False
    sig = signature.split("=", 1)[1] if signature.startswith("sha256=") else signature
    return hmac.compare_digest(sign(secret, body), sig.strip().lower())


def _selftest() -> int:
    body = b'{"event":"jobs_waiting","jobId":17,"type":"prospectus"}'
    secret = "example-secret-not-real"
    s = sign(secret, body)
    assert verify(secret, body, s) and verify(secret, body, "sha256=" + s)
    assert not verify(secret, body + b" ", s) and not verify("other", body, s) and not verify("", body, s)
    print(f"selftest ok  {HEADER}: {s}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["sign", "verify", "selftest"])
    ap.add_argument("--secret")
    ap.add_argument("--body", help="path to the raw body file ('-' for stdin)")
    ap.add_argument("--signature")
    a = ap.parse_args(argv)
    if a.mode == "selftest":
        return _selftest()
    body = sys.stdin.buffer.read() if a.body in (None, "-") else pathlib.Path(a.body).read_bytes()
    if a.mode == "sign":
        print(sign(a.secret or "", body))
        return 0
    ok = verify(a.secret or "", body, a.signature or "")
    print("valid" if ok else "INVALID")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
