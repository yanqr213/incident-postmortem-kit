import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

from incident_postmortem_kit.cli import EXIT_CHECK_FAILED, EXIT_ERROR, EXIT_OK, main
from incident_postmortem_kit.inputs import parse_datetime
from incident_postmortem_kit.reports import render_report


GOOD_INCIDENT = {
    "incident_id": "INC-1",
    "title": "Latency",
    "service": "api",
    "severity": "SEV2",
    "started_at": "2026-06-01T10:00:00Z",
    "detected_at": "2026-06-01T10:05:00Z",
    "acknowledged_at": "2026-06-01T10:12:00Z",
    "mitigated_at": "2026-06-01T10:45:00Z",
    "resolved_at": "2026-06-01T11:20:00Z",
    "summary": "summary",
    "customer_impact": "impact",
    "root_cause": "cause",
    "risk_tags": ["cache"],
}


class ReportsCliTests(unittest.TestCase):
    def run_cli(self, args):
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            return main(args)

    def write_files(self, tmp, bad_action=False):
        root = Path(tmp)
        incident = root / "incident.json"
        timeline = root / "timeline.csv"
        actions = root / "actions.csv"
        incident.write_text(json.dumps(GOOD_INCIDENT), encoding="utf-8")
        timeline.write_text("timestamp,event,actor,type\n2026-06-01T10:05:00Z,Detected,bot,detection\n2026-06-01T10:12:00Z,Ack,Ada,acknowledgement\n", encoding="utf-8")
        if bad_action:
            actions.write_text("action_id,description,owner,due_date,status,risk\nA1,Fix,,2026-01-01,open,high\n", encoding="utf-8")
        else:
            actions.write_text("action_id,description,owner,due_date,status,risk\nA1,Fix,Ada,2026-12-01,open,high\n", encoding="utf-8")
        return incident, timeline, actions

    def test_render_markdown(self):
        report = {"incident": {"title": "T", "incident_id": "I", "service": "svc", "severity": "SEV2", "risk_tags": []}, "metrics": {}, "timeline": [], "actions": [], "checks": [], "ok": True}
        text = render_report(report, "markdown")
        self.assertIn("# Incident Postmortem", text)

    def test_render_json(self):
        report = {"incident": {"title": "T"}, "metrics": {}, "timeline": [], "actions": [], "checks": [], "ok": True}
        self.assertTrue(json.loads(render_report(report, "json"))["ok"])

    def test_cli_report_writes_markdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            incident, timeline, actions = self.write_files(tmp)
            output = Path(tmp) / "postmortem.md"
            code = self.run_cli(["report", "--incident", str(incident), "--timeline", str(timeline), "--actions", str(actions), "--output", str(output)])
            self.assertEqual(code, EXIT_OK)
            self.assertIn("MTTR", output.read_text(encoding="utf-8"))

    def test_cli_report_writes_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            incident, timeline, actions = self.write_files(tmp)
            output = Path(tmp) / "postmortem.json"
            code = self.run_cli(["report", "--incident", str(incident), "--timeline", str(timeline), "--actions", str(actions), "--format", "json", "--output", str(output)])
            self.assertEqual(code, EXIT_OK)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["incident"]["incident_id"], "INC-1")

    def test_cli_check_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            incident, timeline, actions = self.write_files(tmp)
            self.assertEqual(self.run_cli(["check", "--incident", str(incident), "--timeline", str(timeline), "--actions", str(actions)]), EXIT_OK)

    def test_cli_check_failed_for_bad_action(self):
        with tempfile.TemporaryDirectory() as tmp:
            incident, timeline, actions = self.write_files(tmp, bad_action=True)
            self.assertEqual(self.run_cli(["check", "--incident", str(incident), "--timeline", str(timeline), "--actions", str(actions)]), EXIT_CHECK_FAILED)

    def test_cli_inspect(self):
        with tempfile.TemporaryDirectory() as tmp:
            incident, timeline, actions = self.write_files(tmp)
            self.assertEqual(self.run_cli(["inspect", "--incident", str(incident), "--timeline", str(timeline), "--actions", str(actions)]), EXIT_OK)

    def test_cli_init_template(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.run_cli(["init-template", "--dir", tmp]), EXIT_OK)
            self.assertTrue((Path(tmp) / "incident.json").exists())

    def test_cli_error_for_missing_file(self):
        self.assertEqual(self.run_cli(["inspect", "--incident", "missing.json", "--timeline", "missing.csv", "--actions", "missing.csv"]), EXIT_ERROR)

    def test_parse_datetime_import_path_used(self):
        self.assertEqual(parse_datetime("2026-01-01T00:00:00Z").year, 2026)


if __name__ == "__main__":
    unittest.main()
