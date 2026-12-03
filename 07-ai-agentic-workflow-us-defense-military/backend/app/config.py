"""Settings, read from environment variables (see .env.example)."""
import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://gatea:gatea@localhost:5432/gatea")
FRONTEND_API_KEY = os.getenv("FRONTEND_API_KEY", "dev-frontend-key")
WORKER_API_KEY = os.getenv("WORKER_API_KEY", "dev-worker-key")
STORAGE_DIR = os.getenv("STORAGE_DIR", os.path.join(os.path.dirname(__file__), "..", "storage"))
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "http://localhost:8000")
DEFAULT_LEASE_SECONDS = int(os.getenv("DEFAULT_LEASE_SECONDS", "600"))
MAX_ATTEMPTS = int(os.getenv("MAX_ATTEMPTS", "3"))
# Optional: URL that gets a small "jobs waiting" POST when a job is queued (AI agent wake-up nudge).
JOB_WEBHOOK_URL = os.getenv("JOB_WEBHOOK_URL", "")
JOB_WEBHOOK_SECRET = os.getenv("JOB_WEBHOOK_SECRET", "")
