from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping

from .models import ActionItem, Incident, TimelineEvent


class InputError(ValueError):
    """Raised when incident input files are invalid."""


def parse_datetime(value: object) -> datetime:
    text = str(value or "").strip()
    if not text:
        raise InputError("timestamp is required")
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError as exc:
        raise InputError(f"invalid timestamp: {value}") from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def parse_date(value: object) -> datetime:
    text = str(value or "").strip()
    if not text:
        raise InputError("due_date is required")
    if len(text) == 10:
        return parse_datetime(text + "T00:00:00Z")
    return parse_datetime(text)


def load_incident(path_text: str) -> Incident:
    path = Path(path_text)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path}: invalid JSON: {exc.msg}") from exc
    except OSError as exc:
        raise InputError(f"{path}: cannot read file: {exc}") from exc
    if not isinstance(data, Mapping):
        raise InputError("incident must be a JSON object")
    required = ["incident_id", "title", "service", "severity", "detected_at", "acknowledged_at", "mitigated_at", "resolved_at", "started_at"]
    missing = [field for field in required if not str(data.get(field, "")).strip()]
    if missing:
        raise InputError(f"incident missing required fields: {', '.join(missing)}")
    tags = data.get("risk_tags", [])
    if isinstance(tags, str):
        tags = [item.strip() for item in tags.split(",") if item.strip()]
    if not isinstance(tags, list):
        raise InputError("risk_tags must be an array or comma-separated string")
    return Incident(
        incident_id=str(data["incident_id"]).strip(),
        title=str(data["title"]).strip(),
        service=str(data["service"]).strip(),
        severity=str(data["severity"]).strip(),
        started_at=parse_datetime(data["started_at"]),
        detected_at=parse_datetime(data["detected_at"]),
        acknowledged_at=parse_datetime(data["acknowledged_at"]),
        mitigated_at=parse_datetime(data["mitigated_at"]),
        resolved_at=parse_datetime(data["resolved_at"]),
        summary=str(data.get("summary", "")).strip(),
        customer_impact=str(data.get("customer_impact", "")).strip(),
        root_cause=str(data.get("root_cause", "")).strip(),
        risk_tags=tuple(str(item).strip() for item in tags if str(item).strip()),
    )


def load_timeline(path_text: str) -> list[TimelineEvent]:
    path = Path(path_text)
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            events = []
            for line, row in enumerate(reader, start=2):
                if not row.get("timestamp") or not row.get("event"):
                    raise InputError(f"{path}:{line}: timestamp and event are required")
                events.append(TimelineEvent(parse_datetime(row["timestamp"]), row["event"].strip(), row.get("actor", "").strip(), row.get("type", "").strip(), str(path), line))
    except OSError as exc:
        raise InputError(f"{path}: cannot read file: {exc}") from exc
    if not events:
        raise InputError("timeline contains no events")
    return events


def load_actions(path_text: str) -> list[ActionItem]:
    path = Path(path_text)
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            actions = []
            for line, row in enumerate(reader, start=2):
                action_id = (row.get("action_id") or row.get("id") or "").strip()
                description = (row.get("description") or "").strip()
                if not action_id or not description:
                    raise InputError(f"{path}:{line}: action_id and description are required")
                actions.append(ActionItem(action_id, description, (row.get("owner") or "").strip(), parse_date(row.get("due_date")), (row.get("status") or "open").strip().lower(), (row.get("risk") or "medium").strip().lower(), str(path), line))
    except OSError as exc:
        raise InputError(f"{path}: cannot read file: {exc}") from exc
    return actions
