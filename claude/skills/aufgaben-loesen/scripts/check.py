#!/usr/bin/env python3
"""Check a written solution before it is called finished.

  check.py inventory.json solution.md [--claims claims.json]   every part answered? numbers recalculated?
  check.py inventory.json --parts 1a=5 1b=7                    correct or confirm the list of parts (points are optional: 1a)
  check.py inventory.json --correction 1a 3,9                  a corrected value that the answer to 1a has to use

claims.json: [{"part": "1a", "value": "1763.25", "expr": "240000*(0.039/12)/(1-(1+0.039/12)**-180)"}]
Each expression is calculated here and compared with the value, and the value has to appear in the answer to that part.
Write the expression from the task, not by copying the result. A part that cannot be solved needs a line "OPEN: reason".
"""
import argparse
import ast
import json
import math
import operator
import os
import re
import statistics
import sys

WORD = r"(?:Aufgabe|Aufg\.|Teilaufgabe|Teil|Frage|Übung|Task|Exercise|Problem|Question|Part|Case|Fall)\s*"
PLACEHOLDER = re.compile(r"\b(TODO|TBD|FIXME|XXX|Platzhalter|placeholder|lorem ipsum)\b|\[(?:…|\.\.\.|hier [^\]]*|insert [^\]]*)\]|^\W*(?:…|\.\.\.)\W*$", re.I | re.M)
OPEN = re.compile(r"^\W*(?:OPEN|OFFEN)\s*:[ \t]*(.*)", re.M)


def sections(text, ids):
    """Part id -> everything written under it. Understands headings, '1 a)', '**a)**' and table rows."""
    found, current, task = {}, None, None
    for line in text.splitlines():
        heading = bool(re.match(r"\s*(#|\*\*|\|)", line))
        clean = re.sub(r"^[\s#*_|>-]+", "", line)
        full = re.match(r"(?:%s)?(\d{1,2})\s*[.]?\s*\(?([a-z])\)?(?![\w])[\s*_:.)|–-]*(.*)" % WORD, clean, re.I)
        dotted = re.match(r"(?:%s)?(\d{1,2}\.\d{1,2})(?![\d,])[\s*_:.)|–-]*(.*)" % WORD, clean, re.I)
        sub = re.match(r"\(?([a-z])\)[\s*_:|–-]*(.*)", clean)
        main = re.match(r"(%s)?(\d{1,2})(?![\d,]|\.\d)([.):]?)[\s*_:|–-]*(.*)" % WORD, clean, re.I)
        if full and full[1] + full[2].lower() in ids:
            current, task, rest = full[1] + full[2].lower(), full[1], full[3]
        elif dotted and dotted[1] in ids:
            current, task, rest = dotted[1], dotted[1].split(".")[0], dotted[2]
        elif sub and task and task + sub[1] in ids:
            current, rest = task + sub[1], sub[2]
        elif main and (main[1] or heading or main[3]) and (main[2] in ids or main[1] or heading and not main[4].strip() or heading and any(re.match(main[2] + r"\D", i) for i in ids)):
            task, current, rest = main[2], main[2] if main[2] in ids else None, main[4]
        else:
            rest = line
        if current:
            found[current] = found.get(current, "") + rest + "\n"
    return found


def readings(token):
    """1.763,25 and 1,763.25 and 1763.25 are the same number. 1.250 can mean two."""
    t = re.sub(r"[\s\u00a0\u202f\u2009']", "", token).replace("−", "-").strip(".,")
    options = {t, t.replace(",", "") if re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?", t) else t, t.replace(".", "").replace(",", ".") if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", t) else t.replace(",", ".")}
    values = set()
    for o in options:
        try:
            values.add(float(o))
        except ValueError:
            pass
    return values


def numbers(text):
    text = text.replace("{,}", ",").replace("−", "-")
    return {v for token in re.findall(r"-?\d(?:[\d.,]|[ \u00a0\u202f\u2009'](?=\d{3}(?!\d)))*", text) for v in readings(token)}


def states(text, value):
    wanted = readings(value)
    if wanted:
        return any(abs(abs(a) - abs(b)) <= 1e-9 * max(1, abs(b)) for a in numbers(text) for b in wanted)
    return " ".join(value.lower().split()) in " ".join(text.lower().split())


class NotAllowed(Exception):
    pass


def power(a, b):
    if isinstance(a, int) and isinstance(b, int) and abs(a) > 1 and abs(b) * math.log2(abs(a)) > 5000:
        raise NotAllowed("number too large")
    return a ** b


def small(f):
    def g(*x):
        if any(abs(v) > 2000 for v in x):
            raise NotAllowed("number too large")
        return f(*x)
    return g


OPERATORS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: power}
NAMES = {"pi": math.pi, "e": math.e}
FUNCTIONS = {**{n: getattr(math, n) for n in "sqrt exp log log10 log2 sin cos tan asin acos atan radians degrees ceil floor".split()}, "factorial": small(math.factorial), "comb": small(math.comb),
             "abs": abs, "round": round, "min": min, "max": max, "sum": sum, "mean": statistics.mean, "stdev": statistics.stdev, "pstdev": statistics.pstdev, "phi": statistics.NormalDist().cdf}


def calculate(expression):
    """Arithmetic only. No names, attributes or calls apart from the lists above."""
    def value(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in OPERATORS:
            a, b = value(n.left), value(n.right)
            if isinstance(a, list) or isinstance(b, list):
                raise NotAllowed("lists only inside functions")
            return OPERATORS[type(n.op)](a, b)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            return -value(n.operand) if isinstance(n.op, ast.USub) else value(n.operand)
        if isinstance(n, (ast.List, ast.Tuple)):
            return [value(x) for x in n.elts]
        if isinstance(n, ast.Name) and n.id in NAMES:
            return NAMES[n.id]
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in FUNCTIONS and not n.keywords:
            return FUNCTIONS[n.func.id](*map(value, n.args))
        raise NotAllowed(ast.dump(n)[:60])
    if len(expression) > 3000:
        raise NotAllowed("too long")
    try:
        return float(value(ast.parse(expression.strip(), mode="eval").body))
    except (SyntaxError, RecursionError, MemoryError) as e:
        raise NotAllowed(type(e).__name__)


def check_claims(claims, found):
    problems, good = [], 0
    for c in claims:
        part, stated = str(c.get("part")), str(c.get("value"))
        options = readings(stated)
        if part not in found:
            problems.append("%s: a number is claimed, but there is no answer" % part)
            continue
        if not options:
            problems.append("%s: %r is not a number" % (part, stated))
            continue
        try:
            result = calculate(str(c.get("expr")))
        except NotAllowed as e:
            problems.append("%s: expression not allowed (%s). Only numbers, + - * / ** and the listed functions" % (part, e))
            continue
        except (ArithmeticError, ValueError, TypeError) as e:
            problems.append("%s: cannot calculate %s: %s" % (part, c.get("expr"), e))
            continue
        decimals = len(re.search(r"(?:[.,](\d*))?$", stated)[1] or "")
        close = lambda v: abs(v - result) <= float(c.get("tol") or .5 * 10 ** -decimals * 1.001)
        if not any(close(v) for v in options):
            problems.append("%s: the answer says %s, recalculated it is %.10g" % (part, stated, result))
        elif not states(found[part], stated):
            problems.append("%s: %s is not stated in the answer" % (part, stated))
        else:
            good += 1
    return problems, good


def main():
    for stream in (sys.stdout, sys.stderr):  # Windows would stop at the first sign its code page does not have
        stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("inventory")
    p.add_argument("solution", nargs="?")
    p.add_argument("--claims")
    p.add_argument("--parts", nargs="+", metavar="1a=5")
    p.add_argument("--correction", nargs=2, action="append", metavar=("PART", "VALUE"))
    a = p.parse_args()
    try:
        with open(a.inventory, encoding="utf-8") as f:
            inventory = json.load(f)
        solution = open(a.solution, encoding="utf-8").read() if a.solution else None
        claims = json.load(open(a.claims, encoding="utf-8")) if a.claims else []
        assert isinstance(claims, list) and all(isinstance(c, dict) for c in claims), "claims.json must be a list of objects"
    except (OSError, ValueError, AssertionError) as e:
        print("Cannot read the input: %s" % e, file=sys.stderr)
        return 2
    if a.parts or a.correction:
        if os.path.basename(a.inventory) != "inventory.json" or not isinstance(inventory, dict) or "parts" not in inventory:
            print("Only an inventory.json written by intake.py can be changed", file=sys.stderr)
            return 2
        if a.parts:
            inventory["parts"] = [{"id": x.partition("=")[0].strip().lower(), "points": max(readings(x.partition("=")[2]), default=None)} for x in a.parts]
            inventory["repeated"] = []
        for part, value in a.correction or ():
            inventory.setdefault("corrections", []).append({"part": part.lower(), "value": value})
        with open(a.inventory, "w", encoding="utf-8") as f:
            json.dump(inventory, f, ensure_ascii=False, indent=1)
        print("Saved. %d parts, %d corrections" % (len(inventory.get("parts", [])), len(inventory.get("corrections", []))))
        if solution is None:
            return 0
    if solution is None:
        p.error("which solution should be checked?")
    ids = [x["id"] for x in inventory.get("parts", [])]
    if not ids:
        print("The list of parts is empty, so nothing can be confirmed. Set it with --parts 1a=5 1b=7 ...")
        return 1
    found, problems, waiting = sections(solution, set(ids)), [], []
    for i in ids:
        text = found.get(i)
        if text is None:
            problems.append("%s: missing" % i)
            continue
        reason = OPEN.search(text)
        if reason and len(reason[1].strip()) >= 8:
            waiting.append("%s: %s" % (i, reason[1].strip()))
        elif reason:
            problems.append("%s: marked as open without a reason" % i)
        elif not re.search(r"\w", text):
            problems.append("%s: empty" % i)
        elif PLACEHOLDER.search(text):
            problems.append("%s: contains a placeholder: %s" % (i, PLACEHOLDER.search(text)[0].strip()))
    for r in inventory.get("repeated", []):
        problems.append("list of parts: task %s starts again in %s. Another sheet needs its own run of intake.py and check.py. If it is the same sheet, confirm the list with --parts" % (r["task"], r["file"]))
    for c in inventory.get("corrections", []):
        if not states(found.get(c["part"], ""), c["value"]):
            problems.append("%s: does not mention the corrected value %s" % (c["part"], c["value"]))
    wrong, good = check_claims(claims, found)
    problems += wrong
    failed = {x.split(":")[0] for x in problems}
    print("%d of %d parts answered%s, %d number%s recalculated" % (len([i for i in ids if i not in failed]) - len(waiting), len(ids), ", %d open with a reason" % len(waiting) if waiting else "", good, "" if good == 1 else "s"))
    for x in problems:
        print("FIX " + x)
    for x in waiting:
        print("OPEN " + x)
    print("NOT FINISHED" if problems else "COMPLETE" if not waiting else "COMPLETE EXCEPT FOR THE OPEN PARTS")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
