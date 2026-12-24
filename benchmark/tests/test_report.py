"""Table and chart show the published numbers and nothing else."""
import os
import re
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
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

    def test_table(self):
        out = subprocess.run([sys.executable, ROOT + "/report.py"], capture_output=True, text=True, check=True).stdout
        self.assertIn("| Claude Sonnet, 1 run | 478.6 | 478.6 | 478.6 |", out)
        self.assertIn("| Claude Haiku, mean of 3 runs | 445.0 | 440.7 | 469.6 |", out)


if __name__ == "__main__":
    unittest.main()
