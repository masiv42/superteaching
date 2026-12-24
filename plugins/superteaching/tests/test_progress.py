"""Tests for the review schedule. Run: python3 test_progress.py"""
import json, os, subprocess, sys, tempfile, unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../skills/teach/scripts/progress.py")


class Progress(unittest.TestCase):
    def setUp(self):
        self.file = tempfile.mkdtemp() + "/p.json"
        self.run_("exam", "Stats", "2027-01-22")

    def run_(self, *args, today="2026-12-24", ok=True):
        r = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, env={**os.environ, "STUDY_PROGRESS": self.file, "STUDY_TODAY": today})
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def topic(self, name):
        with open(self.file) as f:
            return json.load(f)["subjects"]["Stats"]["topics"][name]

    def test_gap_grows(self):
        for today, days, due in (("2026-12-24", 1, "2026-12-27"), ("2026-12-27", 2, "2027-01-04"), ("2027-01-04", 3, "2027-01-20")):
            self.run_("result", "Stats", "Bayes", "alone", today=today)
            self.assertEqual((self.topic("Bayes")["days"], self.topic("Bayes")["due"]), (days, due))

    def test_one_day_counts_once(self):
        for _ in range(3):
            self.run_("result", "Stats", "Bayes", "alone")
        self.assertEqual(self.topic("Bayes")["days"], 1)

    def test_help_and_wrong_come_back_tomorrow(self):
        self.run_("result", "Stats", "A", "wrong", "--note", "swapped P(A|B)")
        self.run_("result", "Stats", "A", "alone")
        self.assertEqual((self.topic("A")["days"], self.topic("A")["due"]), (0, "2026-12-25"))
        self.assertIn("swapped", self.run_("today", today="2026-12-25"))

    def test_days_off_and_exam_limit(self):
        self.run_("off", "2026-12-25", "2026-12-29")
        self.run_("result", "Stats", "A", "help")
        self.assertEqual(self.topic("A")["due"], "2026-12-30")
        self.run_("exam", "Stats", "2026-12-28")
        self.assertEqual(self.topic("A")["due"], "2026-12-27")

    def test_past_exam_and_errors(self):
        self.run_("result", "Stats", "A", "help")
        self.assertIn("Nothing due", self.run_("today", today="2027-01-23"))
        self.run_("result", "Physics", "A", "alone", ok=False)
        self.run_("result", "Stats", "A", "great", ok=False)

    def test_similar_topic(self):
        self.run_("result", "Stats", "Bayes theorem", "help")
        self.assertIn("Similar", self.run_("result", "Stats", "bayes", "alone"))


if __name__ == "__main__":
    unittest.main()
