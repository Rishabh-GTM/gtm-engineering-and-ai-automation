"""Serverless entry point: exposes the FastAPI app so the site can serve POST /api/scan
from the same origin as the free-check page (Vercel Python runtime, ASGI)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from main import app  # noqa: E402,F401
