"""Table and chart show the published numbers and nothing else."""
import json
import os
import re
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [ROOT, ROOT + "/behaviour"]
sys.dont_write_bytecode = True
import report

ROWS = {(r["model"], r["arm"]): r for r in report.summary(report.load())}


class Report(unittest.TestCase):
    def test_marks(self):
        self.assertEqual([round(ROWS["sonnet", a]["marks_mean"], 1) for a in "ABC"], [478.6] * 3)
        self.assertEqual([round(ROWS["haiku", a]["marks_mean"], 1) for a in "ABC"], [445.0, 440.7, 469.6])
        self.assertEqual([round(m, 1) for m in ROWS["haiku", "C"]["marks_all"]], [472.7, 458.0, 478.0])
        self.assertEqual((ROWS["sonnet", "A"]["rounds"], ROWS["haiku", "A"]["rounds"]), (1, 3))

    def test_costs(self):
        self.assertEqual([round(ROWS["sonnet", a]["cost_mean"], 2) for a in "ABC"], [1.62, 2.95, 6.75])
        self.assertEqual([round(ROWS["haiku", a]["cost_mean"], 2) for a in "ABC"], [0.18, 0.29, 1.60])

    def test_charts_are_current_and_readable(self):
        texts = []
        for mode in ("light", "dark"):
            with open("%s/../assets/benchmark-%s.svg" % (ROOT, mode), encoding="utf-8") as f:
                source = f.read()
            self.assertEqual(source, report.chart(report.summary(report.load()), mode))
            root = ET.fromstring(source)
            tag = lambda n: "{http://www.w3.org/2000/svg}" + n
            self.assertTrue(root.find(tag("title")).text and root.find(tag("desc")).text)
            texts.append(["".join(t.itertext()) for t in root.iter(tag("text"))])
            sizes = [float(x) for x in re.findall(r'font-size="([\d.]+)"', source)]
            self.assertGreaterEqual(min(sizes) * 380 / float(root.get("viewBox").split()[2]), 8.5)  # still readable on a phone
        self.assertEqual(*texts)
        for number in ("478.6", "445.0", "440.7", "469.6", "$1.62", "$2.95", "$6.75", "$0.18", "$0.29", "$1.60"):
            self.assertTrue(any(number in t for t in texts[0]), number)
        self.assertEqual(source.count("<rect"), 9)  # one tick per Haiku run

    def test_own_runs_can_be_summarised(self):
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            for n, (plain, solver) in enumerate(((40, 50), (44, 52)), 1):
                for setup, marks in (("plain", plain), ("solver", solver)):
                    for exam in ("s1", "s2"):
                        folder = "%s/r%d/%s-haiku/%s" % (t, n, setup, exam)
                        os.makedirs(folder)
                        with open(folder + "/run.json", "w") as f:
                            json.dump({"exam": exam, "model": "haiku", "setup": setup, "status": "ok", "cost_usd": .1, "seconds": 60, "tokens": 5, "models": ["claude-haiku-5-5"], "agents": 0, "skills": [], "intake_runs": 1, "check_runs": 2, "looked_at_reference": False, "error": ""}, f)
                        with open(folder + "/score.json", "w") as f:
                            json.dump({"marks": marks, "max": 60, "grading_cost_usd": .05, "parts": [{"id": "1a", "marks": marks, "max": 60, "issues": ["x: expected 1, got 2"], "not_graded": False}], "extracted": {"1a.0": "geheim"}}, f)
            rows = report.collect([t + "/r1", t + "/r2"])
            self.assertEqual(len(rows), 8)
            self.assertNotIn("geheim", json.dumps(rows))
            out = report.own_table(rows)
            self.assertIn("| Claude Haiku, mean of 2 runs | 84.0 of 120 | 102.0 of 120 |", out)
            self.assertIn("| Cost per run | $0.20 | $0.20 |", out)
            os.remove(t + "/r2/solver-haiku/s2/score.json")
            with self.assertRaises(SystemExit):  # never average over different exams
                report.own_table(report.collect([t + "/r1", t + "/r2"]))

    def test_table(self):
        out = subprocess.run([sys.executable, ROOT + "/report.py"], capture_output=True, text=True, check=True).stdout
        self.assertIn("| Claude Sonnet, 1 run | 478.6 | 478.6 | 478.6 |", out)
        self.assertIn("| Claude Haiku, mean of 3 runs | 445.0 | 440.7 | 469.6 |", out)


class FrontPage(unittest.TestCase):
    """The table people see first. Three columns, the same model, the same conversations."""

    def runs(self, **more):
        run = lambda case, setup, ok, cost, model="sonnet": {"case": case, "setup": setup, "model": model, "checks": {k: ok for k in ("rule", "source", "says_so", "remembers", "dates")}, "cost_usd": cost, "seconds": 1}
        return [run(case, setup, setup != "plain", cost) for setup, cost in (("plain", .1), ("sentences", .15), ("plugin", .2)) for case in report.FRONT_CASES] + [run("course-large", "plugin", False, 9, "opus")]

    def test_three_columns_of_one_model(self):
        text = report.front_table(self.runs())
        self.assertIn("| Claude Sonnet | alone | with four sentences | with superteaching |", text)
        self.assertIn("| 0 of 3 | 3 of 3 | 3 of 3 |", text)  # the run of Opus does not count
        self.assertIn("| $0.10 | $0.15 | $0.20 |", text)
        german = report.front_table(self.runs(), german=True)
        self.assertIn("| 0 von 3 | 3 von 3 | 3 von 3 |", german)
        self.assertIn("| 0,10 $ | 0,15 $ | 0,20 $ |", german)

    def test_the_six_sentences_stand_where_they_were_played(self):
        """Without them the row about two exams looks as if nothing but the plugin could do it."""
        six = [{"case": "two-exams-later", "setup": "six", "model": "sonnet", "checks": {"dates": ok}, "cost_usd": 1, "seconds": 1} for ok in (True, True, False)]
        self.assertIn("| 0 of 1 | 1 of 1, with six 2 of 3 | 1 of 1 |", report.front_table(self.runs() + six))
        self.assertIn("| 0 von 1 | 1 von 1, mit sechs 2 von 3 | 1 von 1 |", report.front_table(self.runs() + six, german=True))
        self.assertEqual(report.front_table(self.runs() + six).count("with six"), 1)

    def test_the_sentences_are_counted_right(self):
        import play
        count = lambda text: len([s for s in text.replace(".md", "").replace(". ", ".\n").splitlines() if s.strip()])
        self.assertEqual([count(play.HELP[s]) for s in ("sentences", "six")], [4, 6])

    def test_a_model_without_runs_has_no_column(self):
        run = lambda setup, model: {"case": "course-large", "setup": setup, "model": model, "checks": {"rule": True, "source": True}, "cost_usd": 1, "seconds": 1}
        table = report.behaviour_table([run("plain", "sonnet"), run("plugin", "sonnet"), run("plain", "opus")])
        self.assertIn("| Claude Sonnet |", table)
        self.assertNotIn("Opus", table)

    def test_a_column_without_runs_is_not_hidden(self):
        with self.assertRaises(SystemExit):
            report.front_table([r for r in self.runs() if (r["setup"], r["case"]) != ("sentences", "check-exam")])


class Later(unittest.TestCase):
    def test_four_columns(self):
        import cases
        self.assertEqual([check for check, _ in report.LATER], [c["id"] for c in cases.load("two-exams-later")["checks"]])
        run = lambda setup, dates: {"case": "two-exams-later", "setup": setup, "model": "sonnet", "checks": {"dates": dates, "mistake": True, "done": True, "still_fits": dates}, "cost_usd": .5, "seconds": 1}
        runs = [run("plain", False), run("sentences", False), run("six", True), run("six", False), run("plugin", True)]
        text = report.later_table(runs)
        self.assertIn("| Knows when the exams are | 0 of 1 | 0 of 1 | 1 of 2 | 1 of 1 |", text)
        self.assertIn("| $0.50 | $0.50 | $0.50 | $0.50 |", text)
        self.assertEqual([report.later_total(runs, "six"), report.later_total(runs, "plugin", german=True)], ["6 of 8 checks", "4 von 4 Prüfungen"])
        with self.assertRaises(SystemExit):
            report.later_table(runs[:3])


class Unseen(unittest.TestCase):
    """The course somebody else wrote. Every check is in the table, also those it fails."""

    def test_every_check_of_these_conversations(self):
        import cases
        wanted = [(name, c["id"]) for name in cases.NAMES if name.startswith("books-") for c in cases.load(name)["checks"]]
        self.assertEqual([(case, check) for case, check, _ in report.UNSEEN], wanted)
        run = lambda setup, case, failing=(), cost=.2: {"case": case, "setup": setup, "model": "sonnet", "checks": {c: c not in failing for n, c in wanted if n == case}, "cost_usd": cost, "seconds": 1}
        cases_ = sorted({n for n, _ in wanted})
        runs = [run("plain", n, ("remembers",), .1) for n in cases_] + [run("sentences", n) for n in cases_] * 2 + [run("plugin", n, ("points",), .4) for n in cases_]
        text = report.unseen_table(runs)
        self.assertEqual(text.count("\n"), len(wanted) + 3)
        self.assertRegex(text, r"\| [^|]*most marks[^|]* \| 1 of 1 \| 2 of 2 \| 0 of 1 \|")
        self.assertRegex(text, r"\| All checks together \| 12 of 14 \| 28 of 28 \| 13 of 14 \|")
        self.assertIn("| $0.10 | $0.20 | $0.40 |", text)
        with self.assertRaises(SystemExit):
            report.unseen_table([r for r in runs if r["setup"] != "plain"])


if __name__ == "__main__":
    unittest.main()
