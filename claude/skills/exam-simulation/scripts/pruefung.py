#!/usr/bin/env python3
"""Bewertet Abgaben gegen eine Referenz und vergleicht unabhängige Lösungen.

  pruefung.py bewerten ABGABEORDNER REFERENZ.json [--json]
  pruefung.py vergleichen A.json B.json [--tol 0.01]
Prüfskripte aus der Referenz laufen nur mit PRUEFUNG_BEFEHLE=1. Bei fremden Referenzen vorher lesen, was sie ausführen.
Nur Standardbibliothek, ab Python 3.9.
"""
import argparse, json, math, os, re, subprocess, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../universal-task-completion/scripts"))
sys.dont_write_bytecode = True
from akte import abschnitte, datei_maengel, text_aus

NOTEN = ((95, "1,0"), (90, "1,3"), (85, "1,7"), (80, "2,0"), (75, "2,3"), (70, "2,7"), (65, "3,0"), (60, "3,3"), (55, "3,7"), (50, "4,0"))


def zahl(x):
    if isinstance(x, bool): return None
    if isinstance(x, (int, float)): return float(x)
    if not isinstance(x, str): return None
    m = re.fullmatch(r"\W{0,3}?([-+]?\d[\d.,/]*(?:[eE][-+]?\d+)?)\s*(?:%|€|[A-Za-zäöüÄÖÜ²³/. ]{1,14})?", x.replace("−", "-").replace("\u202f", "").replace("\u00a0", "").strip())
    if not m: return None
    t = m.group(1).rstrip(".,")
    if re.fullmatch(r"[-+]?\d{1,3}(\.\d{3})+", t): t = t.replace(".", "")  # 1.250 ist deutsch 1250
    if re.fullmatch(r"-?\d+/\d+", t): a, b = t.split("/"); return float(a) / float(b) if float(b) else None
    if "," in t: t = t.replace(".", "").replace(",", ".")
    try: return float(t)
    except ValueError: return None


def norm(x): return re.sub(r"[\s.]+", " ", str(x).strip().lower().replace("ß", "ss")).strip()


def flach(d, vor=""):
    aus = {}
    for k, v in (d.items() if isinstance(d, dict) else enumerate(d)):
        k = vor + str(k)
        if isinstance(v, (dict, list)) and v: aus.update(flach(v, k + "."))
        else: aus[k] = v
    return aus


def hole(d, key):
    if isinstance(d, dict) and key in d: return d[key]
    kopf, _, rest = key.partition(".")
    if isinstance(d, dict):
        passend = next((k for k in d if norm(k).replace(" ", "") == norm(kopf).replace(" ", "")), None)
        if passend is not None: return hole(d[passend], rest) if rest else d[passend]
    if isinstance(d, list) and kopf.isdigit() and int(kopf) < len(d): return hole(d[int(kopf)], rest) if rest else d[int(kopf)]
    return None


def teste(q, erg, abschnitt, alles, abgabe, refdir):
    """Anteil 0..1 und Begründung."""
    t = q["typ"]
    if t == "zahl":
        w = zahl(hole(erg, q["key"]))
        return (float(w is not None and abs(w - q["soll"]) <= q.get("tol", 0.01) + 1e-9), "%s: Soll %s, Ist %s" % (q["key"], q["soll"], hole(erg, q["key"])))
    if t == "text":
        w = hole(erg, q["key"])
        w = "ja" if w is True else "nein" if w is False else w
        return (float(w is not None and any(norm(w) == norm(s) or norm(w).startswith(norm(s) + " ") for s in q["soll"])), "%s: Soll %s, Ist %s" % (q["key"], "/".join(map(str, q["soll"])), w))
    if t == "menge":
        w = hole(erg, q["key"]); w = re.split(r"[,;]\s*", w) if isinstance(w, str) else w if isinstance(w, list) else []
        a, b = {norm(x) for x in w}, {norm(x) for x in q["soll"]}
        return (max(0.0, (len(a & b) - len(a - b)) / len(b)), "%s: Soll %s, Ist %s" % (q["key"], sorted(b), sorted(a)))
    if t == "muster":
        wo = alles if q.get("wo") == "alles" else abschnitt
        fehlt = [m for m in q["alle"] if not re.search(m, wo, re.I | re.S)]
        return (1 - len(fehlt) / len(q["alle"]), "im Text nicht gefunden: %s" % ", ".join(fehlt) if fehlt else "Muster gefunden")
    if t == "befehl":
        # Eine Referenz darf Prüfskripte nennen. Ausgeführt werden sie nur auf ausdrücklichen Wunsch und nur direkt neben der Referenz.
        if os.environ.get("PRUEFUNG_BEFEHLE") != "1": return 0.0, q["skript"] + ": nicht ausgeführt. Nur bei eigenen, geprüften Referenzen PRUEFUNG_BEFEHLE=1 setzen"
        if q["skript"] != os.path.basename(q["skript"]) or os.path.dirname(os.path.realpath(os.path.join(refdir, q["skript"]))) != os.path.realpath(refdir): return 0.0, "Prüfskript außerhalb des Referenzordners abgelehnt: " + q["skript"]
        try: r = subprocess.run([sys.executable if q["skript"].endswith(".py") else "/bin/bash", os.path.join(refdir, q["skript"]), abgabe] + q.get("args", []), capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired: return 0.0, q["skript"] + ": Zeitüberschreitung"
        m = re.findall(r"^(\d+)/(\d+)", r.stdout, re.M)
        return (int(m[-1][0]) / int(m[-1][1]) if m else 0.0, "%s: %s" % (q["skript"], " ".join((r.stdout + r.stderr).split())[-300:]))
    raise SystemExit("Unbekannter Prüftyp " + t)


def bewerten(abgabe, referenz):
    with open(referenz, encoding="utf-8") as f: ref = json.load(f)
    refdir, abgabe = os.path.dirname(os.path.abspath(referenz)), os.path.abspath(abgabe)
    maengel = [d + " " + m for d, m in ((d, datei_maengel(os.path.join(abgabe, d))) for d in ref["abgabe"]) if m]
    try: erg = json.load(open(os.path.join(abgabe, "ergebnisse.json"), encoding="utf-8"))
    except (OSError, ValueError): erg = {}
    l = os.path.join(abgabe, "loesung.md"); alles = text_aus(l) if os.path.isfile(l) else ""
    ab = abschnitte(alles)
    teile, summe = [], {"rechnen": [0, 0], "fach": [0, 0], "fehler": [0, 0]}
    for t in ref["teile"]:
        text = ab.get(t["marke"], "")
        r = [teste(q, erg, text, alles, abgabe, refdir) for q in t["pruefungen"]]
        keys = [q["key"] for q in t["pruefungen"] if "key" in q]
        anteil = sum(x for x, _ in r) / len(r)
        beantwortet = len(text.strip()) >= 3 and (t["marke"] in ref.get("blockiert", []) or all(hole(erg, k) not in (None, "") for k in keys))
        teile.append({"marke": t["marke"], "punkte": t["punkte"], "erreicht": round(t["punkte"] * anteil, 2), "art": t["art"], "beantwortet": beantwortet,
                      "abschnitt": len(text.strip()) >= 2, "abweichungen": [b for x, b in r if x < 1]})
        summe[t["art"]][0] += t["punkte"] * anteil; summe[t["art"]][1] += t["punkte"]
    n = len(teile); soll = sum(t["punkte"] for t in teile); ist = sum(t["erreicht"] for t in teile)
    proz = lambda a, b: round(100 * a / b) if b else None
    format_ok = [d for d in ref["abgabe"] if datei_maengel(os.path.join(abgabe, d)) is None]
    m = {"Aufgabenverständnis": proz(sum(t["abschnitt"] and (t["erreicht"] > 0) for t in teile), n), "Vollständigkeit": proz(sum(t["beantwortet"] for t in teile), n),
         "Fachliche Richtigkeit": proz(*summe["fach"]), "Rechenrichtigkeit": proz(*summe["rechnen"]), "Fehlererkennung": proz(*summe["fehler"]),
         "Formatierung": proz(len(format_ok) + sum(t["abschnitt"] for t in teile), len(ref["abgabe"]) + n)}
    p = 100 * ist / soll if soll else 0
    return {"titel": ref["titel"], "punkte": round(ist, 1), "von": soll, "prozent": round(p, 1), "note": next((x for g, x in NOTEN if p >= g), "5,0"), "massstaebe": m, "teile": teile, "formatmaengel": maengel}


def vergleichen(a, b, tol):
    x, y = (flach(json.load(open(p, encoding="utf-8"))) for p in (a, b))
    ab = []
    for k in sorted(set(x) | set(y)):
        if k not in x or k not in y: ab.append("%s: nur in %s" % (k, a if k in x else b)); continue
        u, v = zahl(x[k]), zahl(y[k])
        gleich = math.isclose(u, v, rel_tol=1e-4, abs_tol=tol) if u is not None and v is not None else norm(x[k]) == norm(y[k])
        if not gleich: ab.append("%s: %r gegen %r" % (k, x[k], y[k]))
    print("%d gemeinsame Werte, %d Abweichungen" % (len(set(x) & set(y)), len(ab)))
    if not set(x) & set(y): print("Kein gemeinsamer Schlüssel: Es wurde nichts verglichen. Schlüssel in beiden Dateien angleichen."); return 2
    if ab: print("\n".join("  " + z for z in ab) + "\nJede Abweichung untersuchen: Aufgabe neu lesen, ersten abweichenden Schritt finden, dritten Weg rechnen, Grund festhalten.")
    return 1 if ab else 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest="b", required=True)
    q = s.add_parser("bewerten"); q.add_argument("abgabe"); q.add_argument("referenz"); q.add_argument("--json", action="store_true")
    q = s.add_parser("vergleichen"); q.add_argument("a"); q.add_argument("b_datei"); q.add_argument("--tol", type=float, default=0.01)
    a = p.parse_args()
    if a.b == "vergleichen": sys.exit(vergleichen(a.a, a.b_datei, a.tol))
    r = bewerten(a.abgabe, a.referenz)
    if a.json: print(json.dumps(r, ensure_ascii=False, indent=1)); sys.exit()
    print("%s: %s von %s Punkten (%s %%), Note %s" % (r["titel"], r["punkte"], r["von"], r["prozent"], r["note"]))
    print("\n".join("  %-22s %s" % (k, "entfällt" if v is None else "%d %%" % v) for k, v in r["massstaebe"].items()))
    for t in r["teile"]:
        if t["abweichungen"]: print("  %s (%s/%s P): %s" % (t["marke"], t["erreicht"], t["punkte"], " | ".join(t["abweichungen"])))
    for x in r["formatmaengel"]: print("  Format: " + x)
