"""Provider interface and a hard credit budget shared by every provider in the waterfall."""
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Optional, Protocol


@dataclass
class Person:
    first_name: str = ""
    last_name: str = ""
    title: str = ""
    company: str = ""
    domain: str = ""
    linkedin_url: str = ""


@dataclass
class Match:
    email: str = ""
    email_status: str = ""          # valid | unknown | invalid | ""
    linkedin_url: str = ""
    title: str = ""
    source: str = ""
    raw: dict = field(default_factory=dict)

    @property
    def verified(self) -> bool:
        return bool(self.email) and self.email_status == "valid"


class BudgetExceeded(RuntimeError):
    pass


class CreditBudget:
    """No run may spend past its cap. The cap is set per batch and approved before the run."""

    def __init__(self, cap: int):
        self.cap, self.spent = cap, 0
        self._lock = threading.Lock()

    def spend(self, credits: int = 1) -> None:
        with self._lock:
            if self.spent + credits > self.cap:
                raise BudgetExceeded(f"credit cap {self.cap} reached")
            self.spent += credits

    @property
    def left(self) -> int:
        return self.cap - self.spent


class Provider(Protocol):
    name: str
    cost_per_lookup: int

    def find(self, person: Person) -> Optional[Match]:
        ...
