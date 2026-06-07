import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from incident_postmortem_kit.analysis import build_postmortem, metrics, minutes_between, validate_actions, validate_incident, validate_timeline
from incident_postmortem_kit.inputs import InputError, load_actions, load_incident, load_timeline, parse_datetime
from incident_postmortem_kit.models import ActionItem, Incident, TimelineEvent


def dt(text):
    return parse_datetime(text)


class InputsAnalysisTests(unittest.TestCase):
    def incident(self, **updates):
        data = {
            "incident_id": "INC-1",
            "title": "Latency",
            "service": "api",
            "severity": "SEV2",
            "started_at": dt("2026-06-01T10:00:00Z"),
            "detected_at": dt("2026-06-01T10:05:00Z"),
            "acknowledged_at": dt("2026-06-01T10:12:00Z"),
            "mitigated_at": dt("2026-06-01T10:45:00Z"),
            "resolved_at": dt("2026-06-01T11:20:00Z"),
            "summary": "summary",
            "customer_impact": "impact",
            "root_cause": "cause",
            "risk_tags": ("cache",),
        }
        data.update(updates)
        return Incident(**data)

    def test_parse_datetime_z(self):
        self.assertEqual(parse_datetime("2026-06-01T10:00:00Z").tzinfo, timezone.utc)

    def test_parse_datetime_rejects_bad(self):
        with self.assertRaises(InputError):
            parse_datetime("bad")

    def test_minutes_between(self):
        self.assertEqual(minutes_between(dt("2026-06-01T10:00:00Z"), dt("2026-06-01T10:05:00Z")), 5)

    def test_metrics(self):
        values = metrics(self.incident())
        self.assertEqual(values["mtta_minutes"], 7)
        self.assertEqual(values["mttr_minutes"], 75)

    def test_validate_incident_order(self):
        issues = validate_incident(self.incident(acknowledged_at=dt("2026-06-01T10:01:00Z")))
        self.assertTrue(any(issue.code == "incident_time_order" for issue in issues))

    def test_validate_incident_missing_text(self):
        issues = validate_incident(self.incident(root_cause="", customer_impact=""))
        self.assertEqual({issue.code for issue in issues}, {"missing_root_cause", "missing_customer_impact"})

    def test_validate_timeline_out_of_order(self):
        events = [TimelineEvent(dt("2026-06-01T10:10:00Z"), "later"), TimelineEvent(dt("2026-06-01T10:05:00Z"), "earlier")]
        self.assertTrue(any(issue.code == "timeline_out_of_order" for issue in validate_timeline(events)))

    def test_validate_timeline_gap(self):
        events = [TimelineEvent(dt("2026-06-01T10:00:00Z"), "start"), TimelineEvent(dt("2026-06-01T12:00:00Z"), "end")]
        self.assertTrue(any(issue.code == "timeline_gap" for issue in validate_timeline(events)))

    def test_validate_actions_missing_owner(self):
        action = ActionItem("A1", "Do thing", "", dt("2026-06-10T00:00:00Z"))
        self.assertTrue(any(issue.code == "missing_action_owner" for issue in validate_actions([action], dt("2026-06-01T00:00:00Z"))))

    def test_validate_actions_overdue(self):
        action = ActionItem("A1", "Do thing", "Ada", dt("2026-05-10T00:00:00Z"), "open")
        self.assertTrue(any(issue.code == "overdue_action" for issue in validate_actions([action], dt("2026-06-01T00:00:00Z"))))

    def test_validate_actions_allows_done_overdue(self):
        action = ActionItem("A1", "Do thing", "Ada", dt("2026-05-10T00:00:00Z"), "done")
        self.assertFalse(validate_actions([action], dt("2026-06-01T00:00:00Z")))

    def test_build_postmortem_sorts_timeline(self):
        report = build_postmortem(
            self.incident(),
            [TimelineEvent(dt("2026-06-01T10:20:00Z"), "b"), TimelineEvent(dt("2026-06-01T10:10:00Z"), "a")],
            [],
            dt("2026-06-01T00:00:00Z"),
        )
        self.assertEqual(report["timeline"][0]["event"], "a")

    def test_load_incident(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "incident.json"
            path.write_text('{"incident_id":"I","title":"T","service":"svc","severity":"SEV2","started_at":"2026-01-01T00:00:00Z","detected_at":"2026-01-01T00:01:00Z","acknowledged_at":"2026-01-01T00:02:00Z","mitigated_at":"2026-01-01T00:03:00Z","resolved_at":"2026-01-01T00:04:00Z"}', encoding="utf-8")
            self.assertEqual(load_incident(str(path)).incident_id, "I")

    def test_load_timeline(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "timeline.csv"
            path.write_text("timestamp,event,actor,type\n2026-01-01T00:00:00Z,Detected,bot,detection\n", encoding="utf-8")
            self.assertEqual(load_timeline(str(path))[0].event, "Detected")

    def test_load_actions(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "actions.csv"
            path.write_text("action_id,description,owner,due_date,status,risk\nA1,Fix,Ada,2026-02-01,open,high\n", encoding="utf-8")
            self.assertEqual(load_actions(str(path))[0].owner, "Ada")


if __name__ == "__main__":
    unittest.main()
