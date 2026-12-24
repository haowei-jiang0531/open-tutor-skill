"""All records in these examples are fictional and stored in temporary directories."""

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".agents/skills/open-tutor/scripts"))
import teach  # noqa: E402


def example(slug):
    return json.loads(
        (ROOT / "examples" / (slug + ".json")).read_text(encoding="utf-8")
    )


class Workflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = Path(temp.name) / "records"
        self.time = datetime(2025, 1, 1, tzinfo=timezone.utc)
        self.course = "maps"
        self.rev = 0

    def run_command(self, verb, data=None, course=None):
        return teach.run(
            self.store, course or self.course, verb, data, self.time.isoformat()
        )

    def apply(self, op, **data):
        result = self.run_command("apply", {"rev": self.rev, "op": op, "data": data})
        self.rev = result["rev"]
        return result

    def start(self, **extra):
        self.brief = {**example("maps"), **extra}
        return self.apply("design", brief=self.brief)

    def begin(self, task="Estimate path A"):
        result = self.apply(
            "begin", unit="scale", task=task, criteria=["Figures", "Units"]
        )
        self.attempt = result["pending"]["attempt"]
        return result

    def mark(self, met=True, assisted=False):
        return self.apply(
            "mark",
            attempt=self.attempt,
            met=[met, True],
            assisted=assisted,
            basis="Checked both claims",
        )

    def test_preview_budget_and_openings(self):
        for mins in (5, 6, 14, 15, 25, 43, 90, 480):
            for kind in teach.FORMATS:
                plan = teach.design({**example("maps"), "kind": kind, "minutes": mins})
                self.assertEqual(sum(s["minutes"] for s in plan["session"]), mins)
                self.assertGreater(min(s["minutes"] for s in plan["session"]), 0)
                self.assertEqual(plan["opening"], "example")
        self.assertEqual(teach.design(example("editing"))["opening"], "conversation")
        with self.assertRaises(teach.Invalid):
            teach.design({**example("editing"), "steps": ["open", "unknown"]})

    def test_no_state_until_first_write(self):
        self.assertEqual(self.run_command("today")["rev"], 0)
        self.assertFalse(self.store.exists())
        with self.assertRaises(teach.Invalid):
            self.run_command("today", course="../outside")

    def test_diagnostic_is_not_a_test(self):
        self.assertEqual(self.start(opening="diagnostic")["action"], "diagnostic")
        state = self.apply(
            "observe",
            unit="scale",
            activity="diagnostic",
            evidence="Unsure",
            next="example",
        )
        self.assertEqual(state["action"], "example")
        unit = state["progress"]["scale"]
        self.assertFalse(unit["verified"])
        self.assertEqual(unit["independent_misses"], 0)
        with self.assertRaises(teach.Invalid):
            self.apply(
                "observe",
                unit="scale",
                activity="diagnostic",
                evidence="Known",
                next="ready",
            )

    def test_no_exam_path(self):
        self.start(verification="off")
        with self.assertRaises(teach.Invalid):
            self.begin()
        state = self.apply(
            "observe",
            unit="scale",
            activity="practice",
            evidence="Tried both",
            next="ready",
        )
        self.assertEqual(state["unit"], "routes")
        self.assertFalse(state["progress"]["scale"]["verified"])

    def test_dag_and_required_checks(self):
        self.start(verification="required")
        s = self.apply(
            "observe",
            unit="scale",
            activity="practice",
            evidence="Explained",
            next="ready",
        )
        self.assertEqual(s["action"], "offer_check")
        with self.assertRaises(teach.Invalid):
            self.apply(
                "observe",
                unit="routes",
                activity="practice",
                evidence="early",
                next="practice",
            )
        self.begin()
        self.apply("answer", attempt=self.attempt, answer="A response")
        self.assertEqual(self.mark()["unit"], "routes")
        v = self.apply("void", attempt=self.attempt, reason="Ambiguous question")
        self.assertTrue(v["progress"]["routes"]["blocked_by"])
        self.assertEqual(len(self.run_command("export")["events"]), self.rev)

    def test_conversation_resume_without_scoring(self):
        self.start(verification="off", opening="conversation")
        message = "What could you observe directly?"
        self.apply("pause", resume=message)
        resumed = self.run_command("today")
        self.assertEqual(resumed["resume_note"], message)
        self.assertEqual(resumed["progress"]["scale"]["observations"], 0)
        self.assertFalse(resumed["progress"]["scale"]["verified"])
        state = self.apply(
            "observe",
            unit="scale",
            activity="conversation",
            evidence="Gave an example",
            next="practice",
        )
        self.assertNotIn("resume_note", state)

    def test_help_survives_handoff(self):
        self.start(verification="required")
        self.begin()
        self.apply("hint", attempt=self.attempt, help="Hidden clue")
        self.apply("pause", resume="Hidden assessment note")
        state = self.run_command("today")
        self.assertNotIn("Hidden", str(state))
        self.assertEqual(state["pending"]["hints"], 1)
        self.apply("answer", attempt=self.attempt, answer="Attempt")
        with self.assertRaises(teach.Invalid):
            self.mark()
        state = self.mark(assisted=True)
        self.assertEqual(state["progress"]["scale"]["assisted"], 1)
        self.assertFalse(state["progress"]["scale"]["can_continue"])
        with self.assertRaises(teach.Invalid):
            self.begin()

    def test_pending_blocks_new_checks_or_rewrites(self):
        self.start()
        self.begin()
        with self.assertRaises(teach.Invalid):
            self.begin("Other variant")
        with self.assertRaises(teach.Invalid):
            self.mark()
        with self.assertRaises(teach.Invalid):
            self.apply("design", brief=self.brief, reason="Update")
        self.apply("cancel", attempt=self.attempt, reason="Interrupted")
        self.assertFalse(self.run_command("today")["progress"]["scale"]["verified"])

    def test_review_without_priming(self):
        self.start(review_days=3)
        self.begin()
        self.apply("answer", attempt=self.attempt, answer="My answer")
        self.mark()
        self.apply("pause", resume="do not show on a cold check")
        self.time += timedelta(days=3)
        state = self.run_command("today")
        self.assertEqual(state["action"], "review")
        self.assertNotIn("resume_note", state)
        self.assertEqual(state["session"], [])
        self.begin("Changed input")
        self.apply("answer", attempt=self.attempt, answer="A guess")
        self.assertEqual(self.mark(False)["action"], "simplify")

    def test_design_revision_keeps_evidence(self):
        self.start()
        self.apply(
            "observe",
            unit="scale",
            activity="conversation",
            evidence="Learner preference",
            next="example",
        )
        new = self.apply(
            "design", brief={**self.brief, "minutes": 12}, reason="Less time"
        )
        self.assertEqual(new["plan_version"], 2)
        self.assertEqual(new["progress"]["scale"]["observations"], 1)
        with self.assertRaises(teach.Invalid):
            self.apply("design", brief=example("editing"), reason="Different skill")

    def test_no_lost_update_or_silent_overwrite(self):
        before = self.start()
        with self.assertRaises(teach.Invalid):
            self.run_command(
                "apply", {"op": "pause", "data": {"resume": "stale"}, "rev": 0}
            )
        self.assertEqual(before, self.run_command("today"))
        with self.assertRaises(teach.Invalid):
            self.run_command("import", self.run_command("export"))

    def test_import_roundtrip_and_atomic_rejection(self):
        self.start()
        self.begin()
        self.apply("answer", attempt=self.attempt, answer="Unicode 例子")
        raw = self.run_command("export")
        self.assertEqual(
            self.run_command("import", raw, "another"), self.run_command("today")
        )
        raw["events"][-1]["seq"] += 1
        with self.assertRaises(teach.Invalid):
            self.run_command("import", raw, "bad")
        self.assertEqual(self.run_command("today", course="bad")["rev"], 0)

    def test_public_cli(self):
        cwd = self.store.parent

        def cli(*args):
            result = subprocess.run(
                [sys.executable, "-B", str(ROOT / "tutor.py"), *args],
                cwd=cwd,
                capture_output=True,
                check=True,
            )
            return json.loads(result.stdout)

        sample = ROOT / "examples" / "start-maps.json"
        self.assertEqual(
            cli("preview", "--file", str(ROOT / "examples" / "editing.json"))[
                "minutes"
            ],
            35,
        )
        self.assertFalse((cwd / ".tutor").exists())
        state = cli("apply", "maps", "--file", str(sample))
        self.assertEqual(cli("today", "maps"), state)
        self.assertTrue((cwd / ".tutor" / ".gitignore").exists())
        private = cwd / "archive.json"
        cli("export", "maps", "--to", str(private))
        self.assertEqual(cli("import", "maps-copy", "--file", str(private)), state)


if __name__ == "__main__":
    unittest.main()
