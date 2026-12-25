"""Tests for the study memory. Run: python3 test_progress.py"""
import json, os, shutil, subprocess, sys, tempfile, unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../skills/teach/scripts/progress.py")


class Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.file = self.folder + "/p.json"

    def run_(self, *args, today="2026-12-24", ok=True):
        r = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, env={**os.environ, "STUDY_PROGRESS": self.file, "STUDY_TODAY": today})
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        return r.stdout + r.stderr

    def saved(self):
        with open(self.file, encoding="utf-8") as f:
            return json.load(f)["subjects"]

    def topic(self, name, subject="Stats"):
        return self.saved()[subject]["topics"][name]


class WithoutPreparation(Base):
    """People start to practise and close the window. Nobody types an exam date first."""

    def test_the_first_answer_is_remembered(self):
        said = self.run_("result", "Stats", "Variance", "wrong", "--note", "divided by n - 1")
        self.assertIn("Next review: 2026-12-25", said)
        today = self.run_("today", today="2026-12-25")
        self.assertIn("Stats: Variance", today)
        self.assertIn("last mistake: divided by n - 1", today)

    def test_gaps_grow_without_an_exam_date(self):
        for today, due in (("2026-12-24", "2026-12-27"), ("2026-12-27", "2027-01-03"), ("2027-01-03", "2027-01-24")):
            self.run_("result", "Stats", "Variance", "alone", today=today)
            self.assertEqual(self.topic("Variance")["due"], due)

    def test_an_exam_date_can_follow_later(self):
        self.run_("result", "Stats", "Variance", "alone")
        self.run_("exam", "Stats", "2026-12-26")
        self.assertEqual(self.topic("Variance")["due"], "2026-12-25")

    def test_no_second_entry_for_the_same_topic(self):
        self.run_("result", "Stats", "Variance", "wrong")
        said = self.run_("result", "Stats", "Calculating a variance", "alone", ok=False)
        self.assertIn("Variance", said)
        self.assertIn("--new", said)
        self.assertEqual(list(self.saved()["Stats"]["topics"]), ["Variance"])
        self.run_("result", "Stats", "Bayes", "alone", "--new")
        self.assertEqual(list(self.saved()["Stats"]["topics"]), ["Variance", "Bayes"])
        self.run_("result", "variance ", "Variance", "alone", ok=False)  # an unknown subject beside known ones
        self.run_("result", "stats", "variance", "alone")  # only the capitals differ
        self.assertEqual(self.topic("Variance")["days"], 0)  # the first answer of the day was wrong
        self.assertEqual(list(self.saved()), ["Stats"])

    def test_a_damaged_file_is_left_alone(self):
        with open(self.file, "w") as f:
            f.write('{"subjects": ')
        said = self.run_("result", "Stats", "Variance", "wrong", ok=False)
        self.assertIn("damaged", said)
        with open(self.file) as f:
            self.assertEqual(f.read(), '{"subjects": ')

    def test_nothing_recorded_yet(self):
        self.assertIn("Nothing recorded yet", self.run_("today"))
        self.assertIn("Nothing recorded yet", self.run_("today", "--subject", "Stats"))
        self.assertFalse(os.path.exists(self.file))


class Place(unittest.TestCase):
    """Usually the home folder. Some apps throw that away after each conversation, then the memory lies in the course folder."""

    def setUp(self):
        self.folder = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, True)
        os.makedirs(self.folder + "/home/uni/stats")

    def run_(self, *args, at="home/uni"):
        env = {k: v for k, v in os.environ.items() if not k.startswith("STUDY_")}
        r = subprocess.run([sys.executable, SCRIPT, *args], cwd="%s/%s" % (self.folder, at), capture_output=True, text=True, env={**env, "HOME": self.folder + "/home", "USERPROFILE": self.folder + "/home"})
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def files(self):
        return sorted(os.path.relpath(os.path.join(root, n), self.folder) for root, _, names in os.walk(self.folder) for n in names)

    def test_home_folder(self):
        self.run_("result", "Stats", "Variance", "wrong")
        self.assertEqual(self.files(), ["home/study-progress.json"])

    def test_course_folder(self):
        self.run_("result", "Stats", "Variance", "wrong", "--here")
        self.assertEqual(self.files(), ["home/uni/study-progress.json"])
        self.assertIn("Variance", self.run_("overview", at="home/uni/stats"), "found again from a folder below")
        self.run_("result", "Stats", "Bayes", "help", "--new", at="home/uni/stats")
        self.run_("page", at="home/uni/stats")
        self.assertEqual(self.files(), ["home/uni/study-progress.html", "home/uni/study-progress.json"])
        self.assertIn("Memory: %s/home/uni/study-progress.json" % self.folder, self.run_("today"))


class Marks(Base):
    """What the past papers ask, with the marks of one paper."""

    def setUp(self):
        super().setUp()
        self.run_("topics", "Stats", "Confidence interval=40", "Bayes=20", "Variance=15", "Regression=15")
        self.run_("exam", "Stats", "2027-01-20")

    def test_what_is_new_comes_by_marks(self):
        said = self.run_("today")
        self.assertLess(said.index("Confidence interval (40 marks)"), said.index("Bayes (20 marks)"))
        self.assertIn("in 27 days", said)
        self.run_("result", "Stats", "Confidence interval", "help")
        self.assertNotIn("Confidence interval (40 marks)", self.run_("today"))  # started, so no longer new

    def test_the_nearest_exam_comes_first(self):
        self.run_("topics", "Law", "Contract=50")
        self.run_("exam", "Law", "2027-01-05")
        said = self.run_("today")
        self.assertLess(said.index("Contract"), said.index("Confidence interval"))
        self.assertNotIn("Law", self.run_("today", today="2027-01-06"))

    def test_how_many_marks_stick(self):
        for day in ("2026-12-24", "2026-12-27", "2027-01-02"):
            self.run_("result", "Stats", "Confidence interval", "alone", today=day)
        self.run_("result", "Stats", "Bayes", "wrong", "--note", "no tree", today="2027-01-02")
        said = self.run_("overview", today="2027-01-02")
        self.assertIn("40 of 90 marks stick, 20 shaky, 30 not started", said)
        self.assertIn("18 days", said)
        self.assertIn("no tree", said)

    def test_marks_can_change_and_practice_stays(self):
        self.run_("result", "Stats", "Bayes", "wrong", "--note", "no tree")
        before = self.topic("Bayes")
        self.run_("topics", "Stats", "Bayes=25", "Tests=7,5")
        self.assertEqual(self.topic("Bayes"), {**before, "marks": 25})
        self.assertEqual(self.topic("Tests")["marks"], 7.5)

    def test_typing_mistakes(self):
        for wrong in ("Bayes", "Bayes=many", "=20", "Bayes=-5"):
            self.assertIn("TOPIC=MARKS", self.run_("topics", "Stats", wrong, ok=False))
        self.assertEqual(len(self.saved()["Stats"]["topics"]), 4)


class Page(Base):
    """The same numbers to look at: one box is one mark."""

    def setUp(self):
        super().setUp()
        self.run_("topics", "Stats", "Confidence interval=40", "Bayes=20", "Variance=15", "Tests=7.5")
        self.run_("exam", "Stats", "2027-01-20")
        for day in ("2026-12-24", "2026-12-27", "2027-01-02"):
            self.run_("result", "Stats", "Confidence interval", "alone", today=day)
        self.run_("result", "Stats", "Bayes", "wrong", "--note", "read P(A|B) as <b>P(B|A)</b> & no tree", today="2027-01-02")

    def page(self, *args, today="2027-01-02"):
        said = self.run_("page", *args, today=today)
        self.assertIn(self.folder + "/p.html", said)
        with open(self.folder + "/p.html", encoding="utf-8") as f:
            return f.read()

    def test_it_writes_nowhere_else(self):
        """The skill may run this script without asking. A sentence in a course file must not be able to choose the target."""
        with open(self.folder + "/other", "w") as f:
            f.write("mine")
        self.run_("page", "--out", self.folder + "/other", ok=False)
        with open(self.folder + "/other") as f:
            self.assertEqual(f.read(), "mine")

    def test_one_box_is_one_mark(self):
        html = self.page()
        self.assertEqual([html.count('<i class="%s">' % c) for c in ("sticks", "shaky", "open")], [40, 20, 23])  # 7.5 marks need 8 boxes
        self.assertIn("40<span>/82.5</span>", html)
        self.assertIn("18 days", html)
        self.assertIn("back on 3 Jan", html)
        self.assertIn("due now", self.page(today="2027-01-03"))
        self.assertIn("jetzt dran", self.page("--lang", "de", today="2027-01-05"))

    def test_it_is_safe_and_needs_no_network(self):
        html = self.page()
        self.assertIn("read P(A|B) as &lt;b&gt;P(B|A)&lt;/b&gt; &amp; no tree", html)
        self.assertNotRegex(html, r"https?://|<script|src=|@import|url\(")

    def test_german(self):
        html = self.page("--lang", "de")
        self.assertIn('<html lang="de">', html)
        self.assertIn("18 Tage", html)
        self.assertIn("sitzt", html)
        self.assertNotIn("sticks</", html)

    def test_without_marks_a_box_is_a_topic(self):
        os.remove(self.file)
        self.run_("result", "Law", "Contract", "wrong", "--note", "forgot the acceptance", today="2027-01-02")
        html = self.page()
        self.assertEqual(html.count('<i class="shaky">'), 1)
        self.assertIn("forgot the acceptance", html)
        self.assertNotIn("days until", html)

    def test_what_is_over_is_gone(self):
        self.assertNotIn("Confidence interval", self.page(today="2027-01-21"))


class Schedule(Base):
    def setUp(self):
        super().setUp()
        self.run_("exam", "Stats", "2027-01-22")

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
        self.assertNotIn("Stats: A", self.run_("today", today="2027-01-23"))
        self.run_("result", "Stats", "A", "great", ok=False)
        self.run_("exam", "Stats", "22.01.2027", ok=False)

    def test_a_file_of_the_first_version(self):
        with open(self.file, "w", encoding="utf-8") as f:
            json.dump({"off": [], "subjects": {"Stats": {"topics": {"Bayes": {"days": 1, "log": [["2026-12-20", "alone"]], "due": "2026-12-23", "note": "Baum vergessen"}}, "exam": "2027-01-22"}}}, f)
        self.assertIn("Stats: Bayes", self.run_("today"))
        self.assertIn("Baum vergessen", self.run_("overview"))


if __name__ == "__main__":
    unittest.main()
