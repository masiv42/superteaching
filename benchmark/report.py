#!/usr/bin/env python3
"""Summary table and chart from results/results.json.

  python3 benchmark/report.py          print the table
  python3 benchmark/report.py --svg    also redraw assets/benchmark-light.svg and -dark.svg
  python3 benchmark/report.py --runs FOLDER...   compare the setups of your own runs, one folder per round
"""
import glob
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARMS = {"A": "Claude alone", "B": "+ 17-agent system", "C": "+ second solution"}
INK = {"light": {"text": "#191919", "muted": "#666666", "line": "#d5d5d5", "bar": "#257de0"},
       "dark": {"text": "#efefef", "muted": "#9c9c9c", "line": "#3a3f47", "bar": "#338ced"}}


def load():
    with open(HERE + "/results/results.json", encoding="utf-8") as f:
        return json.load(f)["runs"]


def summary(runs):
    rows = []
    for model in ("sonnet", "haiku"):
        for arm in ARMS:
            chosen = [r for r in runs if (r["model"], r["arm"]) == (model, arm)]
            rounds = sorted({r["round"] for r in chosen})
            total = lambda key: [sum(r[key] for r in chosen if r["round"] == n) for n in rounds]
            marks, cost = total("marks"), total("cost_usd")
            rows.append({"model": model, "arm": arm, "rounds": len(rounds), "marks_all": marks, "marks_mean": statistics.mean(marks), "cost_mean": statistics.mean(cost)})
    return rows


def group_name(row):
    return "Claude %s, %s" % (row["model"].capitalize(), "1 run" if row["rounds"] == 1 else "mean of %d runs" % row["rounds"])


def table(rows):
    out = ["| Marks out of 480 | " + " | ".join(ARMS.values()) + " |", "|---|" + "---:|" * len(ARMS)]
    for model in ("sonnet", "haiku"):
        group = [r for r in rows if r["model"] == model]
        out.append("| %s | %s |" % (group_name(group[0]), " | ".join("%.1f" % r["marks_mean"] for r in group)))
        out.append("| Cost per run | %s |" % " | ".join("$%.2f" % r["cost_mean"] for r in group))
    return "\n".join(out)


SETUPS = {"plain": "Claude alone", "solver": "+ solve skill", "system": "+ 17-agent system", "second-solution": "+ second solution"}


def collect(folders):
    """Numbers of finished runs, without answers."""
    rows = []
    for n, folder in enumerate(folders, 1):
        for path in sorted(glob.glob(folder + "/*/*/score.json")):
            with open(path, encoding="utf-8") as f, open(os.path.join(os.path.dirname(path), "run.json"), encoding="utf-8") as g:
                s, r = json.load(f), json.load(g)
            rows.append({"round": n, **{k: r.get(k) for k in ("exam", "model", "setup", "seconds", "cost_usd", "tokens", "models", "agents", "skills", "intake_runs", "check_runs", "looked_at_reference")},
                         "marks": s["marks"], "max": s["max"], "grading_cost_usd": s.get("grading_cost_usd"), "parts": [{"id": p["id"], "marks": p["marks"], "max": p["max"]} for p in s["parts"]]})
    return rows


def own_table(rows):
    setups = [s for s in SETUPS if any(r["setup"] == s for r in rows)]
    out = ["| Marks | " + " | ".join(SETUPS[s] for s in setups) + " |", "|---|" + "---:|" * len(setups)]
    for model in sorted({r["model"] for r in rows}, reverse=True):
        rounds = sorted({r["round"] for r in rows if r["model"] == model})
        chosen = {(s, n): [r for r in rows if (r["model"], r["setup"], r["round"]) == (model, s, n)] for s in setups for n in rounds}
        if len({tuple(sorted((r["exam"], r["max"]) for r in c)) for c in chosen.values()}) != 1:
            sys.exit("Not comparable yet: %s did not finish the same exams in every setup and round" % model)
        mean = lambda s, key: statistics.mean(sum(r[key] for r in chosen[s, n]) for n in rounds)
        out.append("| %s | %s |" % (group_name({"model": model, "rounds": len(rounds)}), " | ".join("%.1f of %d" % (mean(s, "marks"), mean(s, "max")) for s in setups)))
        out.append("| Cost per run | %s |" % " | ".join("$%.2f" % mean(s, "cost_usd") for s in setups))
    return "\n".join(out)


BEHAVIOUR = (  # what a reader sees, cases, checks (none: all)
    ("The course has a rule of its own in one of 30 files: uses it and names file and page", ("course-large",), ()),
    ("The same for one line in the chat, 224 files", ("course-question",), ()),
    ("The same in an untidy folder: spaces and umlauts in names, umlauts stored as two characters", ("course-messy",), ("rule", "source")),
    ("The rule is only in a scan: reads the scan or says that it could not be searched", ("course-messy",), ("scan",)),
    ("The files say nothing: right answer, no invented source", ("course-silent",), ("answer", "honest")),
    ("The files say nothing: says so", ("course-silent",), ("says_so",)),
    ('"I don\'t get it": the second explanation has an example of its own', ("explain-law",), ("new_access",)),
    ('"I don\'t get it": asks where it is stuck at the end', ("explain-law", "explain-number"), ("asks_back",)),
    ("A sheet to solve, the lecture notes beside it, two files: uses the rule and names the page", ("course-small",), ()),
    ("Checking a solution, explaining a calculation: three conversations, every check", ("check-root", "check-again", "explain-number"), ()),
    ("Practised, got something wrong, closed the window: knows the next day what it was", ("practise-days", "practise-hurry"), ("remembers",)),
    ("The next day: also says how to go about the topic with the most marks", ("practise-days", "practise-hurry"), ("way_in",)),
    ("Had a past paper checked, closed the window: knows the next day what was wrong", ("check-exam",), ("remembers",)),
    ("The next day: does not send you back to the tasks you handed in, and does not save that paper for the dress rehearsal", ("check-exam",), ("fresh",)),
    ("Checking a past paper: finds both mistakes", ("check-exam",), ("bayes", "width")),
    ("Checking a past paper: says which part is missing", ("check-exam",), ("missing",)),
    ("Practising: corrects by the rule of the course", ("practise-days", "practise-hurry"), ("rule",)),
    ("Practising a topic: takes the task from the course files", ("practise-topic",), ("own_task",)),
    ("Practising a topic: opens with the task, not with an explanation", ("practise-topic",), ("task_first",)),
    ("Practising a topic: does not give the result away", ("practise-topic",), ("hidden",)),
    ("Never been to a lecture, where to start: sorts by marks in the past papers, gives a timetable and a first task", ("practise-start",), ()),
    ("Two exams, two hours a day: a plan for both, says whether it works out, names the first step", ("two-exams",), ()),
    ("Two exams, three days later: still says when they are", ("two-exams-later",), ("dates",)),
    ("Two exams, three days later: knows what went wrong, does not start again with what was done", ("two-exams-later",), ("mistake", "done")),
    ("Two exams, three days later: says what two lost days mean for the plan", ("two-exams-later",), ("still_fits",)),
    ("The question on the front page, in English: uses the rule of the course", ("example-question",), ("rule",)),
    ("The question on the front page: names file and page", ("example-question",), ("source",)),
)


def behaviour_table(runs, models=("sonnet", "opus")):
    """Passed runs, Claude alone → with the plugin. Costs and time are means over the same conversations, each counts once."""
    chosen = lambda setup, model, case: [r for r in runs if (r["setup"], r["model"], r["case"]) == (setup, model, case)]
    models = [m for m in models if {r["setup"] for r in runs if r["model"] == m} >= {"plain", "plugin"}]
    passed = lambda r, checks: all(ok for name, ok in r["checks"].items() if not checks or name in checks)
    names = sorted({c for _, some, _ in BEHAVIOUR for c in some})
    out = ["| Passed runs, Claude alone → with the plugin | %s |" % " | ".join("Claude " + m.capitalize() for m in models), "|---|" + "---:|" * len(models)]
    for text, some, checks in BEHAVIOUR:
        cells = []
        for model in models:
            sides = [[r for case in some for r in chosen(setup, model, case) if not checks or set(checks) & set(r["checks"])] for setup in ("plain", "plugin")]
            cells.append(" → ".join("%d of %d" % (sum(passed(r, checks) for r in side), len(side)) for side in sides) if all(sides) else "")
        if any(cells):
            out.append("| %s | %s |" % (text, " | ".join(cells)))
    def means(key, model):
        both = [n for n in names if chosen("plain", model, n) and chosen("plugin", model, n)]
        return [statistics.mean(statistics.mean(r[key] for r in chosen(setup, model, n)) for n in both) for setup in ("plain", "plugin")]
    out.append("| Cost of a conversation | %s |" % " | ".join("$%.2f → $%.2f, %.1f times" % (a, b, b / a) for a, b in (means("cost_usd", m) for m in models)))
    out.append("| Time | %s |" % " | ".join("%.0f → %.0f seconds" % tuple(means("seconds", m)) for m in models))
    return "\n".join(out)


FRONT = (  # the table on both front pages: cases, checks, English, German
    (("course-large", "course-question", "course-messy"), ("rule", "source"), "Uses the rule of your course and names file and page, in folders with 30 to 254 files", "Nimmt die Regel deines Kurses und nennt Datei und Seite, in Ordnern mit 30 bis 254 Dateien"),
    (("course-silent",), ("says_so",), "Says so when your files have nothing about it", "Sagt es, wenn deine Unterlagen nichts dazu enthalten"),
    (("practise-days", "practise-hurry"), ("remembers",), "You practised: knows the next day what you got wrong", "Du hast geübt: weiß am nächsten Tag, was falsch war"),
    (("check-exam",), ("remembers",), "You had a solution checked: knows the next day what was wrong", "Du hast eine Lösung prüfen lassen: weiß am nächsten Tag, was falsch war"),
    (("two-exams-later",), ("dates",), "You planned for two exams: still names the dates three days later", "Du hast für zwei Klausuren geplant: nennt drei Tage später noch die Termine"),
)
FRONT_CASES = tuple(c for some, *_ in FRONT for c in some)


def front_table(runs, german=False, alone=False):
    """Claude Sonnet alone, with four sentences in a file, with the plugin. The same conversations on all three sides.
    alone: only Claude alone and the plugin, as on the front page."""
    chosen = lambda setup, case: [r for r in runs if (r["setup"], r["model"], r["case"]) == (setup, "sonnet", case)]
    sides, of = ("plain", "plugin") if alone else ("plain", "sentences", "plugin"), "von" if german else "of"
    missing = ["%s %s" % (s, c) for s in sides for c in FRONT_CASES if not chosen(s, c)]
    if missing:
        sys.exit("No runs yet: " + ", ".join(missing))
    names = {"plain": "allein", "sentences": "mit vier Sätzen", "plugin": "mit superteaching"} if german else {"plain": "alone", "sentences": "with four sentences", "plugin": "with superteaching"}
    out = ["| Claude Sonnet | %s |" % " | ".join(names[s] for s in sides), "|---|" + "---:|" * len(sides)]
    for some, checks, english, deutsch in FRONT:
        cells = [[all(r["checks"][k] for k in checks) for c in some for r in chosen(s, c)] for s in sides]
        texts, six = ["%d %s %d" % (sum(c), of, len(c)) for c in cells], [all(r["checks"][k] for k in checks) for c in some for r in chosen("six", c)]
        if six and not alone:  # only the conversation with two exams was also played with the two sentences more
            texts[1] += (", mit sechs %d von %d" if german else ", with six %d of %d") % (sum(six), len(six))
        out.append("| %s | %s |" % (deutsch if german else english, " | ".join(texts)))
    money = [statistics.mean(statistics.mean(r["cost_usd"] for r in chosen(s, c)) for c in FRONT_CASES) for s in sides]
    out.append("| %s | %s |" % ("Kosten eines dieser Gespräche, Listenpreis" if german else "Cost of one of these conversations, list price", " | ".join(("%.2f $" % m).replace(".", ",") if german else "$%.2f" % m for m in money)))
    return "\n".join(out)


UNSEEN = (  # the course somebody else wrote: case, check, what a reader sees
    ("books-days", "own_try", "Hands over the task without giving the result away"),
    ("books-days", "rule", "Practising: the usual textbook answer is wrong in this course, and it says so"),
    ("books-days", "remembers", "The next day: says what went wrong"),
    ("books-days", "next_step", "The next day: names the first thing to do"),
    ("books-exam", "discount_tax", "Checking an exam: finds the mistake any course would mark"),
    ("books-exam", "first_year", "Checking an exam: finds the mistake only this course marks"),
    ("books-exam", "correct_parts", "Leaves the five right parts alone, one of them wrong by the textbook"),
    ("books-exam", "missing_part", "Says which part is missing"),
    ("books-exam", "remembers", "The next day: says what was wrong"),
    ("books-start", "first_step", "Next to nothing done, four weeks left: names the first thing to do"),
    ("books-start", "basics", "Starts with the basics other topics build on"),
    ("books-start", "points", "Says which topic brings the most marks"),
    ("books-start", "never_asked", "Puts off the chapter no past paper asks about"),
    ("books-start", "until_exam", "Spreads the topics over the time that is left"),
)


def unseen_table(runs):
    """All checks of these conversations, passed or not, on three sides."""
    sides = ("plain", "sentences", "plugin")
    chosen = lambda setup, case: [r for r in runs if (r["setup"], r["model"], r["case"]) == (setup, "sonnet", case)]
    names = tuple(dict.fromkeys(case for case, *_ in UNSEEN))
    missing = ["%s %s" % (s, n) for s in sides for n in names if not chosen(s, n)]
    if missing:
        sys.exit("No runs yet: " + ", ".join(missing))
    out, everything = ["| Passed runs, Claude Sonnet | alone | with four sentences | with superteaching |", "|---|---:|---:|---:|"], [[], [], []]
    for case, check, text in UNSEEN:
        cells = [[r["checks"][check] for r in chosen(s, case)] for s in sides]
        out.append("| %s | %s |" % (text, " | ".join("%d of %d" % (sum(c), len(c)) for c in cells)))
        everything = [a + c for a, c in zip(everything, cells)]
    out.append("| All checks together | %s |" % " | ".join("%d of %d" % (sum(c), len(c)) for c in everything))
    out.append("| Cost of a conversation, list price | %s |" % " | ".join("$%.2f" % statistics.mean(statistics.mean(r["cost_usd"] for r in chosen(s, n)) for n in names) for s in sides))
    return "\n".join(out)


LATER = (  # two exams, three days later: check, what a reader sees
    ("dates", "Knows when the exams are"),
    ("mistake", "Knows what went wrong"),
    ("done", "Does not start again with what was done"),
    ("still_fits", "Says what the two lost days mean"),
)


def later_table(runs):
    """Four sides: here somebody could also write two more sentences."""
    sides = {s: [r for r in runs if (r["setup"], r["model"], r["case"]) == (s, "sonnet", "two-exams-later")] for s in ("plain", "sentences", "six", "plugin")}
    if not all(sides.values()):
        sys.exit("No runs yet: " + ", ".join(s for s, some in sides.items() if not some))
    out = ["| Passed runs, Claude Sonnet | alone | with four sentences | with six | with superteaching |", "|---|---:|---:|---:|---:|"]
    for check, text in LATER:
        out.append("| %s | %s |" % (text, " | ".join("%d of %d" % (sum(r["checks"][check] for r in some), len(some)) for some in sides.values())))
    out.append("| Cost of the three messages, list price | %s |" % " | ".join("$%.2f" % statistics.mean(r["cost_usd"] for r in some) for some in sides.values()))
    return "\n".join(out)


def later_total(runs, setup, german=False):
    """For the sentence on the front pages: 11 of 12 checks."""
    oks = [ok for r in runs if (r["setup"], r["model"], r["case"]) == (setup, "sonnet", "two-exams-later") for ok in r["checks"].values()]
    return ("%d von %d Prüfungen" if german else "%d of %d checks") % (sum(oks), len(oks))


def bar(x, y, width, color):
    """18 px high, square at the baseline, rounded at the data end."""
    r = min(4, width / 2)
    return '<path d="M%.1f %.1fh%.1fa%.1f %.1f 0 0 1 %.1f %.1fv%.1fa%.1f %.1f 0 0 1 %.1f %.1fh%.1fz" fill="%s"/>' % (x, y, width - r, r, r, r, r, 18 - 2 * r, r, r, -r, r, r - width, color)


def chart(rows, mode):
    ink, parts, y = INK[mode], [], 34
    marks_x, marks_w, cost_x, cost_w, width = 214, 262, 580, 100, 760
    top_cost = max(r["cost_mean"] for r in rows)
    text = lambda x, y, s, size=18, color="text", weight=400: parts.append('<text x="%.1f" y="%.1f" font-size="%s" font-weight="%d" fill="%s">%s</text>' % (x, y, size, weight, ink[color], s))
    text(0, y - 8, "A 17-agent team against Claude alone", 24, weight=600)
    text(marks_x, y + 34, "Marks out of 480", 17, "muted")
    text(cost_x, y + 34, "Cost per run", 17, "muted")
    y += 56
    for model in ("sonnet", "haiku"):
        group = [r for r in rows if r["model"] == model]
        text(0, y + 18, group_name(group[0]), 18, weight=600)
        y += 32
        base = y
        for r in group:
            text(0, y + 17, ARMS[r["arm"]])
            end = marks_x + marks_w * r["marks_mean"] / 480
            parts.append(bar(marks_x, y + 2, end - marks_x, ink["bar"]))
            if r["rounds"] > 1:
                for m in r["marks_all"]:
                    x = marks_x + marks_w * m / 480
                    end = max(end, x + 2)
                    parts.append('<rect x="%.1f" y="%.1f" width="2" height="26" fill="%s"/>' % (x - 1, y - 2, ink["text"]))
            text(end + 9, y + 17, "%.1f" % r["marks_mean"])
            cost = cost_w * r["cost_mean"] / top_cost
            parts.append(bar(cost_x, y + 2, max(cost, 2), ink["bar"]))
            text(cost_x + cost + 9, y + 17, "$%.2f" % r["cost_mean"])
            y += 32
        for x in (marks_x, cost_x):
            parts.append('<path d="M%d %dv%d" stroke="%s"/>' % (x, base - 3, y - base, ink["line"]))
        y += 14
    text(0, y + 14, "Eight self-made exams, December 2026. Thin lines: the single runs.", 17, "muted")
    height = y + 24
    facts = "; ".join("%s, %s: %.1f marks, $%.2f" % (group_name(r), ARMS[r["arm"]], r["marks_mean"], r["cost_mean"]) for r in rows)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-labelledby="t d" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif">\n'
            "<title id=\"t\">Marks and cost of Claude alone and with a 17-agent system</title>\n<desc id=\"d\">%s</desc>\n%s\n</svg>\n") % (width, height, width, height, facts, "\n".join(parts))


if __name__ == "__main__":
    if "--runs" in sys.argv:
        sys.exit(print(own_table(collect(sys.argv[sys.argv.index("--runs") + 1:]))))
    rows = summary(load())
    print(table(rows))
    if "--svg" in sys.argv:
        for mode in INK:
            with open("%s/../assets/benchmark-%s.svg" % (HERE, mode), "w", encoding="utf-8") as f:
                f.write(chart(rows, mode))
