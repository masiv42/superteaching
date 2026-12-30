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


def fold(page, title):
    """What is under one line to click on."""
    return read(page).split("<summary><b>%s</b></summary>" % title)[1].split("</details>")[0]


def visible(page):
    """What a reader sees without a click, pictures and code left out."""
    text = re.sub(r"(?s)<details>.*?<summary>(.*?)</summary>.*?</details>", r"\1", read(page))
    return re.sub(r"(?s)```.*?```|<[^>]+>|\]\([^)]*\)", " ", text)


class Readme(unittest.TestCase):
    def test_claim_leads(self):
        for page, plan, lecture in (("README.md", "A study plan over all your exams, worked out again every day.", "Your exam wants the one from lecture 3."), ("README.de.md", "Ein Lernplan über alle deine Klausuren, jeden Tag neu gerechnet.", "Deine Klausur will die aus Vorlesung 3.")):
            self.assertIn(plan, read(page).split("</picture>")[0])
            self.assertIn(lecture, visible(page))
        self.assertNotRegex(read("README.md").lower(), r"(every|any) exam for you")
        self.assertNotRegex(read("README.de.md").lower(), r"jede klausur")

    def test_the_pages_stay_short(self):
        """They once had 2,700 words. Nobody reads that."""
        for page in ("README.md", "README.de.md"):
            self.assertLess(len(re.findall(r"[\w$][\w.,'’-]*", visible(page))), 720, page)
            self.assertLess(read(page).index("/plugin install superteaching"), read(page).index('<img src="assets/demo'), page)

    def test_what_it_does_not_do_is_said_without_a_click(self):
        for page, facts in (("README.md", ("doesn't get you more marks", "Nobody has measured", "$0.32 instead of $0.20", "Linux and Windows have only been tested automatically", "Excel and PowerPoint files are still read incompletely", "invented courses and few runs", "Answers can be wrong", "where AI is not allowed", "doesn't hide the use of AI", "written with Claude Code")),
                            ("README.de.md", ("mehr Punkte auf einem Aufgabenblatt bringt es also nicht", "hat noch niemand gemessen", "0,32 $ statt 0,20 $", "Linux und Windows sind bisher nur automatisch getestet", "Excel- und PowerPoint-Dateien noch unvollständig gelesen", "erfundenen Kursen und wenigen Läufen", "Antworten können falsch sein", "Prüfungen mit KI-Verbot", "verbirgt KI-Nutzung nicht", "mit Claude Code geschrieben"))):
            text = re.sub(r"\s+", " ", visible(page).replace("[", ""))
            text = re.sub(r" ([.,])", r"\1", text)
            for fact in facts:
                self.assertIn(fact, text, page)
            for number in re.findall(r"(?:0,|\$0\.)\d\d", " ".join(facts)):  # the two prices stand in the measured table
                self.assertIn(number, fold(page, "Measured, not promised: the numbers" if page == "README.md" else "Gemessen, nicht versprochen: die Zahlen"))

    def test_quotes_in_the_pictures_are_real(self):
        """A picture can't be read by a test, its description can. It says what the picture says."""
        plain = lambda text: re.sub(r"[>\s]+", " ", re.sub(r"[*`]", "", text)).lower()
        german, english = [re.findall(r'<img src="assets/(\w+)-light[^"]*" alt="([^"]+)"', read(p)) for p in ("README.de.md", "README.md")]
        self.assertEqual([n for n, _ in german], [n for n, _ in english][:len(german)])
        alt, foreign = dict(german), dict(english)
        self.assertIn("Aus dem Englischen übersetzt", alt["course"])
        self.assertIn("ranslated", foreign["today"])
        self.assertIn("ranslated", foreign["mistake"])
        with open(os.path.join(ROOT, "results/behaviour.json"), encoding="utf-8") as f:
            runs = [r for r in json.load(f)["runs"] if (r["case"], r["model"]) == ("two-exams-later", "sonnet")]
        count = lambda setup, check: (sum(r["checks"][check] for r in runs if r["setup"] == setup), sum(r["setup"] == setup for r in runs))
        wanted = [count(setup, check) for check in ("dates", "mistake", "still_fits", "done") for setup in ("plain", "plugin")]
        for text in (alt["compare"], foreign["compare"]):
            self.assertEqual([(int(a), int(b)) for a, b in re.findall(r"(\d+) (?:of|von) (\d+)", text)], wanted)
        folder = ROOT + "/runs/behaviour/plugin-sonnet/"
        if not os.path.isdir(folder):
            self.skipTest("the answers are not on this computer")
        with open(folder + "two-exams-later/2.json", encoding="utf-8") as f:
            friday = plain(json.load(f)["answers"][2])
        with open(folder + "example-question/4.json", encoding="utf-8") as f:
            variance = plain(json.load(f)["answers"][0])
        for name, quotes, answer in (("today", ("Heute rund 85 Minuten", "Bis Buchführung sind es noch 11 Tage, bis Statistik 1 noch 15."), friday), ("mistake", ("Buchungssätze und Gewinn, 15 Minuten.", "Letztes Mal hast du Soll und Haben vertauscht. Die Regel steht in kapitel-2.pdf, Seite 2."), friday)):
            for quote in quotes:
                self.assertIn(quote, alt[name])
                self.assertIn(plain(quote), answer)
        for quote in ("Your course always divides by n, even for samples.", "lecture-3.pdf, page 3"):
            self.assertIn(quote, foreign["course"])
            self.assertIn(plain(quote), variance)

    def test_pictures_come_in_light_and_dark(self):
        for page in ("README.md", "README.de.md"):
            pictures = re.findall(r"(?s)<picture>.*?</picture>", read(page))
            self.assertGreater(len(pictures), 5)
            for picture in pictures:
                self.assertRegex(picture, r'alt="[^"]{80,}"')
                light, dark = [sorted(re.findall(r'(?:src|srcset)="(assets/[^"]*%s[^"]*)"' % mode, picture)) for mode in ("light", "dark")]
                self.assertEqual([name.replace("light", "dark") for name in light], dark)
                for name in light + dark:
                    self.assertLess(os.path.getsize(os.path.join(REPO, name)), 400000, name)

    def test_the_story_is_still_told(self):
        self.assertIn("it didn't beat plain Claude Sonnet", read("README.md"))
        self.assertIn("Besser als Claude Sonnet allein war es nicht.", read("README.de.md"))

    def test_front_page_table_comes_from_the_data(self):
        with open(os.path.join(ROOT, "results/behaviour.json"), encoding="utf-8") as f:
            runs = json.load(f)["runs"]
        self.assertIn(report.front_table(runs, alone=True), read("README.md"))
        self.assertIn(report.front_table(runs, german=True, alone=True), read("README.de.md"))
        for table in (report.front_table(runs), report.unseen_table(runs)):
            self.assertIn(table, read("benchmark/README.md"))

        back = read("benchmark/README.md")
        self.assertIn("With all six sentences Claude passed %s here, the plugin %s." % (report.later_total(runs, "six", False), report.later_total(runs, "plugin", False).rsplit(" ", 1)[0]), back)
        self.assertIn(report.later_table(runs), read("benchmark/README.md"))

    def test_front_pages_compare_with_claude_alone_only(self):
        """The owner's decision. The comparison with a few sentences of instructions stays complete on the benchmark page."""
        for page in ("README.md", "README.de.md"):
            self.assertNotRegex(read(page), r"(?i)(four|six) sentences|(vier|sechs) Sätze")
        self.assertIn("### Four sentences instead of a plugin", read("benchmark/README.md"))

    def test_the_sentences_are_the_ones_that_were_measured(self):
        """Who copies them should get what the middle column shows."""
        import play
        for part in (play.SENTENCES, play.TWO_MORE):
            self.assertIn("```\n" + part + "```", read("benchmark/README.md"))
        for page in ("benchmark/README.md",):
            for part in ("look in the course files in this folder first", "name the file and page", "write every mistake with the date into mistakes.md at once", "read mistakes.md and the past papers first", "write both into plan.md", "read plan.md first, too"):
                self.assertIn(part, read(page))

    def test_nothing_is_left_to_fill_in(self):
        for page in ("README.md", "README.de.md", "benchmark/README.md", "CHANGELOG.md"):
            self.assertNotRegex(read(page), r"\{\{|\[\[|TODO")

    def test_quoted_answers_are_real(self):
        """Each quoted answer stands word for word in one single run. The answers themselves are only on the computer that measured."""
        plain = lambda text: re.sub(r"[*`>\s]+", " ", text).strip()
        for page, case, sides, nr in (("README.md", "example-question", ("plain", "plugin"), 2), ("README.de.md", "two-exams-later", ("plain", "plugin"), 1)):  # nr: which of the tables
            row = re.split(r"(?m)^\|%s\n" % (r"---\|" * len(sides)), fold(page, "What Claude answers with and without the plugin" if page == "README.md" else "Was Claude mit und ohne Plugin antwortet"))[nr].splitlines()[0].strip("| ").split(" | ")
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
                    rows = [plain(z) for z in fold(page, "Der Plan aus demselben Gespräch, gekürzt").split("|---|---|---|\n")[1].splitlines() if z.startswith("|")]
                    self.assertGreater(len(rows), 5)
                    self.assertTrue(any(all(z in a for z in rows) for a in found), [z for z in rows if z not in found[0]])

    def test_both_pages_begin_with_the_demo(self):
        """The front page was rewritten, and the demo was gone for three days. Nobody noticed, the file was still there."""
        for page, name in (("README.md", "assets/demo.gif"), ("README.de.md", "assets/demo.de.gif")):
            self.assertRegex(read(page).split("\n## ")[0], r'<img src="%s" alt="[^"]{150,500}" width="100%%">' % re.escape(name))
            with open(os.path.join(REPO, name), "rb") as f:
                self.assertEqual(f.read(6), b"GIF89a")
            self.assertLess(os.path.getsize(os.path.join(REPO, name)), 10 ** 6)

    def test_the_spare_days_are_what_the_answers_say(self):
        """3 in all four conversations with the plugin. On the benchmark page also what was left with the six sentences."""
        self.assertIn("3 spare days were left in all four conversations", read("README.md"))
        self.assertIn("had 0, 1 and 0 spare days left after the two lost days, the plugin's had 3 in all four", read("benchmark/README.md"))
        self.assertIn("blieben in allen vier Gesprächen 3 Tage Reserve", read("README.de.md"))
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
        numbers = lambda text: sorted(re.findall(r"\d+(?:[.,]\d+)? of \d+", text.replace(",", ".").replace(" von ", " of ")))
        measured = fold("README.md", "Measured, not promised: the numbers"), fold("README.de.md", "Gemessen, nicht versprochen: die Zahlen")
        self.assertGreater(len(numbers(measured[0])), 10)
        self.assertEqual(numbers(measured[0]), numbers(measured[1]))
        self.assertEqual(len(re.findall(r"^## ", english, re.M)), len(re.findall(r"^## ", german, re.M)))
        self.assertEqual(english.count("<details>"), german.count("<details>"))
        self.assertEqual(len(re.findall(r"^### ", english, re.M)), len(re.findall(r"^### ", german, re.M)))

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

    def test_links_on_the_page_work(self):
        """A link to a heading of the same page, or of the other language, leads to a heading that is there and not folded away."""
        anchor = lambda title: re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
        for page in ("README.md", "README.de.md"):
            for target, name in re.findall(r"\]\((README(?:\.de)?\.md)?#([^)]+)\)", read(page)):
                open_text = re.sub(r"(?s)<details>.*?</details>", "", read(target or page))
                self.assertIn(name, [anchor(t) for t in re.findall(r"^#+ (.+)$", open_text, re.M)], page)

    def test_links_work(self):
        for page in ("README.md", "README.de.md", "benchmark/README.md"):
            links = re.findall(r"\]\((?!https?:|#)([^)#]+)|(?:src|srcset)=\"(?!https?:)([^\"]+)\"", read(page))
            self.assertTrue(links, page)
            for link in (a or b for a, b in links):
                self.assertTrue(os.path.exists(os.path.join(REPO, os.path.dirname(page), link)), "%s: %s" % (page, link))


if __name__ == "__main__":
    unittest.main()
