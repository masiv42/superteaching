"""The exams are exactly the ones Claude got, and the references fit together."""
import glob
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import shutil
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
EXAMS = ["k%d" % i for i in range(1, 9)]


def reference(exam):
    with open("%s/reference/%s.json" % (ROOT, exam), encoding="utf-8") as f:
        return json.load(f)


class Exams(unittest.TestCase):
    def test_frozen(self):
        with open(ROOT + "/exams.md5") as f:
            wanted = dict(reversed(line.split(maxsplit=1)) for line in f.read().splitlines())
        def md5(path):
            with open(path, "rb") as f:
                return hashlib.md5(f.read()).hexdigest()
        found = {os.path.relpath(p, ROOT): md5(p) for d in ("exams", "reference") for p in glob.glob("%s/%s/**/*" % (ROOT, d), recursive=True) if os.path.isfile(p)}
        self.assertEqual(found, wanted)

    def test_marks_and_parts(self):
        self.assertEqual(sum(len(reference(e)["teile"]) for e in EXAMS), 72)
        for e in EXAMS:
            self.assertEqual(sum(t["punkte"] for t in reference(e)["teile"]), 60, e)

    def test_new_exams(self):
        for e in ("s1", "s2", "s3"):
            self.assertEqual(sum(t["punkte"] for t in reference(e)["teile"]), 60, e)

    def test_parts_match_the_results(self):
        with open(ROOT + "/results/results.json", encoding="utf-8") as f:
            runs = json.load(f)["runs"]
        for r in runs:
            self.assertEqual([p["id"] for p in r["parts"]], [t["marke"] for t in reference(r["exam"])["teile"]])

    def test_images_carry_no_metadata(self):
        for p in glob.glob(ROOT + "/exams/*/*.jpg"):
            with open(p, "rb") as f:
                self.assertNotIn(b"Exif", f.read(4096), p)

    @unittest.skipUnless(os.environ.get("TEST_GENERATE"), "set TEST_GENERATE=1, needs Chrome, poppler and Pillow")
    def test_generator_reproduces_the_reference(self):
        with tempfile.TemporaryDirectory() as t:
            repo = os.path.join(t, "repo")
            shutil.copytree(ROOT + "/generate", repo + "/benchmark/generate")
            shutil.copytree(ROOT + "/../claude/skills/excel-execution", repo + "/claude/skills/excel-execution")
            subprocess.run([sys.executable, repo + "/benchmark/generate/bauen.py", "k1", "k8"], check=True, capture_output=True)
            for e in ("k1", "k8"):
                with open("%s/benchmark/reference/%s.json" % (repo, e), encoding="utf-8") as f:
                    self.assertEqual(json.load(f), reference(e))
                self.assertEqual(sorted(os.listdir("%s/benchmark/exams/%s" % (repo, e))), sorted(os.listdir("%s/exams/%s" % (ROOT, e))))


if __name__ == "__main__":
    unittest.main()
