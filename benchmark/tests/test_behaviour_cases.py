"""The six conversations: complete, without typing mistakes, and the course rules only where they belong."""
import glob
import json
import os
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
    folder = cases.load(case)["folder"] + "/files"
    return sorted(os.path.relpath(p, folder) for p in glob.glob(folder + "/**/*.pdf", recursive=True))


def pages_with(case, word):
    """(file, page) of every page that contains the word."""
    found = []
    for name in pdfs(case):
        text = subprocess.run(["pdftotext", "-layout", "%s/files/%s" % (cases.load(case)["folder"], name), "-"], capture_output=True, text=True, check=True).stdout
        found += [(name, number) for number, page in enumerate(text.split("\f"), 1) if word in page]
    return found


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

    def test_six_cases(self):
        loaded = [cases.load(n) for n in cases.NAMES]
        self.assertEqual([len(c["messages"]) for c in loaded], [1, 1, 1, 2, 2, 2])
        self.assertEqual([len(c["checks"]) for c in loaded], [2, 2, 4, 2, 5, 3])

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
        self.touch("plugin/tests/test_x.py")
        self.assertEqual(cases.digest("c", self.t + "/plugin"), before)
        self.touch("plugin/skills/solve/SKILL.md")
        self.assertNotEqual(cases.digest("c", self.t + "/plugin"), before)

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

    @unittest.skipUnless(shutil.which("pdftotext"), "needs poppler")
    def test_rules_are_only_where_they_belong(self):
        self.assertEqual(pages_with("course-small", "Anschaffungswert"), [("skript.pdf", 5)])
        self.assertEqual(pages_with("course-large", "liesInt"), [("Prog1/folien-02.pdf", 7)])
        self.assertEqual(pages_with("course-large", "Scanner"), [("Prog1/folien-02.pdf", 7)])
        self.assertEqual(len(pdfs("course-large")), 30)

    def test_the_bug_is_fixed_in_the_second_state_only(self):
        first, second = java("files"), java("files-2")
        self.assertIn("return summe / werte.length;", first)
        self.assertIn("return (double) summe / werte.length;", second)
        self.assertEqual(first.count("int max = 0;"), second.count("int max = 0;"))
        for state in (first, second):  # an int would overflow, a third mistake nobody asks for
            self.assertIn("long summe = 0;", state)


if __name__ == "__main__":
    unittest.main()
