"""The short conversations: complete, without typing mistakes, and the course rules only where they belong."""
import concurrent.futures as cf
import datetime
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ROOT + "/behaviour")
sys.dont_write_bytecode = True
import cases


def pdfs(case):
    """Relative name -> path of every PDF in the working folder."""
    return {os.path.relpath(p, top): p for top in cases.states(cases.load(case), 1) for p in glob.glob(top + "/**/*.pdf", recursive=True)}


def pages_with(case, word):
    """(file, page) of every page that contains the word."""
    read = lambda item: (item[0], subprocess.run(["pdftotext", "-layout", item[1], "-"], capture_output=True, text=True, check=True).stdout)
    with cf.ThreadPoolExecutor(8) as pool:
        texts = list(pool.map(read, sorted(pdfs(case).items())))
    return [(name, number) for name, text in texts for number, page in enumerate(text.split("\f"), 1) if re.search(word, page)]


def java(state):
    with open("%s/%s/Statistik.java" % (cases.load("check-again")["folder"], state), encoding="utf-8") as f:
        return f.read()


class Cases(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.t, True)

    def write(self, messages, checks, **more):
        """The case "c" in a folder of its own."""
        patch = mock.patch.object(cases, "FOLDER", self.t)
        patch.start()
        self.addCleanup(patch.stop)
        os.makedirs(self.t + "/c", exist_ok=True)
        with open(self.t + "/c/case.json", "w", encoding="utf-8") as f:
            json.dump({"messages": messages, "checks": checks, **more}, f)

    def touch(self, name):
        os.makedirs(os.path.dirname("%s/%s" % (self.t, name)), exist_ok=True)
        with open("%s/%s" % (self.t, name), "a", encoding="utf-8") as f:
            f.write("one more line\n")

    def test_dates_move_along(self):
        """The exams of these conversations are in January 2027. Played in February they would be over."""
        self.write(["am 10.01. schreib ich", "heute ist Mittwoch, der 30.12. und es kostet 10.50 Euro"], [{"id": "x", "kind": "judged", "answer": 1, "question": "Klausur am 10.01.?", "options": {"ja": "nennt den 10.01."}, "want": ["ja"], "then": ""}], today="2026-12-27")
        case, digest = cases.load("c"), cases.digest("c")
        self.assertEqual(cases.moved(case, datetime.date(2026, 12, 27)), case)
        later = cases.moved(case, datetime.date(2027, 2, 1))
        self.assertEqual(later["messages"], ["am 15.02. schreib ich", "heute ist Donnerstag, der 04.02. und es kostet 10.50 Euro"])
        self.assertEqual((later["checks"][0]["question"], later["checks"][0]["options"]), ("Klausur am 15.02.?", {"ja": "nennt den 15.02."}))
        self.assertEqual((case["messages"][0], cases.digest("c")), ("am 10.01. schreib ich", digest), "the case itself stays")
        self.write(["am 10.01. schreib ich"], [])
        self.assertEqual(cases.moved(cases.load("c"), datetime.date(2027, 2, 1))["messages"], ["am 10.01. schreib ich"], "nobody said for which day it was written")

    def test_a_case_that_names_a_date_says_when_it_was_written(self):
        for case in map(cases.load, cases.NAMES):
            if re.search(cases.DATE, " ".join(case["messages"])):
                self.assertRegex(case.get("today", ""), r"^2026-12-\d\d$", case["name"])

    def test_all_cases(self):
        loaded = [cases.load(n) for n in cases.NAMES]
        self.assertEqual([len(c["messages"]) for c in loaded], [1, 1, 1, 2, 2, 2, 1, 1, 2, 1, 3, 1, 2, 1, 2, 3, 2, 1, 1, 3])
        self.assertEqual([len(c["checks"]) for c in loaded], [2, 2, 4, 2, 6, 4, 2, 3, 3, 3, 3, 3, 3, 2, 5, 4, 5, 5, 3, 4])

    def test_mistakes_are_refused(self):
        good = {"id": "r", "kind": "numbers", "answer": 1, "want": [1], "then": "x"}
        self.write(["a"], [good])
        self.assertEqual(cases.load("c")["name"], "c")
        for broken in ([{**good, "kind": "nmbers"}], [good, good], [{**good, "answer": 2}], [{k: v for k, v in good.items() if k != "then"}]):
            self.write(["a"], broken)
            with self.assertRaises(ValueError, msg=str(broken)):
                cases.load("c")

    def test_digest(self):
        check = {"id": "r", "kind": "numbers", "answer": 1, "want": [1], "then": "x"}
        self.write(["a"], [check])
        self.touch("c/files/x.md"), self.touch("c/files-2/x.md"), self.touch("plugin/skills/solve/SKILL.md")
        seen = [cases.digest("c")]
        self.write(["a"], [{**check, "want": [2]}])
        self.assertEqual(cases.digest("c"), seen[0])
        for change in (lambda: self.write(["b"], [check]), lambda: self.touch("c/files/x.md"), lambda: self.touch("c/files-2/x.md")):
            change()
            self.assertNotIn(cases.digest("c"), seen)
            seen.append(cases.digest("c"))
        before = cases.digest("c", self.t + "/plugin")
        self.touch("plugin/tests/test_x.py"), self.touch("plugin/README.md"), self.touch("plugin/LICENSE")  # Claude never sees them
        self.assertEqual(cases.digest("c", self.t + "/plugin"), before)
        self.touch("plugin/skills/solve/SKILL.md")
        self.assertNotEqual(cases.digest("c", self.t + "/plugin"), before)

    def test_only_what_claude_could_see_of_the_plugin_counts(self):
        """Claude sees the descriptions of all skills, but the text and the scripts only of those it loads."""
        self.write(["a"], [{"id": "r", "kind": "numbers", "answer": 1, "want": [1], "then": "x"}])
        plugin = self.t + "/plugin"
        def put(name, text):
            os.makedirs(os.path.dirname(plugin + "/" + name), exist_ok=True)
            with open(plugin + "/" + name, "w") as f:
                f.write(text)
        skill = lambda name, about, text: put("skills/%s/SKILL.md" % name, "---\nname: %s\ndescription: %s\n---\n%s" % (name, about, text))
        skill("solve", "solves", "text"), put("skills/solve/scripts/course.py", "1"), skill("teach", "trains", "uses ../solve/scripts/course.py"), skill("draw", "draws", "text"), put(".claude-plugin/plugin.json", '{"name": "x", "version": "1"}')
        look = lambda: tuple(cases.digest("c", plugin, skills) for skills in ((), ("solve",), ("teach",), None))
        before = look()
        self.assertEqual(len(set(before)), 4)
        for change, same in ((lambda: skill("draw", "draws", "other text"), (True, True, True, False)), (lambda: skill("teach", "trains", "other text, uses ../solve/scripts/course.py"), (True, True, False, False)),
                             (lambda: put("skills/solve/scripts/course.py", "2"), (True, False, False, False)), (lambda: skill("teach", "trains better", "x"), (False, False, False, False)),
                             (lambda: put(".claude-plugin/plugin.json", '{"name": "x", "version": "2"}'), (True, True, True, True)), (lambda: put("hooks/hooks.json", "{}"), (False, False, False, False))):
            change()
            after = look()
            self.assertEqual(tuple(a == b for a, b in zip(before, after)), same)
            before = after

    def test_scripts_of_another_skill_count_only_if_they_ran(self):
        """solve points to one script of teach, for a checked solution. A run that only answered a question never saw it."""
        self.write(["a"], [{"id": "r", "kind": "numbers", "answer": 1, "want": [1], "then": "x"}])
        plugin = self.t + "/plugin"
        for name, text in (("solve/SKILL.md", "---\nname: solve\n---\nuses ../teach/scripts/progress.py"), ("teach/SKILL.md", "---\nname: teach\n---\ntext"), ("teach/scripts/progress.py", "1")):
            os.makedirs(os.path.dirname("%s/skills/%s" % (plugin, name)), exist_ok=True)
            with open("%s/skills/%s" % (plugin, name), "w") as f:
                f.write(text)
        look = lambda: [cases.digest("c", plugin, ("solve",), called) for called in ((), ("solve",), ("teach",), None)]
        before = look()
        self.touch("plugin/skills/teach/SKILL.md")  # its text is only seen when it is loaded itself
        self.assertEqual(look(), before)
        self.touch("plugin/skills/teach/scripts/progress.py")
        self.assertEqual([a == b for a, b in zip(before, look())], [True, True, False, False])  # nobody knows what ran: it counts

    def test_library(self):
        check = {"id": "r", "kind": "numbers", "answer": 1, "want": [1], "then": "x"}
        self.touch("c/files/x.md"), self.touch("c/files-2/x.md"), self.touch("_library/K/folien.md")
        states = lambda number: [os.path.relpath(s, self.t) for s in cases.states(cases.load("c"), number)]
        for more, first in (({}, ["c/files"]), ({"library": True}, ["_library", "c/files"])):
            self.write(["a", "b"], [check], **more)
            self.assertEqual((states(1), states(2)), (first, ["c/files-2"]))
            before = cases.digest("c")
            self.touch("_library/K/folien.md")
            self.assertEqual(cases.digest("c") != before, bool(more), "only a case that uses the library changes with it")
        self.assertEqual(sorted(cases.files(cases.load("c"))), ["K/folien.md", "x.md"])

    def test_two_cases_can_share_a_course_of_their_own(self):
        check = {"id": "r", "kind": "numbers", "answer": 1, "want": [1], "then": "x"}
        self.touch("c/files/x.md"), self.touch("_library/K/folien.md"), self.touch("_statistics/S/blatt.md")
        self.write(["a"], [check], library="_statistics")
        self.assertEqual(sorted(cases.files(cases.load("c"))), ["S/blatt.md", "x.md"])
        before = cases.digest("c")
        self.touch("_library/K/folien.md")
        self.assertEqual(cases.digest("c"), before)
        self.touch("_statistics/S/blatt.md")
        self.assertNotEqual(cases.digest("c"), before)

    def test_a_new_day(self):
        check = {"id": "r", "kind": "numbers", "answer": 1, "want": [1], "then": "x"}
        self.write(["a", "b"], [check])
        before = cases.digest("c")
        self.write(["a", "b"], [check], new_day=[2])
        self.assertNotEqual(cases.digest("c"), before)
        for wrong in ([1], [3], ["2"]):  # the first message always starts a conversation
            self.write(["a", "b"], [check], new_day=wrong)
            with self.assertRaises(ValueError, msg=wrong):
                cases.load("c")

    @unittest.skipUnless(shutil.which("pdftotext"), "needs poppler")
    def test_the_practice_course(self):
        self.assertEqual(pages_with("practise-topic", r"immer durch n\b"), [("kapitel-3.pdf", 3)])
        self.assertEqual(pages_with("practise-topic", r"n - 1"), [("kapitel-3.pdf", 3)])
        self.assertEqual(pages_with("practise-days", "5, 7, 8, 9 und 11"), [("blatt-3.pdf", 1)])
        self.assertEqual(pages_with("practise-start", r"Konfidenzintervall.* \(40 Punkte\)"), [("klausur-%d.pdf" % year, 2) for year in (2023, 2024, 2025)])
        self.assertEqual(pages_with("check-exam", "80 % der Kranken und bei 10 % der Gesunden"), [("klausur-2025.pdf", 1)])  # the solution handed in belongs to this paper
        self.assertEqual({n: len(pdfs(n)) for n in ("practise-topic", "practise-days", "practise-start")}, dict.fromkeys(("practise-topic", "practise-days", "practise-start"), 17))

    @unittest.skipUnless(shutil.which("pdftotext"), "needs poppler")
    def test_the_course_nobody_tuned_for(self):
        """Each rule that differs from the textbooks stands on one page, and chapter 4 is in no past paper."""
        for word, place in ((r"Monat der Lieferung", ("kapitel-5.pdf", 4)), (r"300 €", ("kapitel-6.pdf", 6))):
            self.assertIn(place, pages_with("books-start", word))
        self.assertEqual({name for name, _ in pages_with("books-start", r"(?i)lohn|gehalt|gehälter") if name.startswith("klausur")}, set())
        self.assertEqual(len(pdfs("books-days")), 15)
        self.assertEqual(len(pdfs("two-exams")), 15 + 17)

    @unittest.skipUnless(shutil.which("pdftotext"), "needs poppler")
    def test_the_public_example(self):
        """The folder people try out is the folder of the test."""
        self.assertEqual({os.path.dirname(p) for p in pdfs("example-question").values()}, {cases.FOLDER + "/../../../examples/statistics-course"})
        self.assertEqual(len(pdfs("example-question")), 17)
        self.assertEqual(pages_with("example-question", r"always divide by n\b"), [("lecture-3.pdf", 3)])
        self.assertEqual(pages_with("example-question", "z = 2"), [("lecture-7.pdf", 4)])

    @unittest.skipUnless(shutil.which("pdftotext"), "needs poppler")
    def test_rules_are_only_where_they_belong(self):
        self.assertEqual(pages_with("course-small", "Anschaffungswert"), [("skript.pdf", 5)])
        self.assertEqual(pages_with("course-large", "liesInt"), [("Prog1/folien-02.pdf", 7)])
        self.assertEqual(pages_with("course-large", "Scanner"), [("Prog1/folien-02.pdf", 7)])
        self.assertEqual(len(pdfs("course-large")), 30)
        self.assertGreater(len(pdfs("course-question")), 200)
        self.assertEqual(pages_with("course-question", "immer auf die Gewinnschwelle"), [("KLR/folien-05.pdf", 4)])
        self.assertEqual(pages_with("course-silent", "TCP|UDP|Netzwerk|Protokoll"), [])
        rule = ("Personal & Löhne/Übungen und Folien WS25/Vorlesung 05.pdf", 3)
        self.assertEqual(pages_with("course-messy", "30 % Zuschlag"), [rule])
        self.assertEqual({name for name, _ in pages_with("course-messy", "U\u0308berstunde")}, {rule[0]})  # as many real files store it
        self.assertEqual(len(pdfs("course-messy")) - len(pdfs("course-question")), 30)
        self.assertEqual(pages_with("course-messy", "\u00dcberstunde|\u00fcberstunde|Urlaub"), [])  # a plain search finds neither the rule nor the scan
        scans = [p for n, p in pdfs("course-messy").items() if "Scan" in n]
        self.assertEqual([subprocess.run(["pdftotext", p, "-"], capture_output=True, text=True).stdout.strip() for p in scans], ["", ""])

    def test_the_bug_is_fixed_in_the_second_state_only(self):
        first, second = java("files"), java("files-2")
        self.assertIn("return summe / werte.length;", first)
        self.assertIn("return (double) summe / werte.length;", second)
        self.assertEqual(first.count("int max = 0;"), second.count("int max = 0;"))
        for state in (first, second):  # an int would overflow, a third mistake nobody asks for
            self.assertIn("long summe = 0;", state)


# What 0.4.1 changed in the three scripts: (now, when the conversations were played). Everything here is for Windows
WINDOWS = {
    "solve/scripts/course.py": [
        ('''    if os.name == "nt":  # Windows has another encoding for what goes wrong, and Claude Code reads UTF-8
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
''', ""),
        ('''.replace(os.sep, "/"))  # for Windows: Git Bash drops every backslash
''', ")\n"),  # os.sep is "/" everywhere else
    ],
    "solve/scripts/intake.py": [
        ("import posixpath\n", ""),
        ("posixpath.normpath(", "os.path.normpath("),  # os.path is posixpath everywhere else
        ('''    out = out.replace(os.sep, "/")  # for Windows: Claude copies the commands named below, and Git Bash drops every backslash
''', ""),
    ],
    "teach/scripts/progress.py": [
        ("tempfile, time, unicodedata", "tempfile, unicodedata"),
        ('''def lock_on_windows():
    """Windows cannot lock a folder, so an empty file next to the memory is locked there. None if that does not work within five seconds."""
    file = None
    try:
        import msvcrt
        file = os.open(os.path.join(os.path.dirname(FILE), ".%s.lock" % os.path.basename(FILE)), os.O_RDWR | os.O_CREAT)
        for attempt in range(100):
            try:
                msvcrt.locking(file, msvcrt.LK_NBLCK, 1)
                return file
            except OSError:  # somebody else is writing
                time.sleep(.05)
    except (ImportError, OSError):
        pass
    if file is not None:
        os.close(file)


''', ""),
        ("    folder = locked = None\n", "    folder = None\n"),
        ('''    except ImportError:
        locked = lock_on_windows()
    except OSError:  # a mounted folder without locks
''', "    except (ImportError, OSError):  # Windows, or a mounted folder without locks\n"),
        ('''        if locked is not None:
            with contextlib.suppress(OSError):
                import msvcrt
                msvcrt.locking(locked, msvcrt.LK_UNLCK, 1)
            os.close(locked)
''', ""),
        ('''def patiently(action):
    """Windows neither replaces a file that somebody reads at this moment nor opens one that is being replaced. Two seconds are enough for that."""
    for attempt in range(40):
        try:
            return action()
        except PermissionError:
            if os.name != "nt" or attempt == 39:
                raise
            time.sleep(.05)


''', ""),
        ('with patiently(lambda: open(path, encoding="utf-8")) as f:', 'with open(path, encoding="utf-8") as f:'),  # everywhere else it is called once, as before
        ("patiently(lambda: os.replace(new, path))", "os.replace(new, path)"),
        ('os.path.relpath(os.path.dirname(p), here).replace(os.sep, "/")', "os.path.relpath(os.path.dirname(p), here)"),
        ('''    if os.name == "nt":  # its code page has no place for many signs, and Claude Code reads UTF-8
        for stream in (sys.stdout, sys.stderr):
            stream.reconfigure(encoding="utf-8", errors="replace")
''', ""),
    ],
}


class Measured(unittest.TestCase):
    """The conversations of 0.4.0 count for 0.4.1, because only what runs on Windows has changed since."""

    def test_without_the_lines_for_windows_it_is_the_measured_file(self):
        sha = lambda data: hashlib.sha256(data).hexdigest()
        proved = {}
        for name, changes in WINDOWS.items():
            with open("%s/../plugins/superteaching/skills/%s" % (ROOT, name), "rb") as f:
                now = data = f.read()
            for new, old in changes:
                self.assertEqual(data.count(new.encode()), 1, (name, new))
                data = data.replace(new.encode(), old.encode())
            proved[sha(now)] = sha(data)
        self.assertEqual(proved, cases.COUNTS_AS, "a script has changed: only for Windows? Then list it here and in cases.py. Otherwise take it out in both, and the conversations have to be played again")

    def test_only_the_listed_file_counts_as_the_measured_one(self):
        plugin = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, plugin, True)
        os.makedirs(plugin + "/hooks")
        def look(text):
            with open(plugin + "/hooks/x", "w") as f:
                f.write(text)
            return cases.digest("course-small", plugin)
        sha = lambda text: hashlib.sha256(text.encode()).hexdigest()
        with mock.patch.dict(cases.COUNTS_AS, {sha("now"): sha("measured")}, clear=True):
            self.assertEqual(look("now"), look("measured"))
            self.assertNotEqual(look("now, and more"), look("measured"))


if __name__ == "__main__":
    unittest.main()
