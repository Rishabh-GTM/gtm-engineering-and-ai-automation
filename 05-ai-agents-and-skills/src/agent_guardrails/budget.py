"""Credit ledger with a hard cap per run, persisted so a restart cannot reset the spend."""
from __future__ import annotations

import json
import threading
from pathlib import Path


class CapReached(RuntimeError):
    pass


class CreditLedger:
    def __init__(self, path: Path, run_id: str, cap: int):
        self.path, self.run_id, self.cap = Path(path), run_id, cap
        self._lock = threading.Lock()
        data = json.loads(self.path.read_text()) if self.path.exists() else {}
        self.spent = int(data.get(run_id, {}).get("spent", 0))

    def spend(self, credits: int, what: str) -> int:
        with self._lock:
            if self.spent + credits > self.cap:
                raise CapReached(f"run {self.run_id}: {self.spent}+{credits} would pass cap {self.cap} ({what})")
            self.spent += credits
            data = json.loads(self.path.read_text()) if self.path.exists() else {}
            data[self.run_id] = {"cap": self.cap, "spent": self.spent}
            self.path.write_text(json.dumps(data, indent=1))
            return self.cap - self.spent
