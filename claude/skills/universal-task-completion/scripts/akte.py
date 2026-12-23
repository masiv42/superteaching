#!/usr/bin/env python3
"""Auftragsakte: wörtlicher Auftrag, nummerierte Aufgaben, Status, Prüfungen, Gate.

Eine Akte pro Sitzung. Nur Standardbibliothek, lauffähig ab Python 3.9.
Der Auftrag wird aus dem Sitzungsprotokoll übernommen, damit niemand ihn
umformuliert. Klappt das nicht: --text oder --text-datei angeben.
"""
import argparse, fcntl, glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time, zipfile

BASIS = os.environ.get("AUFTRAGSSYSTEM_HOME") or os.path.expanduser("~/.claude/auftragssystem")
AKTEN = os.path.join(BASIS, "akten")
PROJEKTE = os.path.expanduser("~/.claude/projects")
AUFBEWAHRUNG_TAGE = 30
STATUS = ("NOT_STARTED", "ANALYZING", "IN_PROGRESS", "ANSWER_GENERATED", "UNDER_REVIEW", "CORRECTION_REQUIRED", "COMPLETED", "BLOCKED")
FERTIG = ("COMPLETED", "BLOCKED")
MAX_KORREKTUREN = 5
ARTEN = ("nutzer", "information", "technik", "berechtigung", "grenze", "limit")
ALT = {"offen": "NOT_STARTED", "erledigt": "COMPLETED", "wartet": "BLOCKED", "entfaellt": "BLOCKED"}  # Akten der ersten Version


def pfad(sitzung):
    if not re.fullmatch(r"[A-Za-z0-9_-]{4,80}", sitzung or ""):
        sys.exit("Keine gültige Sitzungs-ID. --sitzung ID angeben.")
    return os.path.join(AKTEN, sitzung + ".json")


def angleichen(akte):
    for x in akte["punkte"]:
        if x["status"] in ALT:
            if x["status"] == "wartet": x["art"] = "nutzer"
            elif x["status"] == "entfaellt": x["art"] = "technik"
            elif x["status"] == "erledigt":
                x.setdefault("antwort", {"ort": "siehe Beleg", "nr": 1})
                x.setdefault("pruefungen", [{"ergebnis": "ok", "von": "selbst", "beleg": x.get("beleg", ""), "antwort": 1}])
            x["status"] = ALT[x["status"]]
        x.setdefault("korrekturen", 0); x.setdefault("pruefungen", [])
    return akte


def laden(sitzung):
    try:
        with open(pfad(sitzung), encoding="utf-8") as f:
            akte = json.load(f)
    except FileNotFoundError:
        sys.exit("Für diese Sitzung gibt es keine Akte. Zuerst: akte.py neu")
    return angleichen(akte)


def speichern(sitzung, akte):
    os.makedirs(AKTEN, exist_ok=True)
    ziel = pfad(sitzung)
    tmp = ziel + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(akte, f, ensure_ascii=False, indent=1)
    os.chmod(tmp, 0o600)
    os.replace(tmp, ziel)


def auftrag_aus_protokoll(sitzung):
    """Letzte echte Nutzernachricht dieser Sitzung, sonst None."""
    treffer = glob.glob(os.path.join(PROJEKTE, "*", glob.escape(sitzung) + ".jsonl"))
    if not treffer:
        return None
    letzter = None
    with open(treffer[0], encoding="utf-8", errors="replace") as f:
        for zeile in f:
            if '"user"' not in zeile:
                continue
            try:
                d = json.loads(zeile)
            except ValueError:
                continue
            if d.get("type") != "user" or d.get("isMeta") or d.get("isSidechain"):
                continue
            if d.get("isCompactSummary"):
                continue
            if (d.get("origin") or {}).get("kind", "human") != "human":
                continue
            inhalt = (d.get("message") or {}).get("content")
            if isinstance(inhalt, list):
                if any(x.get("type") == "tool_result" for x in inhalt):
                    continue
                inhalt = "\n".join(x.get("text", "") for x in inhalt if x.get("type") == "text")
            if not isinstance(inhalt, str):
                continue
            text = re.sub(r"<system-reminder>.*?</system-reminder>", "", inhalt, flags=re.S).strip()
            if text and not text.startswith(("[Request interrupted", "<local-command", "<task-notification")):
                letzter = text
    return letzter


def aufraeumen():
    grenze = time.time() - AUFBEWAHRUNG_TAGE * 86400
    for f in glob.glob(os.path.join(AKTEN, "*.json")) + glob.glob(os.path.join(AKTEN, "*.gemeldet")):
        try:
            if os.path.getmtime(f) < grenze:
                os.remove(f)
        except OSError:
            pass


def ist_kind(x):
    return "." in x["id"]


def kinder(akte, i):
    return [x for x in akte["punkte"] if x["id"].startswith(i + ".")]


def blaetter(akte):
    """Punkte, die selbst bearbeitet werden: Teilaufgaben und Aufgaben ohne Teilaufgaben."""
    return [x for x in akte["punkte"] if not kinder(akte, x["id"])]


def eltern_nachziehen(akte):
    for x in akte["punkte"]:
        k = [y["status"] for y in kinder(akte, x["id"])]
        if not k: continue
        if all(y == "COMPLETED" for y in k): x["status"] = "COMPLETED"
        elif all(y in FERTIG for y in k): x["status"] = "BLOCKED"
        elif "CORRECTION_REQUIRED" in k: x["status"] = "CORRECTION_REQUIRED"
        elif all(y == "NOT_STARTED" for y in k): x["status"] = "NOT_STARTED"
        else: x["status"] = "IN_PROGRESS"


def darstellen(akte, max_auftrag=None, belege=True):
    text = akte["auftrag"]
    if max_auftrag and len(text) > max_auftrag:
        text = text[:max_auftrag] + "\n[… gekürzt, vollständig in der Aktendatei, Feld \"auftrag\"]"
    z = ["AUFTRAGSAKTE (%s)" % akte["status"], "Auftrag im Wortlaut:", "<<<", text, ">>>", "Anforderungen:"]
    for x in akte["punkte"]:
        t = "%s- %s [%s] %s" % ("  " if ist_kind(x) else "", x["id"], x["status"], x["text"] if belege else x["text"][:160])
        if x.get("korrekturen"): t += " | Korrektur %d/%d" % (x["korrekturen"], MAX_KORREKTUREN)
        if belege:
            if x.get("antwort"): t += " | Antwort: " + x["antwort"]["ort"]
            if x.get("pruefungen"): t += " | Prüfung %s (%s): %s" % (x["pruefungen"][-1]["ergebnis"], x["pruefungen"][-1]["von"], x["pruefungen"][-1]["beleg"])
        if x["status"] == "BLOCKED" and x.get("grund"): t += " | Blockiert (%s): %s" % (x.get("art", "?"), x["grund"])
        z.append(t)
    if not akte["punkte"]:
        z.append("- noch keine erfasst")
    for art, t in akte.get("notizen", []) if belege else []:
        z.append("%s: %s" % ("Entscheidung" if art == "entscheidung" else "Geringer Befund", t))
    if akte["dateien"]:
        z.append("Ergebnisdateien:")
        for d in akte["dateien"]:
            z.append("- %s (%s)" % (d, "%d Bytes" % os.path.getsize(d) if os.path.isfile(d) else "FEHLT"))
    return "\n".join(z)


# ---------- Aufgabenblatt ----------

def text_aus(datei):
    e = os.path.splitext(datei)[1].lower()
    if e == ".pdf":
        r = subprocess.run(["pdftotext", "-layout", datei, "-"], capture_output=True, text=True, errors="replace", timeout=50)
        if r.returncode: raise OSError("PDF nicht lesbar")
        return r.stdout
    if e in (".docx", ".doc", ".rtf", ".odt", ".html", ".htm"):
        return subprocess.run(["textutil", "-noload", "-nostore", "-convert", "txt", "-stdout", datei], capture_output=True, text=True, errors="replace", timeout=50).stdout
    if e in (".xlsx", ".xlsm", ".pptx"):
        with zipfile.ZipFile(datei) as f:
            roh = "\n".join(f.read(n).decode("utf-8", "replace") for n in f.namelist() if re.search(r"sharedStrings|worksheets/sheet|slides/slide", n))
        return re.sub(r"<[^>]+>", "\n", roh)
    with open(datei, encoding="utf-8", errors="replace") as f:
        return f.read()


def blatt_lesen(text):
    """([(marke, text)], warnungen). Bewusst einfach, das Original bleibt maßgeblich. Unsicheres wird gemeldet, nicht verschluckt."""
    gefunden, warn, haupt, im_code = [], [], None, False
    wort = r"(?:Aufgabe|Frage|Task|Teilaufgabe|Problem|Question|Exercise)"
    nur_nummern = not re.search(r"^\W*" + wort + r"\s+\d+", text, re.M | re.I)
    kopf = re.compile(r"^\W*(?P<n>\d+)[.)]\s+(?P<b>)(?P<t>\S.*)" if nur_nummern else r"^\W*" + wort + r"\s+(?P<n>\d+)(?P<b>[a-z](?![a-zäöüß])|\s+\(?[a-z](?=\)))?[\s:.)*–—-]*(?P<t>.*)", re.I)
    marken = lambda: [g[0] for g in gefunden]
    for zeile in text.splitlines():
        if zeile.strip().startswith("```"): im_code = not im_code; continue
        if im_code: continue
        m = kopf.match(zeile)
        if m:
            n, bu, t = int(m.group("n")), (m.group("b") or "").lower().strip(" ("), m.group("t").strip(" *#")[:160]
            letzte = int(haupt) if haupt else 0
            if n < letzte or (n == letzte and not bu):
                warn.append("Nummer %d taucht noch einmal auf: „%s“" % (n, zeile.strip()[:60])); continue
            if n > letzte + 1: warn.append("Nummer %d folgt auf %d" % (n, letzte))
            haupt = str(n)
            if haupt not in marken(): gefunden.append((haupt, "Aufgabe " + haupt if bu or not t else t))
            if bu and haupt + bu not in marken(): gefunden.append((haupt + bu, t or "Teil " + bu))
            continue
        m = re.match(r"^\s*(?:[-*]\s+)?\W{0,3}\(?([a-z])\)\W{0,3}\s*(\S.*)", zeile)
        if m and haupt:
            marke = haupt + m.group(1)
            if marke in marken(): warn.append("Teilaufgabe %s taucht noch einmal auf: „%s“" % (marke, zeile.strip()[:60])); continue
            davor = [x for x in marken() if re.fullmatch(haupt + "[a-z]", x)]
            if ord(m.group(1)) != ord(davor[-1][-1] if davor else "`") + 1: warn.append("Vor %s fehlt eine Teilaufgabe" % marke)
            gefunden.append((marke, m.group(2).strip(" *")[:160]))
    return gefunden, warn


def aufgaben_finden(text):
    return blatt_lesen(text)[0]


def abschnitte(text):
    """Marke -> Inhalt einer Lösungsdatei. Erkennt '## 1a', '## Aufgabe 1 a)', '### a)' unter '## Aufgabe 1', '**1a)**'.
    Überschriften zählen nicht als Inhalt. Code, Fettdruck im Text und tiefere Zwischenüberschriften sind keine Marken."""
    aus, haupt, marke, ebene, im_code = {}, None, None, 0, False
    for zeile in text.splitlines():
        t = zeile.strip()
        if t.startswith("```"): im_code = not im_code
        raute = 0 if im_code else len(t) - len(t.lstrip("#")); fett = not im_code and bool(re.match(r"^\*\*[^*]+\*\*:?$", t))
        if raute or fett:
            k = t.strip("#* :")
            m = re.match(r"(?P<w>(?:(?:Aufgabe|Teilaufgabe|Frage|Lösung|Teil)\s*(?:zu\s+)?)*)(?P<n>\d{1,2})(?!\d|[.,]\d)\s*[.)]?\s*(?:\(?(?P<b>[a-z])\)?(?![\wäöüß]))?", k, re.I)
            n = re.match(r"(?:Teilaufgabe\s+)?\(?([a-z])[).:](?!\w)", k)
            if m and not m.group("b") and not m.group("w") and (fett or (marke and raute > ebene)): m = None  # „### 1. Ansatz“, „**12 Stück**“
            if m and fett and k[m.end():].strip(" :).–-") and not m.group("w"): m = None
            if m or (n and haupt):
                if m: haupt = m.group("n"); marke = haupt + (m.group("b") or "").lower()
                else: marke = haupt + n.group(1)
                if raute: ebene = raute
                aus.setdefault(marke, ""); continue
        if marke: aus[marke] += zeile + "\n"
    return aus


# ---------- Prüfungsregeln und Blindprüfung ----------

ARTEN_PRUEFUNG = {"uebung": "uebung", "probeklausur": "uebung", "altklausur": "uebung", "abgeschlossen": "abgeschlossen", "take-home": "laufend", "laufend": "laufend"}
NUR_BLATT = re.compile(r"klausur|prüfung|pruefung|exam|test|bearbeitungszeit|dauer|minuten|stunden|punkte|hilfsmittel|matrikel\w*|name|keine?|nicht|erlaubt|verboten|zugelassen|ki|steht|auf|dem|deckblatt|blatt|im|in|der|die|das|ist|es|von|ein|eine|einer|und|mit|ab|ausgabe|seite|zeit|text", re.I)


def nur_schluesselwoerter(t):
    """Wahr, wenn das Anzeichen nur aus Wörtern besteht, die auch auf jeder alten Klausur stehen."""
    return len([w for w in re.findall(r"[A-Za-zÄÖÜäöüß]{2,}", t) if not NUR_BLATT.fullmatch(w)]) < 2


def regel_sperre(akte):
    """Grund, warum in einer Prüfung keine Antworten eingetragen werden dürfen, sonst None."""
    if not akte.get("pruefung"): return None
    r = akte.get("regeln")
    if not r: return "Prüfungsbedingungen fehlen. Zuerst: akte.py regeln --art uebung|probeklausur|altklausur|abgeschlossen|take-home|laufend [--ki … --anzeichen …] --quelle \"Fundstelle oder Angabe des Nutzers\""
    if r["lage"] in ("abgeschlossen", "uebung"): return None
    if r["ki"] == "verboten": return "Laufende Prüfung, KI-Nutzung nicht erlaubt: keine Lösungen, Teillösungen oder Lösungswege zu diesen Aufgaben. Möglich sind allgemeine Arbeitshinweise ohne Bezug zum Inhalt (Zeiteinteilung, Reihenfolge) und die vollständige Nachbereitung nach der Abgabe."
    if r["ki"] == "unbekannt": return "Laufende Prüfung mit unbekannten Bedingungen: Aufgaben erfassen, dann eine Frage: Ist KI erlaubt, und wofür? Bis dahin keine Lösungen."
    return None


# ---------- Completion Gate ----------

LUECKE = re.compile(r"\bTODO\b|\bTBD\b|\bFIXME\b|[Ll]orem ipsum|[\[<{]Platzhalter|[Hh]ier einfügen|NotImplementedError|\bXXX+\b")


def datei_maengel(d):
    if not os.path.exists(d): return "fehlt"
    if os.path.isdir(d): return None if os.listdir(d) else "Ordner ist leer"
    if os.path.getsize(d) == 0: return "ist leer"
    e = os.path.splitext(d)[1].lower()
    try:
        if e in (".docx", ".xlsx", ".xlsm", ".pptx", ".zip"):
            with zipfile.ZipFile(d) as f:
                if f.testzip(): return "ist beschädigt"
        if e == ".pdf" and subprocess.run(["pdftotext", d, "-"], capture_output=True, timeout=50).returncode: return "ist beschädigt oder kein PDF"
        if e == ".json": json.load(open(d, encoding="utf-8"))
        if e == ".py": compile(open(d, encoding="utf-8").read(), d, "exec")
        if e in (".png", ".jpg", ".jpeg", ".gif", ".zip", ".class", ".jar"): return None
        m = LUECKE.search(text_aus(d))
        if m: return "enthält noch „%s“" % m.group(0)
    except (zipfile.BadZipFile, ValueError, SyntaxError) as x:
        return "ist fehlerhaft: %s" % str(x)[:100]
    except (OSError, subprocess.SubprocessError):
        return None
    return None


def fingerabdruck(x):
    """Stand der Antwort bei der Prüfung: der Abschnitt der Teilaufgabe, sonst die ganze Datei. None, wenn es keine Datei ist."""
    d = (x.get("antwort") or {}).get("ort", "").split("#")[0].strip()
    if not os.path.isabs(d) or not os.path.isfile(d): return None
    with open(d, "rb") as f: roh = f.read()
    if x.get("marke") and d.lower().endswith((".md", ".txt")): roh = abschnitte(roh.decode("utf-8", "replace")).get(x["marke"].split(":")[-1], "").strip().encode()
    return hashlib.sha256(roh).hexdigest()[:16]


def veraltet(x):
    p = (x.get("pruefungen") or [{}])[-1]
    return bool(p.get("stand")) and p["stand"] != fingerabdruck(x)


def letzte_pruefung_gilt(x):
    p = x.get("pruefungen") or []
    return bool(p) and p[-1]["ergebnis"] == "ok" and p[-1].get("antwort") == (x.get("antwort") or {}).get("nr")


def gate(akte):
    """Acht Prüfungen. Ergebnis: BESTANDEN, TEILWEISE (nur Blockiertes übrig) oder NICHT BESTANDEN."""
    b, z = blaetter(akte), []
    marken = {x.get("marke") for x in akte["punkte"]}
    fehlt = []
    for blatt in akte.get("blaetter", []):
        try: fehlt += [m for m, _ in aufgaben_finden(text_aus(blatt["datei"])) if blatt["kuerzel"] + m not in marken]
        except (OSError, subprocess.SubprocessError, zipfile.BadZipFile): fehlt.append("Blatt nicht lesbar: " + blatt["datei"])
        if blatt.get("warnungen"): fehlt.append("Nummerierung des Blatts unklar, mit dem Original vergleichen (blatt DATEI --geprueft): " + "; ".join(blatt["warnungen"][:4]))
        if blatt.get("ohne_text"): fehlt.append("Seite %s ohne Text noch nicht angesehen (blatt DATEI --geprueft)" % ", ".join(map(str, blatt["ohne_text"])))
    ohne = [m for m in fehlt if not re.fullmatch(r"\d+[a-z]", m)]; sub = [m for m in fehlt if m not in ohne]
    ids = lambda f: [x["id"] for x in b if f(x)]
    def pruefe(name, maengel): z.append((name, maengel))
    pruefe("Alle Aufgaben erfasst", (["keine Aufgabe erfasst"] if not b else []) + (["Nachtrag des Nutzers ohne neue Punkte (punkte anlegen oder ergaenzen --nichts-neues)"] if akte.get("nachtrag_offen") else []) + ohne)
    pruefe("Alle Unteraufgaben erfasst", sub)
    pruefe("Keine unbeantwortete Frage", ids(lambda x: x["status"] != "BLOCKED" and (x["status"] in ("NOT_STARTED", "ANALYZING", "IN_PROGRESS") or not x.get("antwort"))))
    orte = [x["antwort"]["ort"].split("#")[0].strip() for x in b if x.get("antwort") and x["status"] != "BLOCKED"]
    dateien = list(dict.fromkeys(akte["dateien"] + [os.path.abspath(o) for o in orte if os.path.isabs(o)]))
    pruefe("Keine unvollständige Datei", ["%s %s" % (d, m) for d, m in ((d, datei_maengel(d)) for d in dateien) if m and not (akte.get("platzhalter_ok") and "enthält noch" in m)])
    pruefe("Ergebnisse geprüft", ids(lambda x: x["status"] in ("ANSWER_GENERATED", "UNDER_REVIEW") or (x["status"] == "COMPLETED" and not letzte_pruefung_gilt(x))) + [x["id"] + " nach der Prüfung geändert, kurz erneut prüfen" for x in b if x["status"] == "COMPLETED" and veraltet(x)])
    pruefe("Korrekturen abgeschlossen", ids(lambda x: x["status"] == "CORRECTION_REQUIRED"))
    blockiert = [x for x in b if x["status"] == "BLOCKED"]
    f = akte.get("format")
    pruefe("Verlangtes Ausgabeformat vorhanden", (["nicht festgelegt, akte.py format"] if f is None and akte.get("streng") else []) +
           [d for d in (f or []) if d != "chat" and datei_maengel(d) in ("fehlt", "ist leer", "Ordner ist leer")])
    if akte.get("pruefung") and not akte.get("regeln"): z.append(("Prüfungsbedingungen geklärt", ["fehlen, akte.py regeln"]))
    if akte.get("blind"): z.append(("Blindprüfung abgeschlossen", [] if akte["blind"]["status"] == "abgegeben" else ["Zweitlösung noch nicht abgegeben (akte.py blind abgeben)"]))
    hart = any(m for _, m in z)
    z.insert(6, ("Keine offenen Probleme", ["%s (%s): %s" % (x["id"], x.get("art", "?"), x.get("grund", "ohne Grund")) for x in blockiert]))
    return ("NICHT BESTANDEN" if hart else "TEILWEISE" if blockiert else "BESTANDEN"), z


def gate_text(ergebnis, z, akte):
    b = blaetter(akte)
    t = ["COMPLETION GATE: %s (%d von %d Aufgaben COMPLETED)" % (ergebnis, sum(x["status"] == "COMPLETED" for x in b), len(b))]
    t += ["%-5s %s%s" % ("ok" if not m else "OFFEN", n, "" if not m else ": " + "; ".join(m[:12])) for n, m in z]
    selbst = [x["id"] for x in b if x["status"] == "COMPLETED" and x["pruefungen"][-1]["von"] == "selbst"] if ergebnis != "NICHT BESTANDEN" else []
    if selbst: t.append("Hinweis: nur selbst geprüft, nicht unabhängig: " + ", ".join(selbst))
    if ergebnis != "NICHT BESTANDEN":
        for art, titel in (("entscheidung", "Eigene Entscheidungen, in der Antwort nennen"), ("gering", "Geringe Befunde, jetzt beheben oder nennen")):
            n = [x for q, x in akte.get("notizen", []) if q == art]
            if n: t.append(titel + ":\n  - " + "\n  - ".join(n))
    if (akte.get("regeln") or {}).get("ki") == "eingeschraenkt": t.append("Eingeschränkte KI-Nutzung: %s. In der Antwort nennen, was danach dem Prüfling bleibt." % akte["regeln"]["erlaubt"])
    if ergebnis == "TEILWEISE":
        t.append("Nicht als vollständig melden. Die Antwort nennt „teilweise erledigt“ und jeden blockierten Punkt mit Grund.")
    return "\n".join(t)


# ---------- Befehle ----------

def main():
    p = argparse.ArgumentParser(description="Auftragsakte führen")
    s = p.add_subparsers(dest="befehl", required=True)

    def neu(name, hilfe):
        q = s.add_parser(name, help=hilfe)
        q.add_argument("--sitzung", default=os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
        return q

    q = neu("neu", "Akte anlegen, ersetzt eine alte Akte dieser Sitzung")
    q.add_argument("--text"); q.add_argument("--text-datei")
    q.add_argument("--ersetzen", action="store_true", help="offene Akte verwerfen")
    q.add_argument("--pruefung", action="store_true", help="Prüfungsunterlagen: Antworten erst nach geklärten Bedingungen"); q.add_argument("--streng", action="store_true", help="Antwort und Prüfung nur getrennt, Ausgabeformat ist Pflicht")
    q = neu("ergaenzen", "Neueste Nutzernachricht an den Auftrag anhängen"); q.add_argument("--text"); q.add_argument("--nichts-neues", action="store_true", help="Nachricht enthält keine neue Anforderung")
    q = neu("punkte", "Aufgaben A1, A2, … anlegen"); q.add_argument("texte", nargs="+")
    q = neu("teilpunkte", "Teilaufgaben A1.1, A1.2, … anlegen"); q.add_argument("id"); q.add_argument("texte", nargs="+")
    q = neu("blatt", "Aufgaben und Teilaufgaben aus einem Aufgabenblatt übernehmen"); q.add_argument("pfad"); q.add_argument("--geprueft", action="store_true", help="Seiten ohne Text angesehen, Aufgaben ergänzt")
    q = neu("status", "Bearbeitungsstatus setzen"); q.add_argument("ids", nargs="+"); q.add_argument("wert", choices=["ANALYZING", "IN_PROGRESS", "UNDER_REVIEW"])
    q = neu("antwort", "Konkrete Antwort eintragen"); q.add_argument("ids", nargs="+"); q.add_argument("--ort", required=True, help="Datei#Stelle oder chat"); q.add_argument("--kurz", default="")
    q = neu("pruefung", "Prüfergebnis eintragen"); q.add_argument("ids", nargs="+"); q.add_argument("--ergebnis", required=True, choices=["ok", "fehler"])
    q.add_argument("--beleg", required=True); q.add_argument("--von", required=True, help="wer geprüft hat, z. B. critical-reviewer"); q.add_argument("--widerlegt", action="store_true", help="früherer Befund war falsch")
    q = neu("erledigt", "Kurzform: Antwort und eigene Prüfung in einem"); q.add_argument("ids", nargs="+"); q.add_argument("--beleg", required=True); q.add_argument("--ort", default="siehe Beleg")
    q = neu("wartet", "Punkt wartet auf den Nutzer"); q.add_argument("ids", nargs="+"); q.add_argument("--grund", required=True)
    q = neu("entfaellt", "Punkt ist nicht ausführbar"); q.add_argument("ids", nargs="+"); q.add_argument("--grund", required=True); q.add_argument("--art", choices=ARTEN[1:5], default="technik")
    q = neu("offen", "Punkt wieder öffnen"); q.add_argument("ids", nargs="+"); q.add_argument("--grund", required=True); q.add_argument("--freigabe-nutzer", action="store_true", help="nur wenn der Nutzer nach dem Limit weitere Runden verlangt")
    q = neu("datei", "Ergebnisdatei eintragen"); q.add_argument("pfade", nargs="+")
    q = neu("format", "Verlangte Ausgabe festlegen: Dateien oder chat"); q.add_argument("pfade", nargs="+"); q.add_argument("--platzhalter-ok", action="store_true", help="Platzhalter sind gewollt")
    q = neu("regeln", "Einordnung der Unterlagen und Prüfungsbedingungen festhalten"); q.add_argument("--lage", choices=["laufend", "abgeschlossen", "uebung"], help="ältere Schreibweise, sonst --art")
    q.add_argument("--art", choices=list(ARTEN_PRUEFUNG)); q.add_argument("--ki", default="unbekannt", choices=["erlaubt", "eingeschraenkt", "verboten", "unbekannt"], help="nur bei take-home und laufend nötig")
    q.add_argument("--anzeichen", default="", help="bei take-home und laufend: woran man erkennt, dass die Prüfung noch offen ist")
    q.add_argument("--quelle", required=True, help="Fundstelle im Dokument oder wörtliche Angabe des Nutzers"); q.add_argument("--erlaubt", default="", help="bei eingeschraenkt: was genau erlaubt ist")
    q = neu("blind", "Unabhängige Zweitlösung ohne Kenntnis der ersten"); q.add_argument("schritt", choices=["vorbereiten", "abgeben"]); q.add_argument("--daten", nargs="*", default=[], help="Aufgabenblatt und Ausgangsdaten, nie die Lösung")
    q = neu("notiz", "Entscheidung oder geringen Befund festhalten"); q.add_argument("text"); q.add_argument("--art", choices=["entscheidung", "gering"], default="entscheidung")
    neu("auftrag", "Nur den Wortlaut des Auftrags ausgeben"); neu("zeigen", "Akte ausgeben"); neu("uebersicht", "Nur Statuszahlen und nächste Schritte")
    neu("gate", "Completion Gate prüfen, ändert nichts"); neu("schliessen", "Gate prüfen und Akte abschließen")
    a = p.parse_args()
    if any(getattr(a, f, None) is not None and len(getattr(a, f).strip()) < 3 for f in ("beleg", "grund", "ort")):
        sys.exit("Beleg, Grund oder Ort fehlt. Nenne, was geprüft wurde und was herauskam.")
    pfad(a.sitzung); os.makedirs(AKTEN, exist_ok=True)
    sperre = open(os.path.join(AKTEN, ".sperre"), "w"); fcntl.flock(sperre, fcntl.LOCK_EX)  # endet mit dem Prozess

    if a.befehl == "neu":
        if os.path.isfile(pfad(a.sitzung)) and not a.ersetzen:
            alt = laden(a.sitzung)
            offen = [x["id"] for x in blaetter(alt) if x["status"] not in FERTIG]
            if alt["status"] == "offen" and offen:
                sys.exit("Es gibt schon eine Akte mit offenen Punkten (%s). Gehört die Nachricht dazu: akte.py ergaenzen. Sonst: akte.py neu --ersetzen" % ", ".join(offen))
        if a.text_datei:
            with open(a.text_datei, encoding="utf-8") as f:
                text = f.read().strip()
        else:
            text = (a.text or "").strip() or auftrag_aus_protokoll(a.sitzung)
        if not text:
            sys.exit("Auftrag nicht im Protokoll gefunden. Bitte mit --text oder --text-datei wörtlich angeben.")
        aufraeumen()
        akte = {"auftrag": text, "status": "offen", "streng": a.streng or a.pruefung, "pruefung": a.pruefung, "punkte": [], "dateien": [], "angelegt": time.strftime("%Y-%m-%d %H:%M")}
        speichern(a.sitzung, akte)
        print("Akte angelegt: %s\nAuftrag übernommen: %d Zeichen, beginnt mit: %s" % (pfad(a.sitzung), len(text), text[:120].replace("\n", " ")))
        return

    akte = laden(a.sitzung)
    nach_id = {x["id"].upper(): x for x in akte["punkte"]}
    meldung = []

    def anlegen(i, text, marke=None):
        x = {"id": i, "text": text.strip(), "status": "NOT_STARTED", "korrekturen": 0, "pruefungen": []}
        if marke: x["marke"] = marke
        akte["punkte"].append(x); nach_id[i.upper()] = x; akte.pop("nachtrag_offen", None)

    def naechste(praefix):
        n = [int(x["id"][len(praefix):]) for x in akte["punkte"] if re.fullmatch(re.escape(praefix) + r"\d+", x["id"])]
        return praefix + str(max(n, default=0) + 1)

    def gewaehlt(mit_kindern=False):
        fehlt = [i for i in a.ids if i.upper() not in nach_id]
        if fehlt: sys.exit("Unbekannte Punkte: " + ", ".join(fehlt))
        aus = []
        for i in a.ids:
            k = kinder(akte, nach_id[i.upper()]["id"])
            if k and not mit_kindern: sys.exit("%s hat Teilaufgaben. Trage die Teilaufgaben ein: %s" % (i.upper(), ", ".join(x["id"] for x in k)))
            aus += [x for x in k if x["status"] != "COMPLETED"] if k else [nach_id[i.upper()]]
        return aus

    if a.befehl in ("antwort", "erledigt") and regel_sperre(akte): sys.exit(regel_sperre(akte))
    if a.befehl == "regeln":
        if not a.art and not a.lage: sys.exit("--art angeben: " + ", ".join(ARTEN_PRUEFUNG))
        art = a.art or a.lage; a.lage = ARTEN_PRUEFUNG[art]
        if a.art and a.lage == "laufend" and nur_schluesselwoerter(a.anzeichen): sys.exit("Für take-home und laufend fehlt ein echtes Anzeichen (--anzeichen): Aussage des Nutzers, offener Abgabetermin oder Prüfungstermin heute. Wörter wie Klausur, eine Bearbeitungszeit oder ein Hilfsmittelverbot stehen auch auf alten Klausuren. Ohne Anzeichen gilt: altklausur oder uebung.")
        if len(a.quelle.strip()) < 10: sys.exit("Quelle fehlt. Berechtigungen werden nicht angenommen, sondern belegt.")
        if a.ki == "eingeschraenkt" and len(a.erlaubt.strip()) < 5: sys.exit("Bei eingeschränkter Nutzung mit --erlaubt angeben, was genau erlaubt ist.")
        akte["pruefung"] = True; akte["regeln"] = {"art": art, "anzeichen": a.anzeichen.strip(), "lage": a.lage, "ki": a.ki, "quelle": a.quelle.strip(), "erlaubt": a.erlaubt.strip()}
        meldung.append(regel_sperre(akte) or ("Bearbeitung möglich, aber nur: %s. Alles andere mit entfaellt --art grenze eintragen." % a.erlaubt if a.ki == "eingeschraenkt" and a.lage == "laufend" else "Vollständige Bearbeitung möglich."))
    elif a.befehl == "blind":
        if a.schritt == "vorbereiten":
            loesungen = {(x.get("antwort") or {}).get("ort", "").split("#")[0].strip() for x in akte["punkte"] if (x.get("antwort") or {}).get("ort")} | {d for d in akte["dateien"]}
            quellen = [os.path.abspath(os.path.expanduser(d)) for d in (a.daten or [b["datei"] for b in akte.get("blaetter", [])])]
            if not quellen: sys.exit("Aufgabenblatt oder Ausgangsdaten mit --daten angeben.")
            for d in quellen:
                if not os.path.exists(d): sys.exit("Datei fehlt: " + d)
                for x in [os.path.join(w, n) for w, _, fs in os.walk(d, followlinks=True) for n in fs] if os.path.isdir(d) else [d]:  # auch Links, Kopien und Ordner
                    for y in loesungen:
                        y = os.path.abspath(os.path.expanduser(y))
                        if os.path.isfile(y) and os.path.isfile(x) and (os.path.samefile(x, y) or os.path.getsize(x) == os.path.getsize(y) > 0 and open(x, "rb").read() == open(y, "rb").read()): sys.exit("Das ist oder enthält eine Lösungsdatei, sie darf nicht in den Blindordner: " + x)
            o = tempfile.mkdtemp(prefix="blind-")
            for d in quellen: (shutil.copytree if os.path.isdir(d) else shutil.copy2)(d, os.path.join(o, os.path.basename(d)))
            alt = akte.get("blind") or {}; akte["blind"] = {"ordner": os.path.realpath(o), "status": "gesperrt", "fruehere": alt.get("fruehere", []) + ([alt["ordner"]] if alt else [])}; meldung.append("Blindordner: %s\nGib genau einem independent-verifier diesen Ordner und die Punktnummern. Kein Ergebnis nennen. Die Abgabe hebt die Sperre für alle auf, also nicht mehrere gleichzeitig auf denselben Ordner ansetzen." % os.path.realpath(o))
        else:
            b = akte.get("blind") or sys.exit("Keine Blindprüfung vorbereitet.")
            f = [n for n in ("zweit.json", "zweitloesung.md") if os.path.isfile(os.path.join(b["ordner"], n)) and os.path.getsize(os.path.join(b["ordner"], n)) > 5]
            if not f: sys.exit("Noch keine eigene Lösung: zweit.json oder zweitloesung.md im Blindordner fehlt.")
            b.update(status="abgegeben", dateien=f, stand=hashlib.sha256(open(os.path.join(b["ordner"], f[0]), "rb").read()).hexdigest()[:16]); meldung.append("Zweitlösung festgeschrieben, die Erstlösung darf jetzt gelesen werden.")
    elif a.befehl == "ergaenzen":
        text = (a.text or "").strip() or auftrag_aus_protokoll(a.sitzung)
        if not text:
            sys.exit("Keine Nachricht gefunden. --text angeben.")
        if text != akte["auftrag"].split("[Nachtrag des Nutzers]\n")[-1].strip():
            akte["auftrag"] += "\n\n[Nachtrag des Nutzers]\n" + text; akte["nachtrag_offen"] = True
        if a.nichts_neues: akte.pop("nachtrag_offen", None)
    elif a.befehl == "punkte":
        for t in a.texte: anlegen(naechste("A"), t)
    elif a.befehl == "teilpunkte":
        x = nach_id.get(a.id.upper()) or sys.exit("Unbekannter Punkt: " + a.id)
        if x.get("antwort"): sys.exit("%s hat schon eine Antwort. Erst offen setzen." % x["id"])
        for t in a.texte: anlegen(naechste(x["id"] + "."), t)
        akte["punkte"].sort(key=lambda y: [int(n) for n in y["id"][1:].split(".")])
    elif a.befehl == "blatt":
        datei = os.path.abspath(os.path.expanduser(a.pfad))
        if not os.path.isfile(datei): sys.exit("Datei fehlt: " + datei)
        schon = next((x for x in akte.get("blaetter", []) if x["datei"] == datei), None)
        if a.geprueft and schon:
            schon["ohne_text"] = []; schon["warnungen"] = []; speichern(a.sitzung, akte); print("Mit dem Original verglichen, vermerkt."); return
        try: gefunden, warn = blatt_lesen(text_aus(datei))
        except (OSError, subprocess.SubprocessError, zipfile.BadZipFile) as x: sys.exit("Blatt nicht lesbar: %s" % x)
        if not gefunden: sys.exit("Keine nummerierten Aufgaben erkannt (Scan oder andere Nummerierung). Blatt lesen und mit punkte/teilpunkte eintragen.")
        bl = akte.setdefault("blaetter", [])
        if datei in [x["datei"] for x in bl]: sys.exit("Dieses Blatt ist schon erfasst.")
        kuerzel = "" if not bl else "B%d:" % (len(bl) + 1)
        leer = [i for i, t in enumerate(text_aus(datei).split("\f")[:-1], 1) if len(re.sub(r"\s", "", t)) < 40] if datei.lower().endswith(".pdf") else []
        bl.append({"datei": datei, "kuerzel": kuerzel, "ohne_text": leer, "warnungen": warn}); akte["streng"] = True
        if warn: meldung.append("ACHTUNG, Nummerierung unklar: %s. Mit dem Original vergleichen, Fehlendes ergänzen, dann: akte.py blatt DATEI --geprueft" % "; ".join(warn[:6]))
        if leer: meldung.append("ACHTUNG: Seite %s liefert keinen Text (Scan oder Bild). Ansehen, Aufgaben mit punkte/teilpunkte ergänzen, dann: akte.py blatt DATEI --geprueft" % ", ".join(map(str, leer)))
        zu = {}
        for marke, t in gefunden:
            haupt = re.match(r"\d+", marke).group(0)
            i = naechste("A") if marke == haupt else naechste(zu[haupt] + ".")
            if marke == haupt: zu[haupt] = i
            anlegen(i, "Aufgabe %s: %s" % (marke, t), kuerzel + marke)
        meldung.append("%d Aufgaben, %d Teilaufgaben erkannt. Mit dem Original vergleichen: Fehlt etwas, mit punkte/teilpunkte ergänzen." % (len(zu), len(gefunden) - len(zu)))
    elif a.befehl == "notiz":
        akte.setdefault("notizen", []).append([a.art, a.text.strip()])
    elif a.befehl == "status":
        for x in gewaehlt():
            if x["status"] == "COMPLETED": sys.exit("%s ist COMPLETED. Zum Wiederöffnen: akte.py offen" % x["id"])
            if x["status"] == "BLOCKED": sys.exit("%s ist BLOCKED. Zum Wiederöffnen: akte.py offen" % x["id"])
            if a.wert == "UNDER_REVIEW" and x["status"] not in ("ANSWER_GENERATED", "UNDER_REVIEW"): sys.exit("%s hat keine neue Antwort, die geprüft werden könnte." % x["id"])
            if x["status"] == "CORRECTION_REQUIRED" and a.wert != "UNDER_REVIEW": continue  # bleibt sichtbar korrekturbedürftig
            x["status"] = a.wert
    elif a.befehl in ("antwort", "erledigt"):
        for x in gewaehlt():
            if x["status"] == "BLOCKED": sys.exit("%s ist BLOCKED. Zuerst: akte.py offen %s --grund …" % (x["id"], x["id"]))
            if a.befehl == "erledigt" and akte.get("streng"): sys.exit("Strenge Akte: erst antwort, dann pruefung eintragen.")
            if a.befehl == "erledigt" and x["status"] == "CORRECTION_REQUIRED": sys.exit("%s braucht eine Korrektur: antwort eintragen, dann pruefung." % x["id"])
            ort = a.ort.strip(); d, _, stelle = ort.partition("#")
            d = d.strip()
            if d != "chat" and (os.path.sep in d or re.search(r"\.[A-Za-z]\w{0,4}$", d)):
                d = os.path.abspath(os.path.expanduser(d))
                if not os.path.exists(d): sys.exit("Antwortdatei fehlt: " + d)
                ort = d + ("#" + stelle if stelle else "")
                if x.get("marke") and d.lower().endswith((".md", ".txt")):  # konkrete Antwort muss wirklich dastehen
                    marke = x["marke"].split(":")[-1]
                    if len(abschnitte(text_aus(d)).get(marke, "").strip()) < 1: sys.exit("In %s gibt es keinen ausgefüllten Abschnitt für %s (Überschrift z. B. „## %s“)." % (os.path.basename(d), marke, marke))
            if x["status"] == "CORRECTION_REQUIRED": x["korrekturen"] += 1
            nr = (x.get("antwort") or {}).get("nr", 0) + 1
            x["antwort"] = {"ort": ort, "kurz": getattr(a, "kurz", ""), "nr": nr}; x.pop("grund", None)
            x["status"] = "ANSWER_GENERATED"
            if a.befehl == "erledigt":
                x["pruefungen"].append({"ergebnis": "ok", "von": "selbst", "beleg": a.beleg, "antwort": nr, "stand": fingerabdruck(x)}); x["status"] = "COMPLETED"
    elif a.befehl == "pruefung":
        for x in gewaehlt():
            if not x.get("antwort"): sys.exit("%s hat noch keine Antwort." % x["id"])
            if x["status"] == "BLOCKED" and not (x.get("art") == "limit" and a.ergebnis == "ok" and a.widerlegt): sys.exit("%s ist BLOCKED." % x["id"])
            if x["status"] == "CORRECTION_REQUIRED" and not (a.ergebnis == "ok" and a.widerlegt):
                sys.exit("%s wartet auf eine Korrektur. Erst neue antwort eintragen, oder den Befund mit --ergebnis ok --widerlegt entkräften." % x["id"])
            vorher = [q for q in x["pruefungen"] if q["ergebnis"] == "fehler"]
            x["pruefungen"].append({"ergebnis": a.ergebnis, "von": a.von, "beleg": a.beleg, "antwort": x["antwort"]["nr"], "stand": fingerabdruck(x)})
            if a.ergebnis == "ok":
                x["status"] = "COMPLETED"; x.pop("grund", None); x.pop("art", None); continue
            if x["korrekturen"] >= MAX_KORREKTUREN:
                x["status"], x["art"] = "BLOCKED", "limit"
                x["grund"] = "nach %d Korrekturen noch fehlerhaft. Letzter Befund: %s" % (MAX_KORREKTUREN, a.beleg)
                meldung.append("%s: Korrekturlimit erreicht, jetzt BLOCKED. Richtige Teile behalten, offenen Fehler in der Antwort benennen." % x["id"])
            else:
                x["status"] = "CORRECTION_REQUIRED"
                meldung.append("%s: Korrektur %d von %d nötig: %s" % (x["id"], x["korrekturen"] + 1, MAX_KORREKTUREN, a.beleg))
                if x["korrekturen"] == 3: meldung.append("%s: Drei Korrekturen sind gescheitert. Runde 4 und 5 übernimmt ein frischer Agent auf einem stärkeren Modell, siehe referenz/korrekturschleife.md." % x["id"])
                norm = lambda t: re.sub(r"\W+", " ", t.lower()).strip()
                if vorher and norm(vorher[-1]["beleg"]) == norm(a.beleg):
                    meldung.append("%s: Derselbe Befund wie zuvor. Nicht noch einmal gleich korrigieren, sondern den Lösungsweg wechseln (solution-strategist)." % x["id"])
    elif a.befehl in ("wartet", "entfaellt"):
        for x in gewaehlt(True):
            if x.get("art") == "limit" and x["status"] == "BLOCKED": sys.exit("%s ist nach dem Korrekturlimit blockiert und bleibt es. Möglich sind nur: Befund mit pruefung --ergebnis ok --widerlegt entkräften, oder offen --freigabe-nutzer." % x["id"])
            x["status"], x["grund"], x["art"] = "BLOCKED", a.grund, "nutzer" if a.befehl == "wartet" else a.art
    elif a.befehl == "offen":
        for x in gewaehlt():
            if x.get("art") == "limit" and x["status"] == "BLOCKED":
                if not a.freigabe_nutzer: sys.exit("%s hat das Korrekturlimit erreicht. Weitere Runden nur, wenn der Nutzer sie verlangt (--freigabe-nutzer)." % x["id"])
                x["korrekturen"] = 0
            x["status"] = "CORRECTION_REQUIRED" if x.get("antwort") else "NOT_STARTED"
            x.pop("grund", None); x.pop("art", None); x["wieder_offen"] = a.grund
    elif a.befehl in ("datei", "format"):
        pf = [d if d == "chat" else os.path.abspath(os.path.expanduser(d)) for d in a.pfade]
        if a.befehl == "format":
            akte["format"] = pf
            if a.platzhalter_ok: akte["platzhalter_ok"] = True
        akte["dateien"] += [d for d in pf if d != "chat" and d not in akte["dateien"]]

    if a.befehl not in ("zeigen", "uebersicht", "gate", "schliessen", "notiz", "auftrag"):  # jede Änderung öffnet eine geschlossene Akte wieder
        akte["status"] = "offen"; akte.pop("abschluss", None)
    eltern_nachziehen(akte)
    if a.befehl == "auftrag": print(akte["auftrag"]); return
    if a.befehl in ("gate", "schliessen"):
        ergebnis, z = gate(akte)
        if a.befehl == "schliessen" and ergebnis != "NICHT BESTANDEN":
            akte["status"], akte["abschluss"] = "geschlossen", "teilweise" if ergebnis == "TEILWEISE" else "vollständig"
            speichern(a.sitzung, akte)
        print(gate_text(ergebnis, z, akte))
        if a.befehl == "schliessen": print("Akte %s%s" % (akte["status"], ": " + akte["abschluss"] if akte.get("abschluss") else ""))
        sys.exit({"BESTANDEN": 0, "NICHT BESTANDEN": 1, "TEILWEISE": 3}[ergebnis] if a.befehl == "gate" else int(ergebnis == "NICHT BESTANDEN"))
    if a.befehl == "zeigen":
        print(darstellen(akte)); return
    if a.befehl != "uebersicht":
        speichern(a.sitzung, akte)
    b = blaetter(akte)
    if a.befehl in ("punkte", "teilpunkte", "blatt"):
        print("\n".join("%s%s %s" % ("  " if ist_kind(x) else "", x["id"], x["text"]) for x in akte["punkte"]))
    zahl = {t: [x["id"] for x in b if x["status"] == t] for t in STATUS}
    print("Stand: " + " | ".join("%s %d%s" % (t, len(v), " (" + ", ".join(v[:15]) + (", …" if len(v) > 15 else "") + ")" if t != "COMPLETED" else "") for t, v in zahl.items() if v))
    if meldung: print("\n".join(meldung))


if __name__ == "__main__":
    main()
