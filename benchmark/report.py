#!/usr/bin/env python3
"""Summary table and chart from results/results.json.

  python3 benchmark/report.py          print the table
  python3 benchmark/report.py --svg    also redraw assets/benchmark-light.svg and -dark.svg
"""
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
    rows = summary(load())
    print(table(rows))
    if "--svg" in sys.argv:
        for mode in INK:
            with open("%s/../assets/benchmark-%s.svg" % (HERE, mode), "w", encoding="utf-8") as f:
                f.write(chart(rows, mode))
