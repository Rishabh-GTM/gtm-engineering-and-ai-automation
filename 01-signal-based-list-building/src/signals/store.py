"""SQLite store: idempotent signal log, account cache and the SLA clock."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from .models import Account, Assignment, Signal

SCHEMA = """
CREATE TABLE IF NOT EXISTS signals (
  dedupe_key TEXT PRIMARY KEY, type TEXT, domain TEXT, source TEXT,
  occurred_at TEXT, detail TEXT, contact_email TEXT);
CREATE INDEX IF NOT EXISTS signals_domain ON signals(domain);
CREATE TABLE IF NOT EXISTS accounts (domain TEXT PRIMARY KEY, data TEXT);
CREATE TABLE IF NOT EXISTS sla (
  domain TEXT, owner_id TEXT, due_at TEXT, created_at TEXT, touched_at TEXT, tier TEXT,
  PRIMARY KEY (domain, created_at));
"""


class Store:
    def __init__(self, path: str | Path = "signals.db"):
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.executescript(SCHEMA)

    def add_signal(self, s: Signal) -> bool:
        """False if this exact signal was already seen (webhook retries are common)."""
        cur = self.db.execute(
            "INSERT OR IGNORE INTO signals VALUES (?,?,?,?,?,?,?)",
            (s.dedupe_key, s.type, s.domain, s.source, s.occurred_at.isoformat(),
             json.dumps(s.detail), s.contact_email))
        self.db.commit()
        return cur.rowcount == 1

    def signals_for(self, domain: str) -> List[Signal]:
        rows = self.db.execute(
            "SELECT type, domain, source, occurred_at, detail, contact_email, dedupe_key FROM signals WHERE domain=?",
            (domain,)).fetchall()
        return [Signal(t, d, src, datetime.fromisoformat(o), json.loads(det), em, key)
                for t, d, src, o, det, em, key in rows]

    def get_account(self, domain: str) -> Optional[Account]:
        row = self.db.execute("SELECT data FROM accounts WHERE domain=?", (domain,)).fetchone()
        return Account(**json.loads(row[0])) if row else None

    def put_account(self, acc: Account) -> None:
        self.db.execute("INSERT OR REPLACE INTO accounts VALUES (?,?)", (acc.domain, json.dumps(acc.__dict__)))
        self.db.commit()

    def open_sla(self, domain: str, a: Assignment, tier: str, now: datetime) -> None:
        self.db.execute("INSERT INTO sla VALUES (?,?,?,?,?,?)",
                        (domain, a.owner_id, a.due_at.isoformat(), now.isoformat(), None, tier))
        self.db.commit()

    def mark_touched(self, domain: str, when: datetime) -> None:
        self.db.execute("UPDATE sla SET touched_at=? WHERE domain=? AND touched_at IS NULL",
                        (when.isoformat(), domain))
        self.db.commit()

    def breaches(self, now: datetime) -> List[tuple]:
        return self.db.execute(
            "SELECT domain, owner_id, due_at, tier FROM sla WHERE touched_at IS NULL AND due_at < ?",
            (now.isoformat(),)).fetchall()
