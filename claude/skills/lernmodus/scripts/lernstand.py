#!/usr/bin/env python3
"""Lernstand je Fach und Wiederholungsplan.

  lernstand.py heute [--fach F]                     was heute zu wiederholen ist, höchstens acht Themen
  lernstand.py ergebnis FACH THEMA allein|hilfe|falsch [--notiz "erster Fehler"]
  lernstand.py uebersicht                           alle Fächer mit Tagen bis zur Klausur
  lernstand.py fach NAME JJJJ-MM-TT                 Klausurtermin eintragen oder ändern
  lernstand.py frei VON BIS                         lernfreie Tage

Datei: ~/Lernstand.json, änderbar mit der Umgebungsvariable LERNSTAND.
allein = ohne Hilfe richtig. Zählt einmal je Tag und nur, wenn der erste Versuch des Tages richtig war.
Ein Thema sitzt nach drei verschiedenen Tagen. Diese Regel und die Abstände sind aus der Forschung
abgeleitet, nicht als fertiger Plan geprüft.
"""
import argparse, datetime as dt, json, os, sys
DATEI = os.environ.get("LERNSTAND") or os.path.expanduser("~/Lernstand.json"); GRENZE = 8
TAG = dt.timedelta(1); lies = dt.date.fromisoformat
HEUTE = lies(os.environ["LERN_HEUTE"]) if os.environ.get("LERN_HEUTE") else dt.date.today()


def naechster(tage, klausur, frei):
    """Abstand wächst mit der Zeit bis zur Klausur: morgen, dann rund 10 %, dann rund 30 %, zuletzt kurz davor."""
    rest = (klausur - HEUTE).days
    if tage >= 3: ziel = klausur - 2 * TAG if rest > 2 else HEUTE + TAG
    else: ziel = HEUTE + dt.timedelta(1 if tage == 0 else max(1, round(rest * (.10 if tage == 1 else .30))))
    while str(ziel) in frei: ziel += TAG
    return str(max(HEUTE, min(ziel, klausur - TAG)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest="b", required=True)
    q = s.add_parser("heute"); q.add_argument("--fach"); s.add_parser("uebersicht")
    q = s.add_parser("ergebnis"); q.add_argument("fach"); q.add_argument("thema"); q.add_argument("wie", choices=["allein", "hilfe", "falsch"]); q.add_argument("--notiz")
    q = s.add_parser("fach"); q.add_argument("name"); q.add_argument("termin", type=lies); q = s.add_parser("frei"); q.add_argument("von", type=lies); q.add_argument("bis", type=lies)
    a = p.parse_args(); d = json.load(open(DATEI, encoding="utf-8")) if os.path.isfile(DATEI) else {"frei": [], "faecher": {}}; F = d["faecher"]; neu = True
    if a.b in ("ergebnis", "heute") and a.fach and a.fach not in F: sys.exit("Fach unbekannt: %s. Vorhanden: %s. Neu: lernstand.py fach NAME JJJJ-MM-TT" % (a.fach, ", ".join(F) or "keins"))
    if a.b == "fach": F.setdefault(a.name, {"themen": {}})["klausur"] = str(a.termin); print("%s: Klausur am %s" % (a.name, a.termin))
    elif a.b == "frei": d["frei"] = sorted(set(d["frei"]) | {str(a.von + TAG * i) for i in range((a.bis - a.von).days + 1)}); print("Frei:", len(d["frei"]), "Tage")
    elif a.b == "ergebnis":
        w = lambda x: {y.strip(",.:()").lower() for y in x.split() if len(y.strip(",.:()")) > 2 and y.lower() not in ("und", "mit", "der", "die", "das", "von")}
        nah = [k for k in F[a.fach]["themen"] if a.thema not in F[a.fach]["themen"] and w(k) & w(a.thema)]
        if nah: print("Neues Thema. Ähnlich vorhanden: %s. Meinst du dasselbe, nimm künftig den vorhandenen Namen." % "; ".join(nah))
        t = F[a.fach]["themen"].setdefault(a.thema, {"tage": 0, "verlauf": []}); erster = not any(v[0] == str(HEUTE) for v in t["verlauf"])
        if a.wie == "falsch": t["tage"] = max(0, t["tage"] - 1) if erster else t["tage"]
        elif a.wie == "allein" and erster: t["tage"] += 1
        sauber = all(v[1] == "allein" for v in t["verlauf"] if v[0] == str(HEUTE)) and a.wie == "allein"; t["verlauf"].append([str(HEUTE), a.wie])
        t["faellig"] = naechster(t["tage"] if sauber else 0, lies(F[a.fach]["klausur"]), d["frei"])
        if a.notiz: t["notiz"] = a.notiz
        print("%s: %s. An %d von 3 Tagen allein richtig. Nächstes Mal: %s" % (a.thema, a.wie, min(3, t["tage"]), t["faellig"]))
    else:
        neu = False; offen = {n: f for n, f in F.items() if lies(f["klausur"]) >= HEUTE}
        if a.b == "heute":
            l = sorted((f["klausur"], t["tage"], t["faellig"], n, k, t.get("notiz", "")) for n, f in offen.items() if not a.fach or n == a.fach for k, t in f["themen"].items() if t["faellig"] <= str(HEUTE))
            print("Heute wiederholen (%s):" % HEUTE if l else "Nichts fällig. Neues Thema aus dem Lernplan nehmen."); [print("  %s: %s | %d von 3 Tagen%s" % (n, k, min(3, g), " | zuletzt falsch: " + z if z else "")) for _, g, _, n, k, z in l[:GRENZE]]
            if len(l) > GRENZE: print("  … weitere %d auf die nächsten Tage verteilen" % (len(l) - GRENZE))
        for n, f in sorted(offen.items(), key=lambda x: x[1]["klausur"]) if a.b == "uebersicht" else []:
            t = f["themen"]; print("%s: Klausur %s, noch %d Tage. Sitzt: %d, wackelt: %d" % (n, f["klausur"], (lies(f["klausur"]) - HEUTE).days, sum(x["tage"] >= 3 for x in t.values()), sum(x["tage"] < 3 for x in t.values())))
    if neu:
        with open(DATEI + ".neu", "w", encoding="utf-8") as g: json.dump(d, g, ensure_ascii=False, indent=1)
        os.replace(DATEI + ".neu", DATEI)


if __name__ == "__main__": main()
