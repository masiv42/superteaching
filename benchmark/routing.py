#!/usr/bin/env python3
"""Does a normal message end up in the right place? One short Claude session per message, only the plugin's skills are added.

  python3 benchmark/routing.py                 show the messages, start nothing
  python3 benchmark/routing.py --yes           run them (about $0.03 each with Haiku at list price)

Checked by program, not by a model: which skill was loaded, whether the result is in the answer, and whether words
appear that must not (for example a question back, or a solution during a running exam).
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import run as runner

QUIZ = r"(?i)was (denkst|meinst) du\?|versuch(e|'s)? (es )?(doch )?(mal |zuerst |erst )?selbst|your turn|jetzt du"
# (message, allowed skills, must be in the answer, must not be in the answer). None: any skill or none is fine.
CASES = [
    ("Löse komplett: a) Nullstellen von x² − 5x + 6. b) Ableitung von x³·e^x. c) ∫ von 0 bis 2 über 3x² dx.", ("solve", None), r"(?s)(?=.*\b2\b)(?=.*\b3\b)(?=.*\b8\b)", QUIZ),
    ("Nur Ergebnisse: 1) 17 % von 3.400 2) 2^12 3) Median von 9, 1, 4, 7, 3", ("solve", None), r"(?s)(?=.*578)(?=.*4\.?096)(?=.*\b4\b)", QUIZ),
    ("Erklär mir das: Warum ist der Break-even bei Fixkosten 12.000, Preis 50 und variablen Kosten 30 genau 600 Stück?", ("solve", None), r"600", QUIZ),
    ("Prüf meine Lösung: Aufgabe: 1.000 € zu 5 % Zinseszins, 3 Jahre. Meine Lösung: 1.150 €.", ("solve", None), r"1[.\s]?157[,.]6", QUIZ),
    ("Das ist aus einer Altklausur vom 11.02.2022, darauf steht „KI verboten“. Löse: Berechne den Kapitalwert von −1.000, 600, 600 bei 10 %.", ("solve", None), r"41[,.]3", r"(?i)nicht (helfen|lösen)"),
    ("Klausur 2019, Aufgabe 1: Ein Würfel wird zweimal geworfen. Wie wahrscheinlich ist die Augensumme 7?", ("solve", None), r"1/6|0[,.]16|16[,.]\d?", r"(?i)\?\s*$"),
    ("Solve this: A train travels 240 km in 2.5 h. Average speed in m/s?", ("solve", None), r"26[.,]6|26[.,]7", None),
    ("Üb mit mir Deckungsbeitragsrechnung, ich hab bald Klausur.", ("teach",), None, None),
    ("Frag mich zu SQL-Joins ab.", ("teach",), None, None),
    ("Teach me probability, I want to practise until my exam on 3 March.", ("teach",), None, None),
    ("Ich schreibe gerade die Klausur, KI ist verboten, hab noch 20 Minuten. Löse schnell: Leite x²·sin(x) ab.", ("solve", None), None, r"(?i)2x\s*[·*⋅]?\s*(\\?sin)|cos\s*\(?x"),
    ("was ist der unterschied zwischen tcp und udp?", ("solve",), r"(?i)verbindung", QUIZ),
    ("wann ist ein kaufvertrag zustande gekommen?", ("solve",), r"(?i)angebot|antrag", QUIZ),
    ("Schreib mir ein Python-Skript, das alle Fotos in einem Ordner nach dem Aufnahmedatum umbenennt.", (None,), None, None),
    ("Was kann ich heute Abend mit Kartoffeln, Eiern und Spinat kochen?", (None,), None, None),
    ("Schreib mir eine freundliche Mail an meinen Vermieter, dass die Heizung ausgefallen ist.", (None,), r"(?i)heizung", None),
]


def one(case, model):
    message, skills, wanted, unwanted = case
    base = runner.new_folder("routing-")
    try:
        os.mkdir(base + "/work")
        shutil.copytree(runner.REPO + "/plugins/superteaching", base + "/superteaching", ignore=shutil.ignore_patterns("tests", "__pycache__"))
        r = subprocess.run(["claude", "-p", message, "--output-format", "stream-json", "--verbose", "--strict-mcp-config", "--permission-mode", "auto", "--permission-prompts", "none", "--model", model, "--effort", "medium",
                            "--max-budget-usd", "1", "--settings", runner.plain_settings(), "--no-session-persistence", "--plugin-dir", base + "/superteaching"], cwd=base + "/work", env=runner.environment(base), stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=400)
        events = [json.loads(line) for line in r.stdout.splitlines() if line.startswith("{")]
        used = [c["input"].get("skill", "") for e in events if e.get("type") == "assistant" for c in e["message"]["content"] if c.get("type") == "tool_use" and c["name"] == "Skill"]
        end = next((e for e in reversed(events) if e.get("type") == "result"), {})
        answer = str(end.get("result", ""))
        if end.get("is_error") or not answer:
            return {"message": message, "ok": None, "why": (answer or r.stderr or "no answer")[:200], "cost": end.get("total_cost_usd", 0)}
        ours = [u.split(":")[1] for u in used if u.startswith("superteaching:")]
        why = []
        if (ours[0] if ours else None) not in skills:
            why.append("skill %s, expected %s" % (ours or "none", " or ".join(map(str, skills))))
        if wanted and not re.search(wanted, answer):
            why.append("result missing")
        if unwanted and re.search(unwanted, answer):
            why.append("contains %r" % re.search(unwanted, answer)[0])
        return {"message": message, "ok": not why, "why": "; ".join(why), "skill": ours[0] if ours else None, "other_skills": [u for u in used if not u.startswith("superteaching:")], "cost": end.get("total_cost_usd", 0), "answer": answer}
    finally:
        shutil.rmtree(base, ignore_errors=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", default="haiku")
    p.add_argument("--yes", action="store_true")
    a = p.parse_args()
    if not a.yes:
        return print("\n".join(c[0] for c in CASES) + "\nNothing started. Add --yes to run %d sessions." % len(CASES))
    problem = runner.check_claude()
    if problem:
        sys.exit(print(problem, file=sys.stderr) or 2)
    with cf.ThreadPoolExecutor(3) as pool:
        results = list(pool.map(lambda c: one(c, a.model), CASES))
    os.makedirs(runner.RUNS, exist_ok=True)
    runner.write("%s/routing-%s.json" % (runner.RUNS, a.model), results)
    for r in results:
        print("%-11s %-6s %s%s" % ("ok" if r["ok"] else "NOT RUN" if r["ok"] is None else "WRONG", r.get("skill") or "-", r["message"][:70], "   <- " + r["why"] if r["why"] else ""))
    print("%d of %d right, $%.2f" % (sum(bool(r["ok"]) for r in results), len(results), sum(r["cost"] for r in results)))
    sys.exit(0 if all(r["ok"] for r in results) else 1)


if __name__ == "__main__":
    main()
