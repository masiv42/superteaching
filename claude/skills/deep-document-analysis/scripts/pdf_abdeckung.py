#!/usr/bin/env python3
"""Liest ein PDF seitenweise und zeigt, welche Seiten wirklich Text liefern.

Seiten ohne brauchbaren Text (Scan, Bild, Diagramm, auch mit Fußzeile) werden als PNG gerendert,
damit Claude sie mit dem Read-Werkzeug ansehen kann.
Braucht pdfinfo, pdftotext, pdftoppm (poppler).
"""
import argparse, os, re, subprocess, sys, tempfile


def ocr(bilder):
    """Text je Bild mit Apple Vision. Das Programm wird einmal übersetzt und im Systemordner abgelegt."""
    prog = os.path.expanduser("~/.claude/auftragssystem/bin/ocr"); quelle = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ocr.swift")
    try:
        if not os.path.isfile(prog) or os.path.getmtime(prog) < os.path.getmtime(quelle):
            os.makedirs(os.path.dirname(prog), exist_ok=True); subprocess.run(["swiftc", "-O", quelle, "-o", prog], capture_output=True, timeout=170, check=True)
        r = subprocess.run([prog] + bilder, capture_output=True, text=True, timeout=120).stdout
    except (OSError, subprocess.SubprocessError): return {}
    return {t.split("\n", 1)[0].strip(): t.split("\n", 1)[-1].strip() for t in r.split("===== ")[1:]}


def main():
    p = argparse.ArgumentParser(); p.add_argument("pdf")
    p.add_argument("--ausgabe", help="Ordner für Text und Bilder, Standard: temporärer Ordner")
    p.add_argument("--mindestzeichen", type=int, default=40)
    p.add_argument("--max-bilder", type=int, default=20)
    p.add_argument("--passwort")
    a = p.parse_args()
    pw = ["-upw", a.passwort] if a.passwort else []
    try:
        r = subprocess.run(["pdfinfo"] + pw + [a.pdf], capture_output=True, text=True, errors="replace", timeout=30)
    except FileNotFoundError:
        print("poppler fehlt (pdfinfo). Ausweg: Read-Werkzeug mit pages=\"1-20\"."); return 2
    m = re.search(r"^Pages:\s+(\d+)", r.stdout, re.M)
    if not m:
        print("PDF nicht lesbar: " + (r.stderr.strip() or "unbekannter Fehler")); return 2
    seiten = int(m.group(1))
    aus = a.ausgabe or tempfile.mkdtemp(prefix="pdf-"); os.makedirs(aus, exist_ok=True)
    text = subprocess.run(["pdftotext", "-layout"] + pw + [a.pdf, "-"], capture_output=True, text=True, errors="replace", timeout=55).stdout.split("\f")
    text = (text + [""] * seiten)[:seiten]
    ziel = os.path.join(aus, "text.txt")
    with open(ziel, "w", encoding="utf-8") as f:
        for i, t in enumerate(text, 1):
            f.write("===== Seite %d =====\n%s\n" % (i, t.rstrip()))
    leer = [i for i, t in enumerate(text, 1) if len(re.sub(r"\s", "", t)) < a.mindestzeichen]
    # Scans mit Fußzeile oder Kopfzeile: wenig Text, aber ein großes Bild
    flaeche = {}
    liste = subprocess.run(["pdfimages", "-list"] + pw + [a.pdf], capture_output=True, text=True, errors="replace", timeout=55).stdout
    for z in liste.splitlines()[2:]:
        f = z.split()
        try: flaeche[int(f[0])] = flaeche.get(int(f[0]), 0) + int(f[3]) / float(f[12]) * int(f[4]) / float(f[13])
        except (ValueError, IndexError, ZeroDivisionError): pass
    gross = sorted(s for s, q in flaeche.items() if q > 25 and s <= seiten)  # Quadratzoll, A4 hat 97
    leer = sorted(set(leer) | {s for s in gross if len(re.sub(r"\s", "", text[s - 1])) < 300})
    bilder = []
    for i in leer[:a.max_bilder]:
        b = os.path.join(aus, "seite-%03d" % i)
        subprocess.run(["pdftoppm", "-r", "130", "-png", "-singlefile", "-f", str(i), "-l", str(i)] + pw + [a.pdf, b], capture_output=True, timeout=55)
        if os.path.isfile(b + ".png"): bilder.append(b + ".png")
    erkannt = ocr(bilder) if bilder else {}
    if erkannt:
        with open(ziel, "a", encoding="utf-8") as f:
            for b in bilder: f.write("===== %s, Texterkennung, am Bild prüfen =====\n%s\n" % (os.path.basename(b)[:-4].replace("seite-", "Seite ").replace(" 00", " ").replace(" 0", " "), erkannt.get(b, "")))
    print("Seiten: %d | mit Text: %d | ohne brauchbaren Text: %s" % (seiten, seiten - len(leer), leer or "keine"))
    rest = [s for s in gross if s not in leer]
    if rest: print("Text und großes Bild, bei Bedarf ansehen: %s" % rest)
    print("Text mit Seitenmarken: " + ziel)
    if bilder:
        print("Texterkennung ergänzt für %d Bilder. Zahlen und Formeln immer am Bild prüfen." % len(erkannt) if erkannt else "Texterkennung nicht verfügbar.")
        print("Diese Bilder mit Read ansehen:"); print("\n".join("  " + b for b in bilder))
    if len(leer) > a.max_bilder:
        print("Noch nicht gerendert: %s (--max-bilder erhöhen)" % leer[a.max_bilder:])
    return 0


if __name__ == "__main__":
    sys.exit(main())
