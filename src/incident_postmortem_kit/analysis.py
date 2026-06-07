from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Sequence

from .models import ActionItem, CheckIssue, Incident, TimelineEvent


def minutes_between(start: datetime, end: datetime) -> int:
    return max(0, round((end - start).total_seconds() / 60))


def metrics(incident: Incident) -> dict[str, int]:
    return {
        "impact_minutes": minutes_between(incident.started_at, incident.resolved_at),
        "mtta_minutes": minutes_between(incident.detected_at, incident.acknowledged_at),
        "mitigation_minutes": minutes_between(incident.detected_at, incident.mitigated_at),
        "mttr_minutes": minutes_between(incident.detected_at, incident.resolved_at),
    }


def validate_timeline(events: Sequence[TimelineEvent], max_gap_minutes: int = 60) -> list[CheckIssue]:
    issues: list[CheckIssue] = []
    for previous, current in zip(events, events[1:]):
        if current.timestamp < previous.timestamp:
            issues.append(CheckIssue("timeline_out_of_order", "error", f"{current.event} occurs before {previous.event}"))
        gap = minutes_between(previous.timestamp, current.timestamp)
        if gap > max_gap_minutes:
            issues.append(CheckIssue("timeline_gap", "warn", f"{gap} minute gap between {previous.event} and {current.event}"))
    return issues


def validate_incident(incident: Incident) -> list[CheckIssue]:
    issues: list[CheckIssue] = []
    ordered = [
        ("started_at", incident.started_at),
        ("detected_at", incident.detected_at),
        ("acknowledged_at", incident.acknowledged_at),
        ("mitigated_at", incident.mitigated_at),
        ("resolved_at", incident.resolved_at),
    ]
    for (left_name, left), (right_name, right) in zip(ordered, ordered[1:]):
        if right < left:
            issues.append(CheckIssue("incident_time_order", "error", f"{right_name} is before {left_name}"))
    if not incident.root_cause:
        issues.append(CheckIssue("missing_root_cause", "warn", "Root cause is empty."))
    if not incident.customer_impact:
        issues.append(CheckIssue("missing_customer_impact", "warn", "Customer impact is empty."))
    return issues


def validate_actions(actions: Sequence[ActionItem], today: datetime | None = None) -> list[CheckIssue]:
    now = today or datetime.now(timezone.utc)
    issues: list[CheckIssue] = []
    seen: set[str] = set()
    for action in actions:
        if action.action_id in seen:
            issues.append(CheckIssue("duplicate_action_id", "error", f"Duplicate action id {action.action_id}."))
        seen.add(action.action_id)
        if not action.owner:
            issues.append(CheckIssue("missing_action_owner", "error", f"{action.action_id} has no owner."))
        if action.status not in {"open", "in_progress", "done", "cancelled"}:
            issues.append(CheckIssue("bad_action_status", "error", f"{action.action_id} has unsupported status {action.status}."))
        if action.status not in {"done", "cancelled"} and action.due_date < now:
            issues.append(CheckIssue("overdue_action", "error", f"{action.action_id} is overdue."))
    return issues


def build_postmortem(incident: Incident, events: Sequence[TimelineEvent], actions: Sequence[ActionItem], today: datetime | None = None) -> dict[str, object]:
    ordered_events = sorted(events, key=lambda item: item.timestamp)
    checks = validate_incident(incident) + validate_timeline(events) + validate_actions(actions, today)
    return {
        "incident": {
            "incident_id": incident.incident_id,
            "title": incident.title,
            "service": incident.service,
            "severity": incident.severity,
            "summary": incident.summary,
            "customer_impact": incident.customer_impact,
            "root_cause": incident.root_cause,
            "risk_tags": list(incident.risk_tags),
        },
        "metrics": metrics(incident),
        "timeline": [
            {
                "timestamp": event.timestamp.isoformat().replace("+00:00", "Z"),
                "event": event.event,
                "actor": event.actor,
                "type": event.type,
            }
            for event in ordered_events
        ],
        "actions": [
            {
                "action_id": action.action_id,
                "description": action.description,
                "owner": action.owner,
                "due_date": action.due_date.date().isoformat(),
                "status": action.status,
                "risk": action.risk,
            }
            for action in actions
        ],
        "checks": [issue.__dict__ for issue in checks],
        "ok": not any(issue.severity == "error" for issue in checks),
    }


def default_today() -> datetime:
    return datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
