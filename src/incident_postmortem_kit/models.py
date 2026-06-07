from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Incident:
    incident_id: str
    title: str
    service: str
    severity: str
    detected_at: datetime
    acknowledged_at: datetime
    mitigated_at: datetime
    resolved_at: datetime
    started_at: datetime
    summary: str = ""
    customer_impact: str = ""
    root_cause: str = ""
    risk_tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class TimelineEvent:
    timestamp: datetime
    event: str
    actor: str = ""
    type: str = ""
    source: str = ""
    line: int = 0


@dataclass(frozen=True)
class ActionItem:
    action_id: str
    description: str
    owner: str
    due_date: datetime
    status: str = "open"
    risk: str = "medium"
    source: str = ""
    line: int = 0


@dataclass(frozen=True)
class CheckIssue:
    code: str
    severity: str
    message: str
