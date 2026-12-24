"""The published numbers: complete, consistent and free of private content."""
import json
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "../results/results.json"), encoding="utf-8") as f:
    DATA = json.load(f)
RUNS = DATA["runs"]


def total(model, rnd, arm, key="marks"):
    return round(sum(r[key] for r in RUNS if (r["model"], r["round"], r["arm"]) == (model, rnd, arm)), 1)


class Results(unittest.TestCase):
    def test_totals(self):
        for arm in "ABC":
            self.assertEqual(total("sonnet", 1, arm), 478.6)
        self.assertEqual(total("sonnet", 1, "A+advisor"), 480.0)
        self.assertEqual([[total("haiku", n, a) for a in "ABC"] for n in (1, 2, 3)],
                         [[430.6, 447.0, 472.7], [448.5, 419.6, 458.0], [456.0, 455.5, 478.0]])

    def test_first_grading_is_kept(self):
        self.assertEqual([[total("haiku", n, a, "marks_first_grading") for a in "ABC"] for n in (1, 2)],
                         [[384.6, 445.0, 407.6], [402.5, 352.9, 412.0]])

    def test_complete(self):
        self.assertEqual(len(RUNS), 104)
        self.assertEqual(len({(r["model"], r["round"], r["arm"], r["exam"]) for r in RUNS}), 104)

    def test_parts_add_up(self):
        for r in RUNS:
            self.assertAlmostEqual(sum(p["marks"] for p in r["parts"]), r["marks"], 1)
            self.assertEqual(sum(p["max"] for p in r["parts"]), r["max"])

    def test_only_numbers(self):
        self.assertEqual({k for r in RUNS for k in r}, {"model", "round", "arm", "exam", "marks", "marks_first_grading", "max",
                                                       "tokens", "cost_usd", "seconds", "agents", "parts"})
        self.assertEqual({k for r in RUNS for p in r["parts"] for k in p}, {"id", "marks", "max"})
        texts = {v for r in RUNS for v in r.values() if isinstance(v, str)}
        self.assertEqual(texts, {"sonnet", "haiku", "A", "B", "C", "A+advisor"} | {"k%d" % i for i in range(1, 9)})


if __name__ == "__main__":
    unittest.main()
