"""Tiny migration runner: applies migrations/NNN_*.sql in order, once each."""
import pathlib
from sqlalchemy import text, create_engine
from . import config

MIG_DIR = pathlib.Path(__file__).resolve().parent.parent / "migrations"


def migrate(url: str | None = None) -> list[str]:
    eng = create_engine(url or config.DATABASE_URL)
    applied = []
    with eng.begin() as c:
        c.execute(text("CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY, applied_at TIMESTAMPTZ DEFAULT now())"))
        done = {r[0] for r in c.execute(text("SELECT name FROM schema_migrations"))}
        for f in sorted(MIG_DIR.glob("*.sql")):
            if f.name in done:
                continue
            c.exec_driver_sql(f.read_text())
            c.execute(text("INSERT INTO schema_migrations(name) VALUES (:n)"), {"n": f.name})
            applied.append(f.name)
    eng.dispose()
    return applied


if __name__ == "__main__":
    print("applied:", migrate() or "nothing new")
