import os
os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://gatea:gatea@localhost:5432/gatea_test")
os.environ["JOB_WEBHOOK_URL"] = ""
os.environ.setdefault("MOCK_MCP_BUILD_SECONDS", "0.2")
import tempfile
os.environ["STORAGE_DIR"] = tempfile.mkdtemp()
import pytest
from sqlalchemy import create_engine
from fastapi.testclient import TestClient

FE = {"X-API-Key": "dev-frontend-key", "X-User": "reviewer@example.com"}
WK = {"X-API-Key": "dev-worker-key"}


def _db_available() -> bool:
    try:
        eng = create_engine(os.environ["DATABASE_URL"])
        with eng.connect():
            pass
        eng.dispose()
        return True
    except Exception:
        return False


DB_OK = _db_available()


@pytest.fixture
def fresh_db():
    """Postgres-backed tests. Skipped (or failed with REQUIRE_DB=1, as in CI) when Postgres is not reachable."""
    if not DB_OK:
        if os.getenv("REQUIRE_DB") == "1":
            pytest.fail("Postgres not reachable at DATABASE_URL")
        pytest.skip("Postgres not reachable at DATABASE_URL (run `make db` or `docker compose up postgres`)")
    eng = create_engine(os.environ["DATABASE_URL"])
    with eng.begin() as c:
        c.exec_driver_sql("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    eng.dispose()
    from app.migrate import migrate
    migrate(os.environ["DATABASE_URL"])
    yield


@pytest.fixture
def client(fresh_db):
    from app.main import app
    return TestClient(app)
