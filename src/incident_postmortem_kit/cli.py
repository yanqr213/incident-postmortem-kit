from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Sequence

from .analysis import build_postmortem
from .inputs import InputError, load_actions, load_incident, load_timeline
from .reports import render_report


EXIT_OK = 0
EXIT_ERROR = 1
EXIT_CHECK_FAILED = 2


TEMPLATE_INCIDENT = {
    "incident_id": "INC-2026-001",
    "title": "Checkout latency spike",
    "service": "checkout-api",
    "severity": "SEV2",
    "started_at": "2026-06-01T10:00:00Z",
    "detected_at": "2026-06-01T10:05:00Z",
    "acknowledged_at": "2026-06-01T10:12:00Z",
    "mitigated_at": "2026-06-01T10:45:00Z",
    "resolved_at": "2026-06-01T11:20:00Z",
    "summary": "Checkout latency increased after a cache rollout.",
    "customer_impact": "Some users saw slow checkout responses.",
    "root_cause": "Cache shard hot key amplified database calls.",
    "risk_tags": ["cache", "database", "rollback"],
}

TEMPLATE_TIMELINE = """timestamp,event,actor,type
2026-06-01T10:05:00Z,Alert fired for checkout p95 latency,monitoring,detection
2026-06-01T10:12:00Z,On-call acknowledged incident,Ada,acknowledgement
2026-06-01T10:45:00Z,Rolled back cache change,Grace,mitigation
2026-06-01T11:20:00Z,Latency returned to baseline,Ada,resolution
"""

TEMPLATE_ACTIONS = """action_id,description,owner,due_date,status,risk
A1,Add hot-key dashboard,Ada,2026-06-15,open,medium
A2,Document cache rollback runbook,Grace,2026-06-18,in_progress,low
"""


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "init-template":
            return _init_template(args)
        if args.command == "inspect":
            report = _load_report(args)
            print(json.dumps({"incident": report["incident"], "metrics": report["metrics"], "checks": report["checks"], "ok": report["ok"]}, indent=2, ensure_ascii=False))
            return EXIT_OK
        if args.command in {"report", "check"}:
            report = _load_report(args)
            text = render_report(report, args.format)
            if args.output:
                Path(args.output).write_text(text, encoding="utf-8")
            else:
                print(text, end="")
            if args.command == "check" and not report["ok"]:
                return EXIT_CHECK_FAILED
            return EXIT_OK
    except (InputError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    parser.print_help(sys.stderr)
    return EXIT_ERROR


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="incident-postmortem")
    subparsers = parser.add_subparsers(dest="command", required=True)

    for command_name in ("report", "check", "inspect"):
        command = subparsers.add_parser(command_name, help=f"{command_name} incident postmortem files")
        command.add_argument("--incident", required=True)
        command.add_argument("--timeline", required=True)
        command.add_argument("--actions", required=True)
        if command_name in {"report", "check"}:
            command.add_argument("--format", choices=("markdown", "json"), default="markdown")
            command.add_argument("--output")

    init = subparsers.add_parser("init-template", help="write starter incident, timeline, and action files")
    init.add_argument("--dir", default=".")
    init.add_argument("--force", action="store_true")
    return parser


def _load_report(args: argparse.Namespace) -> dict[str, object]:
    return build_postmortem(load_incident(args.incident), load_timeline(args.timeline), load_actions(args.actions))


def _init_template(args: argparse.Namespace) -> int:
    root = Path(args.dir)
    root.mkdir(parents=True, exist_ok=True)
    files = {
        root / "incident.json": json.dumps(TEMPLATE_INCIDENT, indent=2, ensure_ascii=False) + "\n",
        root / "timeline.csv": TEMPLATE_TIMELINE,
        root / "actions.csv": TEMPLATE_ACTIONS,
    }
    for path, text in files.items():
        if path.exists() and not args.force:
            raise InputError(f"{path} already exists; use --force to overwrite")
        path.write_text(text, encoding="utf-8")
    print(f"wrote templates to {root}")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
