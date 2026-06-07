from __future__ import annotations

import json
from typing import Mapping


def render_report(report: Mapping[str, object], fmt: str) -> str:
    if fmt == "json":
        return json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if fmt == "markdown":
        return render_markdown(report)
    raise ValueError(f"unsupported format: {fmt}")


def render_markdown(report: Mapping[str, object]) -> str:
    incident = report.get("incident", {})
    metrics = report.get("metrics", {})
    lines = [
        f"# Incident Postmortem: {_get(incident, 'title')}",
        "",
        "## Summary",
        "",
        f"- Incident ID: {_get(incident, 'incident_id')}",
        f"- Service: {_get(incident, 'service')}",
        f"- Severity: {_get(incident, 'severity')}",
        f"- Result: {'PASS' if report.get('ok') else 'NEEDS ATTENTION'}",
        f"- Risk tags: {', '.join(_get(incident, 'risk_tags', [])) if _get(incident, 'risk_tags', []) else 'none'}",
        "",
        str(_get(incident, "summary")),
        "",
        "## Metrics",
        "",
        f"- Impact window: {metrics.get('impact_minutes', 0)} minutes",
        f"- MTTA: {metrics.get('mtta_minutes', 0)} minutes",
        f"- Mitigation time: {metrics.get('mitigation_minutes', 0)} minutes",
        f"- MTTR: {metrics.get('mttr_minutes', 0)} minutes",
        "",
        "## Customer Impact",
        "",
        str(_get(incident, "customer_impact")),
        "",
        "## Root Cause",
        "",
        str(_get(incident, "root_cause")),
        "",
        "## Timeline",
        "",
        "| Time | Type | Actor | Event |",
        "| --- | --- | --- | --- |",
    ]
    for event in report.get("timeline", []):
        if isinstance(event, Mapping):
            lines.append(f"| {_escape(event.get('timestamp', ''))} | {_escape(event.get('type', ''))} | {_escape(event.get('actor', ''))} | {_escape(event.get('event', ''))} |")
    lines.extend(["", "## Action Items", "", "| ID | Owner | Due | Status | Risk | Description |", "| --- | --- | --- | --- | --- | --- |"])
    for action in report.get("actions", []):
        if isinstance(action, Mapping):
            lines.append(f"| {_escape(action.get('action_id', ''))} | {_escape(action.get('owner', ''))} | {_escape(action.get('due_date', ''))} | {_escape(action.get('status', ''))} | {_escape(action.get('risk', ''))} | {_escape(action.get('description', ''))} |")
    lines.extend(["", "## Checks", ""])
    checks = report.get("checks", [])
    if checks:
        for issue in checks:
            if isinstance(issue, Mapping):
                lines.append(f"- [{str(issue.get('severity', '')).upper()}] {issue.get('code')}: {issue.get('message')}")
    else:
        lines.append("- No issues found.")
    return "\n".join(lines).rstrip() + "\n"


def _get(value: object, key: str, fallback: object = "") -> object:
    if isinstance(value, Mapping):
        return value.get(key, fallback)
    return fallback


def _escape(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")
