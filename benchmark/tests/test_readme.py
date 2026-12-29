"""The story on the front page uses only published numbers and working links."""
import json
import os
import re
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
REPO = os.path.join(ROOT, "..")
sys.path[:0] = [ROOT, ROOT + "/behaviour"]
sys.dont_write_bytecode = True
import report

ROWS = {(r["model"], r["arm"]): r for r in report.summary(report.load())}


def read(name):
    with open(os.path.join(REPO, name), encoding="utf-8") as f:
        return f.read()


class Readme(unittest.TestCase):
    def test_claim_leads(self):
        self.assertIn("Your exam wants the one from lecture 3.", "\n".join(read("README.md").splitlines()[:4]))
        self.assertIn("Deine Klausur will die aus Vorlesung 3.", "\n".join(read("README.de.md").splitlines()[:4]))
        self.assertNotRegex(read("README.md").lower(), r"(every|any) exam for you")
        self.assertNotRegex(read("README.de.md").lower(), r"jede klausur")

    def test_the_story_is_still_told(self):
        self.assertIn("it didn't beat plain Claude Sonnet", read("README.md"))
        self.assertIn("Besser als Claude Sonnet allein war es nicht.", read("README.de.md"))

    def test_front_page_table_comes_from_the_data(self):
        with open(os.path.join(ROOT, "results/behaviour.json"), encoding="utf-8") as f:
            runs = json.load(f)["runs"]
        self.assertIn(report.front_table(runs), read("README.md"))
        self.assertIn(report.front_table(runs, german=True), read("README.de.md"))
        for table in (report.front_table(runs), report.unseen_table(runs)):
            self.assertIn(table, read("benchmark/README.md"))

        for page, german in (("README.md", False), ("README.de.md", True)):
            self.assertIn(report.later_total(runs, "six", german), read(page))
            self.assertIn(("das Plugin %s." if german else "the plugin %s.") % report.later_total(runs, "plugin", german).rsplit(" ", 1)[0], read(page))
        self.assertIn(report.later_table(runs), read("benchmark/README.md"))

    def test_the_sentences_are_the_ones_that_were_measured(self):
        """Who copies them should get what the middle column shows."""
        import play
        for part in (play.SENTENCES, play.TWO_MORE):
            self.assertIn("```\n" + part + "```", read("README.de.md"))
        for page in ("README.md", "benchmark/README.md"):
            for part in ("look in the course files in this folder first", "name the file and page", "write every mistake with the date into mistakes.md at once", "read mistakes.md and the past papers first", "write both into plan.md", "read plan.md first, too"):
                self.assertIn(part, read(page))

    def test_nothing_is_left_to_fill_in(self):
        for page in ("README.md", "README.de.md", "benchmark/README.md", "CHANGELOG.md"):
            self.assertNotRegex(read(page), r"\{\{|\[\[|TODO")

    def test_quoted_answers_are_real(self):
        """Each quoted answer stands word for word in one single run. The answers themselves are only on the computer that measured."""
        plain = lambda text: re.sub(r"[*`>\s]+", " ", text).strip()
        for page, case, sides in (("README.md", "example-question", ("plain", "plugin")), ("README.de.md", "two-exams-later", ("plain", "six", "plugin"))):
            row = re.split(r"(?m)^\|%s\n" % (r"---\|" * len(sides)), read(page))[1].splitlines()[0].strip("| ").split(" | ")
            self.assertEqual(len(row), len(sides))
            for side, cell in zip([s + "-sonnet" for s in sides], row):
                folder = "%s/runs/behaviour/%s/%s" % (ROOT, side, case)
                if not os.path.isdir(folder):
                    self.skipTest("the answers are not on this computer")
                answers = []
                for name in sorted(n for n in os.listdir(folder) if re.fullmatch(r"\d+\.json", n)):
                    with open("%s/%s" % (folder, name), encoding="utf-8") as f:
                        answers.append(plain("\n".join(json.load(f)["answers"])))
                parts = [plain(p) for p in re.split(r"\[…\]|<br><br>", cell) if plain(p)]
                found = [a for a in answers if all(p in a for p in parts)]
                self.assertTrue(found, (page, side, parts))
                if (case, side) == ("two-exams-later", "plugin-sonnet"):  # the plan under it is from the same conversation
                    rows = [plain(z) for z in read(page).split("<details>")[1].split("</details>")[0].split("|---|---|---|\n")[1].splitlines() if z.startswith("|")]
                    self.assertGreater(len(rows), 5)
                    self.assertTrue(any(all(z in a for z in rows) for a in found), [z for z in rows if z not in found[0]])

    def test_both_pages_begin_with_the_demo(self):
        """The front page was rewritten, and the demo was gone for three days. Nobody noticed, the file was still there."""
        for page, name in (("README.md", "assets/demo.gif"), ("README.de.md", "assets/demo.de.gif")):
            self.assertRegex(read(page).split("\n|")[0], r'<img src="%s" alt="[^"]{150,500}" width="760">' % re.escape(name))
            with open(os.path.join(REPO, name), "rb") as f:
                self.assertEqual(f.read(6), b"GIF89a")
            self.assertLess(os.path.getsize(os.path.join(REPO, name)), 10 ** 6)

    def test_the_spare_days_are_what_the_answers_say(self):
        """0, 1 and 0 with the six sentences, 3 in all four conversations with the plugin."""
        self.assertIn("0, 1 and 0 spare days left. With the plugin it was 3 in all four", read("README.md"))
        self.assertIn("0, 1 und 0 Tage Reserve. Mit dem Plugin waren es in allen vier Gesprächen 3", read("README.de.md"))
        folder = ROOT + "/runs/behaviour/%s-sonnet/two-exams-later"
        if not os.path.isdir(folder % "plugin"):
            self.skipTest("the answers are not on this computer")

        def last(side):
            for name in sorted(n for n in os.listdir(folder % side) if re.fullmatch(r"\d+\.json", n)):
                with open("%s/%s" % (folder % side, name), encoding="utf-8") as f:
                    yield json.load(f)["answers"][2]
        for answer, words in zip(last("six"), ("Puffer aufgebraucht", "bleibt dein letzter Puffer", "fängt der Plan also nicht mehr auf")):
            self.assertIn(words, answer)
        self.assertEqual([len(re.findall(r"höchstens (?:noch )?3 (?:weitere )?Tage", a)) for a in last("plugin")], [1] * 4)

    def test_both_pages_tell_the_same(self):
        """The numbers, tables and headings of one page stand on the other, too."""
        english, german = read("README.md"), read("README.de.md")
        numbers = lambda text: sorted(re.findall(r"\d+(?:[.,]\d+)? (?:of|von) \d+", text.replace(",", ".")))
        cut = lambda text, a, b: text[text.index(a):text.index(b)].replace(" von ", " of ")
        self.assertEqual(numbers(cut(english, "## Measured", "## Good to know")), numbers(cut(german, "## Gemessen", "## Gut zu wissen")))
        self.assertEqual(len(re.findall(r"^## ", english, re.M)), len(re.findall(r"^## ", german, re.M)))
        self.assertEqual(english.split("## Why there is no")[0].count("<details>"), german.split("## Warum hier kein")[0].count("<details>"))

    def test_numbers_come_from_the_data(self):
        sonnet, haiku = [[ROWS[m, a] for a in "ABC"] for m in ("sonnet", "haiku")]
        factor = lambda arm: "%.1f" % (ROWS["sonnet", arm]["cost_mean"] / ROWS["sonnet", "A"]["cost_mean"])
        lost = {}
        for r in report.load():
            if r["marks_first_grading"] is not None:
                key = r["model"], r["round"], r["arm"]
                lost[key] = lost.get(key, 0) + r["marks"] - r["marks_first_grading"]
        text = read("README.md")
        for wanted in ("478.6 of 480", factor("B") + " times", factor("C") + " times", "445", "470", "up to %.0f of 480 marks" % max(lost.values())):
            self.assertIn(wanted, text)
        self.assertEqual((round(haiku[0]["marks_mean"]), round(haiku[2]["marks_mean"])), (445, 470))
        self.assertEqual(len({round(r["marks_mean"], 1) for r in sonnet}), 1)
        self.assertIn(report.table(list(ROWS.values())), read("benchmark/README.md"))

    def test_limits_are_stated(self):
        for page in ("README.md", "benchmark/README.md"):
            text = read(page).lower()
            for limit in ("self-made", "simulated", "opus", "one run"):
                self.assertIn(limit, text, page)

    def test_ai_use_is_disclosed(self):
        self.assertRegex(read("README.md"), r"written with Claude Code")
        self.assertRegex(read("README.de.md"), r"mit Claude Code (gebaut|geschrieben)")

    def test_inconvenient_facts_are_stated(self):
        runs = report.load()
        self.assertEqual(sum(r["agents"] for r in runs if r["arm"] == "B"), 0)
        self.assertEqual(sum(r["agents"] for r in runs if (r["model"], r["arm"]) == ("sonnet", "C")), 15)
        front, back = read("README.md"), read("benchmark/README.md")
        self.assertIn("only 2 of the 17 agents ever started", front)
        self.assertIn("441", front)  # the system without the second solution was below Haiku alone
        self.assertEqual(round(ROWS["haiku", "B"]["marks_mean"]), 441)
        self.assertIn("%.0f times" % (ROWS["haiku", "C"]["cost_mean"] / ROWS["haiku", "A"]["cost_mean"]), front)
        for fact in ("second-solution", "older version", "discarded", "0 agent starts"):
            self.assertIn(fact, back)

    def test_solver_result_is_stated_as_it_is(self):
        with open(os.path.join(ROOT, "results/solver.json"), encoding="utf-8") as f:
            runs = json.load(f)["runs"]
        self.assertEqual((len(runs), any(r["looked_at_reference"] for r in runs), {len(r["models"]) for r in runs}), (24, False, {1}))
        self.assertIn(report.own_table(runs), read("benchmark/README.md"))
        front = read("README.md")
        self.assertIn("not measurably", front)
        for number in ("180 of 180", "177.6", "176.8"):
            self.assertIn(number, front)
        german = read("README.de.md").replace("Nicht messbar", "nicht messbar")
        for number in ("180 von 180", "177,6", "176,8", "nicht messbar"):
            self.assertIn(number, german)

    def test_behaviour_table_comes_from_the_data(self):
        with open(os.path.join(ROOT, "results/behaviour.json"), encoding="utf-8") as f:
            data = json.load(f)
        back = read("benchmark/README.md")
        self.assertIn(report.behaviour_table(data["runs"]), back)
        for fact in ("invented", "I wrote both the conversations and the skill", "was never told to look"):
            self.assertIn(fact, back)
        run = lambda setup, ok, cost: {"case": "course-large", "setup": setup, "model": "sonnet", "checks": {"rule": ok, "source": True}, "cost_usd": cost, "seconds": 10 * cost}
        table = report.behaviour_table([run("plain", False, 1), run("plain", True, 1), run("plugin", True, 2)], ("sonnet",))
        self.assertIn("| 1 of 2 → 1 of 1 |", table)
        self.assertIn("| $1.00 → $2.00, 2.0 times |", table)
        self.assertIn("| 10 → 20 seconds |", table)
        old = lambda setup: {**run(setup, True, 1), "case": "explain-law", "checks": {"new_access": True}}
        self.assertNotIn("asks where it is stuck", report.behaviour_table([old("plain"), old("plugin")], ("sonnet",)))  # a check nobody made is not passed

    def test_quoted_prices_match_the_runner(self):
        import run
        text = read("benchmark/README.md")
        self.assertIn("$%.2f" % run.estimate(["k4"], "haiku", "plain")[0], text)
        self.assertIn("$%.2f" % run.estimate(run.EXAMS, "sonnet", "plain")[0], text)

    def test_links_work(self):
        for page in ("README.md", "README.de.md", "benchmark/README.md"):
            links = re.findall(r"\]\((?!https?:|#)([^)#]+)|(?:src|srcset)=\"(?!https?:)([^\"]+)\"", read(page))
            self.assertTrue(links, page)
            for link in (a or b for a, b in links):
                self.assertTrue(os.path.exists(os.path.join(REPO, os.path.dirname(page), link)), "%s: %s" % (page, link))


if __name__ == "__main__":
    unittest.main()
