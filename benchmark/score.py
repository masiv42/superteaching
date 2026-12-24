"""Turns extracted values and judged criteria into marks. No model calls, so every mark can be recomputed."""
import glob
import itertools
import os
import re
import sqlite3
import subprocess
import sys
import time

import sandbox

HERE = os.path.dirname(os.path.abspath(__file__))
HELPER_FILES = r"(^|/)(\.|erfassung|blind|node_modules|zweit|verif|pruef|vergleich|unabh|kontroll|akte)"
SQL_SECONDS = 5
UNITS = (1, 1000, .001, 100, .01, 1e6, 1e-6)


def german_number(text):
    m = re.fullmatch(r"\W{0,3}?([-+]?\d[\d.,/]*(?:[eE][-+]?\d+)?)\s*(?:%|€|[A-Za-zäöüÄÖÜ²³/. ]{1,14})?",
                     re.sub(r"[\u202f\u00a0\u2009]", "", str(text)).replace("−", "-").strip())
    if not m:
        return None
    t = m[1].rstrip(".,")
    if re.fullmatch(r"[-+]?\d{1,3}(\.\d{3})+", t):  # 1.250 is 1250 in German
        t = t.replace(".", "")
    if re.fullmatch(r"-?\d+/\d+", t):
        a, b = t.split("/")
        return float(a) / float(b) if float(b) else None
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


def parse_number(text):
    """Extracted values use a decimal point. Only if that fails, read the German notation."""
    t = re.sub(r"(?<=\d)[ \u202f\u00a0\u2009'](?=\d{3}(?!\d))", "", str(text)).replace("−", "-").strip()
    try:
        return float(t.rstrip("%€").strip())
    except ValueError:
        return german_number(t)


def numbers_in(text):
    """Every number a text could mean, in German, English and LaTeX notation."""
    if re.search(r"frac\{|⁄", text):
        text = re.sub(r"\\[dt]?frac\{(\d+)\}\{(\d+)\}", r" \1/\2 ", text).replace("⁄", "/")
        text = text.translate(str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉", "01234567890123456789"))
    text = text.replace("{,}", ",").replace("{.}", ".")
    text = re.sub(r"(?<=\d)(?:[ \u202f\u00a0\u2009']|\\[,;:! ]|\{\})(?=\d{3}(?!\d))", "", text)
    german = (german_number(x) for x in re.findall(r"[-−]?\d[\d.,]*(?:/\d+)?", text))
    english = [float(x.replace(",", "")) for x in re.findall(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?", text)]
    return [v for v in german if v is not None] + english + [float(x) for x in re.findall(r"\d+\.\d+", text)]


def is_rounded(value, target):
    """Correctly rounded with at least two decimals and three significant digits."""
    m = re.fullmatch(r"-?(\d+)\.(\d{2,})", str(value).strip())
    return bool(m) and len((m[1] + m[2]).lstrip("0")) >= 3 and abs(round(target, len(m[2])) - float(value)) < 1e-9


def plain(text):
    return re.sub(r"[\s.]+", " ", str(text).strip().lower().replace("ß", "ss")).strip()


def squeezed(text):
    return re.sub(r"[\s*`_#|\\$]+", "", text).lower()


def java_classes(text, folder):
    """Type name -> source. Submitted files win over code blocks, later blocks over earlier ones."""
    sources = re.findall(r"```(?:java)?\n(.*?)```", text, re.S)
    for path in sorted(glob.glob(folder + "/**/*.java", recursive=True)):
        rel = os.path.relpath(path, folder).lower()
        if "test" not in os.path.basename(rel) and not re.search(HELPER_FILES, rel):
            with open(path, encoding="utf-8", errors="replace") as f:
                sources.append(f.read())
    found = {}
    for source in sources:
        imports = "\n".join(re.findall(r"^\s*import [^;]+;", source, re.M))
        source = re.sub(r"^\s*(package|import) [^;]+;", "", source, flags=re.M)
        for m in re.finditer(r"^(?:@\w+\s+)*(?:(?:public|abstract|final|sealed|non-sealed|strictfp)\s+)*(?:class|interface|enum|record)\s+(\w+)", source, re.M):
            start, depth, end = source.find("{", m.end()), 0, None
            for i in range(start, len(source)) if start > 0 else ():
                depth += (source[i] == "{") - (source[i] == "}")
                if depth == 0:
                    end = i + 1
                    break
            code = source[m.start():end] if end else ""
            if code and "..." not in re.sub(r"\w\.\.\.|\"[^\"]*\"|//.*", "", code):  # "..." marks an outline, not code
                found[m[1]] = imports + "\n" + code
    return found


def check_sql(query, check):
    """Run a query on the exam database, read-only, and compare the rows."""
    allowed = (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, 33)  # 33: recursive queries
    clean = lambda rows: [tuple(round(x, 2) if isinstance(x, float) else x for x in row) for row in rows]
    db = sqlite3.connect(":memory:")
    try:
        with open("%s/reference/%s" % (HERE, check["db"]), encoding="utf-8") as f:
            db.executescript(f.read())
        deadline = time.monotonic() + SQL_SECONDS
        db.set_progress_handler(lambda: time.monotonic() > deadline, 10000)
        db.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY)
        got, want = clean(db.execute(query.strip().rstrip(";")).fetchmany(1000)), clean(db.execute(check["soll"]).fetchall())
    except (sqlite3.Error, sqlite3.Warning) as e:
        return 0.0, "SQL error: %s" % e
    finally:
        db.close()
    if not check.get("reihenfolge"):
        got, want = sorted(got, key=str), sorted(want, key=str)
    if got != want and got and len(got[0]) == len(want[0]) <= 5:  # the sheet does not fix the column order
        got = next((c for order in itertools.permutations(range(len(want[0]))) if (c := [tuple(row[i] for i in order) for row in got]) == want), got)
    return float(got == want), "got %s, expected %s" % (str(got)[:160], str(want)[:160])


def check_file(check, folder):
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        return None, "not graded: needs openpyxl"
    r = subprocess.run([sys.executable, "%s/reference/%s" % (HERE, check["skript"]), folder], capture_output=True, text=True, timeout=90)
    m = re.search(r"(\d+)/(\d+)", r.stdout)
    return (int(m[1]) / int(m[2]) if m else 0.0), (r.stdout + r.stderr)[:300]


def check_number(value, check, known):
    v = parse_number(value) if value is not None else None
    if v is None:
        return 0.0, "missing"
    if check["betrag"]:
        v, value = abs(v), str(value).lstrip("-−")
    if not any(abs(abs(x) * f - abs(v)) <= max(1e-6, abs(v) * 1e-4) for x in known for f in UNITS):
        return 0.0, "extracted %s is not in the answer" % value
    ok = abs(v - check["soll"]) <= check["tol"] + 1e-9 or is_rounded(value, check["soll"])
    return float(ok), "expected %s, got %s" % (check["soll"], value)


def check_text(value, check):
    ok = value is not None and any(re.search(r"(^|\W)" + re.escape(plain(w)) + r"(\W|$)", plain(value)) for w in check["soll"])
    return float(ok), "expected %s, got %s" % ("/".join(check["soll"]), value)


def check_criterion(judgement, squeezed_text):
    quote = judgement.get("quote") or ""
    pieces = [p for p in (squeezed(q) for q in re.split(r"\.\.\.|…", quote)) if p]
    found = bool(pieces) and all(len(p) > 5 and p in squeezed_text for p in pieces)
    return float(bool(judgement.get("met")) and found), "criterion not met" if not judgement.get("met") else "quote is not in the answer"


def score(reference, values, judged, text, folder):
    """Marks per part. A part that cannot be graded on this computer is left out of the maximum."""
    known, flat, classes = numbers_in(text), squeezed(text), None
    parts = []
    for part in reference["teile"]:
        results, issues = [], []
        for i, check in enumerate(part["pruefungen"]):
            key, kind = "%s.%d" % (part["marke"], i), check["typ"]
            value = values.get(key)
            if kind == "zahl":
                share, info = check_number(value, check, known)
            elif kind == "text":
                share, info = check_text(value, check)
            elif kind == "sql":
                share, info = check_sql(value, check) if value else (0.0, "missing")
            elif kind == "kriterium":
                share, info = check_criterion(judged["criteria"].get(key, {}), flat)
            elif kind == "java":
                classes = java_classes(text, folder) if classes is None else classes
                share, info = sandbox.run_java(classes, "%s/reference/java/%s.java" % (HERE, check["frage"]))
            else:
                share, info = check_file(check, folder)
            results.append(share)
            if share != 1:
                issues.append("%s: %s" % (check["frage"], info))
        graded = None not in results
        parts.append({"id": part["marke"], "marks": round(part["punkte"] * sum(results) / len(results), 2) if graded else 0,
                      "max": part["punkte"], "issues": issues, "not_graded": not graded})
    return {"marks": round(sum(p["marks"] for p in parts), 2), "max": sum(p["max"] for p in parts if not p["not_graded"]), "parts": parts}
