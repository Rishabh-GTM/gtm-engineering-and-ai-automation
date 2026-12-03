"""Approval gate: external actions need an explicit, typed yes from the owner in the owning channel.

A relayed approval ("they said yes in the other chat") does not count, and an
approval covers one named action, not a category.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Dict, Optional

EXTERNAL_ACTIONS = {
    "send_email", "send_sms", "send_linkedin", "publish_post", "load_list_to_campaign",
    "crm_bulk_write", "purchase", "submit_form", "merge_pr", "delete_external",
}
YES = re.compile(r"^\s*(yes|approved?|go ahead|ship it|post now|send it)\b", re.I)


class ApprovalRequired(PermissionError):
    pass


@dataclass
class Approval:
    action_id: str
    approver: str
    channel: str
    text: str
    at: float = field(default_factory=time.time)


class ApprovalGate:
    def __init__(self, owner: str, owning_channel: str, ttl_seconds: int = 24 * 3600):
        self.owner, self.channel, self.ttl = owner, owning_channel, ttl_seconds
        self._approvals: Dict[str, Approval] = {}

    def record(self, action_id: str, approver: str, channel: str, text: str) -> bool:
        """Store an approval only if it is the owner, in the owning channel, and an explicit yes."""
        if approver != self.owner or channel != self.channel or not YES.search(text or ""):
            return False
        self._approvals[action_id] = Approval(action_id, approver, channel, text)
        return True

    def require(self, action: str, action_id: str) -> Optional[Approval]:
        if action not in EXTERNAL_ACTIONS:
            return None   # internal work (drafts, files, analysis) needs no approval
        a = self._approvals.get(action_id)
        if not a or time.time() - a.at > self.ttl:
            raise ApprovalRequired(f"{action} '{action_id}' needs an explicit yes from {self.owner} in {self.channel}")
        del self._approvals[action_id]   # one approval, one action
        return a
