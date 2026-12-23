#!/usr/bin/env python3
"""Prüft eine Excel-Datei, ohne sie zu verändern.

Rechnet mit LibreOffice an einer Kopie neu, ohne LibreOffice mit mini_rechner.py.
Sucht Fehlerwerte, hart eingetragene Zahlen in Formelspalten und riskante Blattbezüge. Mit --original werden alle
geänderten Zellen aufgelistet. Exit 0 = sauber, 1 = Befunde, 2 = Prüfung nicht möglich.
"""
import argparse, os, re, shutil, subprocess, sys, tempfile
from collections import defaultdict

try:
    from openpyxl import load_workbook
    from openpyxl.utils import get_column_letter
except ImportError:
    print("openpyxl fehlt. Aufruf mit ~/.claude/venvs/auftragssystem/bin/python"); sys.exit(2)

FEHLER = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!", "Err:")


def formel(v):
    if hasattr(v, "text"):          # ArrayFormula
        v = v.text
    return v if isinstance(v, str) and v.startswith("=") else None


SOFFICE = "/Applications/LibreOffice.app/Contents/MacOS/soffice"


def neu_rechnen(datei, ordner):
    soffice = SOFFICE if os.path.exists(SOFFICE) else shutil.which("libreoffice")
    ziel = os.path.join(ordner, "neu"); os.makedirs(ziel)
    r = subprocess.run([soffice, "-env:UserInstallation=file://" + os.path.join(ordner, "profil"), "--headless",
                        "--convert-to", "xlsx:Calc MS Excel 2007 XML", "--outdir", ziel, datei],
                       capture_output=True, text=True, timeout=90)
    aus = os.path.join(ziel, os.path.splitext(os.path.basename(datei))[0] + ".xlsx")
    if not os.path.isfile(aus):
        raise RuntimeError("LibreOffice hat keine Datei erzeugt: " + (r.stderr or r.stdout)[-300:])
    return aus


def main():
    p = argparse.ArgumentParser(); p.add_argument("datei"); p.add_argument("--original")
    p.add_argument("--werte", help="Ergebniszellen ausgeben, z. B. \"Blatt1!B2,Blatt1!C5\"")
    a = p.parse_args()
    try:
        wb = load_workbook(a.datei)
    except Exception as e:
        print("Datei nicht lesbar: %s" % e); return 2
    befunde, formeln = [], 0
    namen = wb.sheetnames
    riskant = [n for n in namen if re.fullmatch(r"[A-Za-z]{1,3}\d+", n) or re.search(r"[^A-Za-z0-9_.ÄÖÜäöüß]", n) or n[:1].isdigit()]

    for ws in wb.worksheets:
        spalten = defaultdict(lambda: [0, []])
        for zeile in ws.iter_rows():
            for z in zeile:
                f = formel(z.value)
                if f:
                    formeln += 1; spalten[z.column][0] += 1
                    ohne_text = re.sub(r'"[^"]*"', "", f)
                    for n in riskant:
                        if re.search(r"(?<![\w'\]])" + re.escape(n) + "!", ohne_text):
                            befunde.append("%s!%s: Blattname %s ohne Anführungszeichen, richtig: '%s'!" % (ws.title, z.coordinate, n, n))
                elif isinstance(z.value, (int, float)) and not isinstance(z.value, bool):
                    spalten[z.column][1].append(z.coordinate)
        for sp, (anz, zahlen) in spalten.items():
            if anz >= 4 and 0 < len(zahlen) <= anz * 0.25:
                befunde.append("%s Spalte %s: feste Zahl zwischen %d Formeln: %s" % (ws.title, get_column_letter(sp), anz, ", ".join(zahlen[:8])))

    werte, ungeprueft = {}, []
    libre = os.path.exists(SOFFICE) or shutil.which("libreoffice")
    if libre:
        with tempfile.TemporaryDirectory() as t:
            try:
                neu = load_workbook(neu_rechnen(os.path.abspath(a.datei), t), data_only=True)
            except Exception as e:
                print("Neuberechnung nicht möglich: %s" % e); return 2
            for ws in neu.worksheets:
                for zeile in ws.iter_rows():
                    for z in zeile: werte[ws.title, z.coordinate] = z.value
    else:
        from mini_rechner import Rechner, ExcelFehler, NichtUnterstuetzt
        r = Rechner(wb)
        sys.setrecursionlimit(20000)
        for ws in wb.worksheets:
            for zeile in ws.iter_rows():
                for z in zeile:
                    try: werte[ws.title, z.coordinate] = r.zelle(ws.title, z.row, z.column)
                    except ExcelFehler as e: werte[ws.title, z.coordinate] = "#FEHLER " + str(e)
                    except NichtUnterstuetzt as e: ungeprueft.append("%s!%s (%s)" % (ws.title, z.coordinate, e))
                    except Exception as e: ungeprueft.append("%s!%s (Rechner: %s)" % (ws.title, z.coordinate, type(e).__name__))
    print("Neu berechnet mit " + ("LibreOffice" if libre else "eingebautem Formelrechner"))
    for (blatt, zelle), w in werte.items():
        if isinstance(w, str) and w.startswith(FEHLER + ("#FEHLER",)):
            befunde.append("%s!%s: Fehlerwert %s" % (blatt, zelle, w.replace("#FEHLER ", "")))
    if ungeprueft:
        befunde.append("%d Formeln nicht geprüft, Ergebnis selbst nachrechnen: %s" % (len(ungeprueft), ", ".join(ungeprueft[:10])))
    if a.werte:
        print("Neu berechnete Werte:")
        for ref in a.werte.split(","):
            blatt, _, zelle = ref.strip().rpartition("!")
            blatt = blatt.strip("'") or namen[0]
            print("  %s!%s = %r" % (blatt, zelle, werte.get((blatt, zelle), "LEER ODER NICHT GEPRÜFT")))

    # Gespeicherte Werte: openpyxl speichert Formeln ohne Ergebnis
    if formeln:
        cache = load_workbook(a.datei, data_only=True)
        leer = sum(1 for ws in wb.worksheets for r in ws.iter_rows() for z in r if formel(z.value) and cache[ws.title][z.coordinate].value is None)
        if leer:
            print("Hinweis: %d von %d Formeln haben kein gespeichertes Ergebnis. Excel und Numbers rechnen beim Öffnen, reine Vorschauen zeigen dort nichts." % (leer, formeln))

    if a.original:
        alt = load_workbook(a.original)
        for n in alt.sheetnames:
            if n not in namen:
                befunde.append("Blatt %s aus dem Original fehlt" % n)
        aend = []
        for ws in wb.worksheets:
            if ws.title not in alt.sheetnames:
                aend.append("neues Blatt: %s" % ws.title); continue
            w2 = alt[ws.title]
            for r in range(1, max(ws.max_row, w2.max_row) + 1):
                for c in range(1, max(ws.max_column, w2.max_column) + 1):
                    x, y = w2.cell(r, c).value, ws.cell(r, c).value
                    x, y = formel(x) or x, formel(y) or y
                    if x != y:
                        aend.append("%s!%s%d: %r -> %r" % (ws.title, get_column_letter(c), r, x, y))
                        if formel(x) and not formel(y):
                            befunde.append("%s!%s%d: Formel aus dem Original wurde überschrieben" % (ws.title, get_column_letter(c), r))
        print("Änderungen gegenüber dem Original: %d" % len(aend))
        for x in aend[:200]: print("  " + x)

    print("Blätter: %s | Formeln: %d | Befunde: %d" % (", ".join(namen), formeln, len(befunde)))
    for b in befunde[:100]: print("  - " + b)
    return 1 if befunde else 0


if __name__ == "__main__":
    sys.exit(main())
