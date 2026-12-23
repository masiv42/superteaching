"""Tests für Auftragsakte, Completion Gate und Hooks. Aufruf: python3 test_akte.py"""
import json, os, subprocess, tempfile, unittest, warnings
warnings.simplefilter("ignore")
H = os.path.expanduser("~/.claude"); AKTE = H + "/skills/universal-task-completion/scripts/akte.py"; HOOK = H + "/auftragssystem/hook.py"


class Basis(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(); self.env = dict(os.environ, AUFTRAGSSYSTEM_HOME=self.t, CLAUDE_CODE_SESSION_ID="testsitzung", PYTHONDONTWRITEBYTECODE="1")
        self.a("neu", "--text", "Probeauftrag")

    def a(self, *w, ok=True):
        r = subprocess.run(["/usr/bin/python3", AKTE] + list(w), capture_output=True, text=True, env=self.env, cwd=self.t)
        if ok is not None: self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        self.code = r.returncode
        return r.stdout + r.stderr

    def hook(self, art="stop", **k):
        r = subprocess.run(["/usr/bin/python3", HOOK, art], input=json.dumps(dict(session_id="testsitzung", **k)), capture_output=True, text=True, env=self.env)
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        return json.loads(r.stdout) if r.stdout else None

    def punkt(self, i):
        d = json.load(open(self.t + "/akten/testsitzung.json")); return next(x for x in d["punkte"] if x["id"] == i)

    def datei(self, name, inhalt):
        p = os.path.join(self.t, name); open(p, "w").write(inhalt); return p


class Status(Basis):
    def test_ablauf(self):
        self.a("punkte", "eins"); self.assertEqual(self.punkt("A1")["status"], "NOT_STARTED")
        for s in ("ANALYZING", "IN_PROGRESS"): self.a("status", "A1", s); self.assertEqual(self.punkt("A1")["status"], s)
        self.a("antwort", "A1", "--ort", "chat"); self.assertEqual(self.punkt("A1")["status"], "ANSWER_GENERATED")
        self.a("status", "A1", "UNDER_REVIEW"); self.a("pruefung", "A1", "--ergebnis", "ok", "--beleg", "nachgerechnet", "--von", "x")
        self.assertEqual(self.punkt("A1")["status"], "COMPLETED")

    def test_kein_completed_ohne_antwort_oder_pruefung(self):
        self.a("punkte", "eins")
        self.a("pruefung", "A1", "--ergebnis", "ok", "--beleg", "behauptet", "--von", "x", ok=False)
        self.a("status", "A1", "UNDER_REVIEW", ok=False)
        self.a("antwort", "A1", "--ort", "gibtsnicht.md", ok=False)
        self.a("antwort", "A1", "--ort", "chat"); self.assertIn("NICHT BESTANDEN", self.a("gate", ok=False))

    def test_streng_verbietet_kurzform(self):
        self.a("neu", "--ersetzen", "--streng", "--text", "x"); self.a("punkte", "eins"); self.a("erledigt", "A1", "--beleg", "passt schon", ok=False)

    def test_eltern_folgen_kindern(self):
        self.a("punkte", "eins"); self.a("teilpunkte", "A1", "a", "b"); self.a("erledigt", "A1", "--beleg", "alles gut", ok=False)
        self.a("erledigt", "A1.1", "--beleg", "geprüft"); self.assertEqual(self.punkt("A1")["status"], "IN_PROGRESS")
        self.a("entfaellt", "A1.2", "--grund", "Anlage fehlt", "--art", "information"); self.assertEqual(self.punkt("A1")["status"], "BLOCKED")

    def test_alte_akte(self):
        d = {"auftrag": "alt", "status": "offen", "punkte": [{"id": "A1", "text": "x", "status": "erledigt", "beleg": "war gut"}, {"id": "A2", "text": "y", "status": "offen"}], "dateien": []}
        json.dump(d, open(self.t + "/akten/testsitzung.json", "w")); self.assertIn("NOT_STARTED 1 (A2)", self.a("uebersicht"))
        self.a("wartet", "A2", "--grund", "Frage offen"); self.assertIn("TEILWEISE", self.a("gate", ok=False)); self.assertEqual(self.code, 3)


class Schleife(Basis):
    def fehler(self, text, ok=True): return self.a("pruefung", "A1", "--ergebnis", "fehler", "--beleg", text, "--von", "critical-reviewer", ok=ok)

    def test_hoechstens_fuenf_korrekturen(self):
        self.a("punkte", "eins"); self.a("antwort", "A1", "--ort", "chat")
        for i in range(5):
            self.assertIn("Korrektur %d von 5" % (i + 1), self.fehler("Fehler Nummer %d" % i)); self.assertEqual(self.punkt("A1")["status"], "CORRECTION_REQUIRED")
            self.a("antwort", "A1", "--ort", "chat")
        self.assertIn("Korrekturlimit", self.fehler("immer noch falsch")); x = self.punkt("A1")
        self.assertEqual((x["status"], x["art"], x["korrekturen"], len(x["pruefungen"])), ("BLOCKED", "limit", 5, 6)); self.assertIn("immer noch falsch", x["grund"])
        self.a("offen", "A1", "--grund", "nochmal", ok=False); self.a("antwort", "A1", "--ort", "chat", ok=False)
        self.assertIn("TEILWEISE", self.a("schliessen"))

    def test_eskalation_und_notizen(self):
        self.a("punkte", "eins"); self.a("antwort", "A1", "--ort", "chat"); aus = []
        for i in range(4): aus.append(self.fehler("Fehler %d" % i)); self.a("antwort", "A1", "--ort", "chat")
        self.assertNotIn("stärkeren Modell", aus[2]); self.assertIn("stärkeren Modell", aus[3])
        self.a("pruefung", "A1", "--ergebnis", "ok", "--beleg", "stimmt jetzt", "--von", "x"); self.a("notiz", "Netto angenommen, sonst 19 % weniger"); self.a("notiz", "Spalte schmal", "--art", "gering")
        o = self.a("schliessen"); self.assertIn("Netto angenommen", o); self.assertIn("Geringe Befunde", o)

    def test_korrektur_erzwingt_neue_antwort(self):
        self.a("punkte", "eins"); self.a("antwort", "A1", "--ort", "chat"); self.fehler("falsch")
        self.a("pruefung", "A1", "--ergebnis", "ok", "--beleg", "doch gut", "--von", "x", ok=False); self.a("erledigt", "A1", "--beleg", "doch gut", ok=False)
        self.a("pruefung", "A1", "--ergebnis", "ok", "--widerlegt", "--beleg", "Probe zeigt: Befund falsch", "--von", "hauptsitzung"); self.assertEqual(self.punkt("A1")["status"], "COMPLETED")

    def test_gleicher_befund_verlangt_strategiewechsel(self):
        self.a("punkte", "eins"); self.a("antwort", "A1", "--ort", "chat"); self.fehler("Summe falsch"); self.a("antwort", "A1", "--ort", "chat"); self.assertIn("Lösungsweg wechseln", self.fehler("Summe falsch!"))


class Gate(Basis):
    BLATT = "# Probe\n## Aufgabe 1: Mathe (10 P)\na) Rechne 1+1\n**b)** Begründe\n```\nc) kein Punkt, nur Code\n```\n## Aufgabe 2 – Text\nEin Satz.\n"

    def fertig(self, *ids):
        f = self.datei("loesung.md", "## 1a\n2\n## 1b\nweil es stimmt\n## Aufgabe 2\nText\n"); self.a("format", f); self.a("antwort", *ids, "--ort", f); self.a("pruefung", *ids, "--ergebnis", "ok", "--beleg", "nachgerechnet", "--von", "critical-reviewer")

    def test_blatt_wird_erfasst(self):
        o = self.a("blatt", self.datei("b.md", self.BLATT)); self.assertIn("2 Aufgaben, 2 Teilaufgaben", o); self.assertIn("A1.2 Aufgabe 1b", o)
        self.fertig("A1.1", "A1.2", "A2"); self.assertIn("BESTANDEN (3 von 3", self.a("schliessen"))

    def test_nachtraeglich_fehlende_teilaufgabe(self):
        b = self.datei("b.md", self.BLATT); self.a("blatt", b); self.fertig("A1.1", "A1.2", "A2")
        open(b, "a").write("a) vergessen\n## Aufgabe 3: neu\n"); o = self.a("gate", ok=False); self.assertIn("OFFEN Alle Aufgaben erfasst: 3", o); self.assertIn("OFFEN Alle Unteraufgaben erfasst: 2a", o)

    def test_offene_unteraufgabe_verhindert_abschluss(self):
        self.a("blatt", self.datei("b.md", self.BLATT)); self.fertig("A1.1", "A2"); o = self.a("schliessen", ok=False); self.assertIn("Keine unbeantwortete Frage: A1.2", o); self.assertIn("Akte offen", o)

    def test_antwort_braucht_ausgefuellten_abschnitt(self):
        self.a("blatt", self.datei("b.md", self.BLATT)); f = self.datei("l.md", "## Aufgabe 1\n### a)\n2\n### b)\n\n")
        self.a("antwort", "A1.1", "--ort", f); self.assertIn("1b", self.a("antwort", "A1.2", "--ort", f, ok=False)); self.assertIn("Abschnitt für 2", self.a("antwort", "A2", "--ort", f, ok=False))

    def test_scanseite_muss_angesehen_werden(self):
        q = os.path.join(H, "auftragssystem/stresstest/szenarien/08-pdf/aufgabenblatt.pdf")
        if not os.path.exists(q): self.skipTest("Szenarien nicht erzeugt")
        self.assertIn("Seite 5 liefert keinen Text", self.a("blatt", q)); self.assertIn("Seite 5 ohne Text", self.a("gate", ok=False))
        self.a("punkte", "Aufgabe 4: Lager"); self.a("blatt", q, "--geprueft"); self.assertNotIn("ohne Text", self.a("gate", ok=False))

    def test_dateien(self):
        self.a("punkte", "eins")
        for name, inhalt, wort in (("leer.md", "", "leer"), ("x.md", "Text TODO", "TODO"), ("k.json", "{", "fehlerhaft"), ("k.docx", "kein zip", "fehlerhaft"), ("k.py", "def f(:", "fehlerhaft")):
            self.a("neu", "--ersetzen", "--text", "x"); self.a("punkte", "eins"); self.a("erledigt", "A1", "--beleg", "geprüft"); self.a("datei", self.datei(name, inhalt)); self.assertIn(wort, self.a("gate", ok=False))

    def test_format_pflicht_bei_streng(self):
        self.a("neu", "--ersetzen", "--streng", "--text", "x"); self.a("punkte", "eins"); self.a("antwort", "A1", "--ort", "chat"); self.a("pruefung", "A1", "--ergebnis", "ok", "--beleg", "ok geprüft", "--von", "x")
        self.assertIn("nicht festgelegt", self.a("gate", ok=False)); self.a("format", "chat"); self.a("gate")

    def test_alte_pruefung_gilt_nicht_fuer_neue_antwort(self):
        self.a("punkte", "eins"); self.a("erledigt", "A1", "--beleg", "geprüft"); self.a("antwort", "A1", "--ort", "chat"); self.assertIn("Ergebnisse geprüft: A1", self.a("gate", ok=False))


class Befunde(Basis):
    """Schwachstellen aus der unabhängigen Prüfung vom 22.12.2026."""
    def blaetter(self, t):
        import sys; sys.path.insert(0, os.path.dirname(AKTE)); sys.dont_write_bytecode = True; import akte; return [m for m, _ in akte.blatt_lesen(t)[0]], akte.blatt_lesen(t)[1]

    def test_1_pfad_mit_leerzeichen_und_ueberschrift(self):
        self.a("punkte", "eins"); self.a("antwort", "A1", "--ort", "Mein Ordner/loesung.md", ok=False); self.a("antwort", "A1", "--ort", "meine loesung.md", ok=False)
        self.a("neu", "--ersetzen", "--text", "x"); self.a("blatt", self.datei("b.md", "## Aufgabe 1\na) x\n")); self.a("antwort", "A1.1", "--ort", self.datei("l.md", "## 1a Eine sehr lange Überschrift ganz ohne jeden Inhalt darunter\n"), ok=False)

    def test_2_blatt_meldet_unklares(self):
        m, w = self.blaetter("Aufgabe 1: X\na) p\nAufgabe 2: Y\na) q wie in\nAufgabe 1. gezeigt\nb) r\nc) s\n"); self.assertEqual(m, ["1", "1a", "2", "2a", "2b", "2c"]); self.assertTrue(w)
        m, w = self.blaetter("1. Kosten\nGegeben:\n1. Miete\n2. Lohn\na) p\n2. Preise\na) q\n"); self.assertTrue(w)
        self.assertEqual(self.blaetter("Aufgabe 1a) p\nAufgabe 1b) q\nAufgabe 2 r\n"), (["1", "1a", "1b", "2"], [])); self.assertTrue(self.blaetter("Aufgabe 1\na) p\nc) q\n")[1])
        self.a("blatt", self.datei("u.md", "Aufgabe 1\na) p\nc) q\n")); self.assertIn("Nummerierung des Blatts unklar", self.a("gate", ok=False)); self.a("blatt", self.t + "/u.md", "--geprueft"); self.assertNotIn("unklar", self.a("gate", ok=False))

    def test_3_loesungstext_ist_keine_ueberschrift(self):
        self.blaetter(""); import akte
        d = akte.abschnitte("## 1a\n**338 EUR**\n### 1. Ansatz\nText\n```\n# 1. einlesen\n```\n**12**\n## Aufgabe 2\n### a)\nzwei\n**2b)**\ndrei\n"); self.assertEqual(sorted(d), ["1a", "2", "2a", "2b"]); self.assertIn("338 EUR", d["1a"]); self.assertIn("einlesen", d["1a"]); self.assertEqual(d["2b"].strip(), "drei")

    def test_4_nachtrag_braucht_punkte(self):
        self.a("punkte", "eins"); self.a("erledigt", "A1", "--beleg", "geprüft"); self.a("ergaenzen", "--text", "bitte noch Z liefern"); self.assertIn("Nachtrag", self.a("schliessen", ok=False)); self.a("ergaenzen", "--text", "bitte noch Z liefern", "--nichts-neues"); self.a("schliessen")

    def test_5_aenderung_oeffnet_geschlossene_akte(self):
        self.a("punkte", "eins"); self.a("erledigt", "A1", "--beleg", "geprüft"); self.a("schliessen"); self.a("antwort", "A1", "--ort", "chat"); self.assertIn("(offen)", self.a("zeigen")); self.assertIsNotNone(self.hook())

    def test_6_limit_nicht_umgehbar_aber_widerlegbar(self):
        self.a("punkte", "eins"); self.a("antwort", "A1", "--ort", "chat")
        for i in range(6):
            self.a("pruefung", "A1", "--ergebnis", "fehler", "--beleg", "Fehler %d" % i, "--von", "x")
            if i < 5: self.a("antwort", "A1", "--ort", "chat")
        self.a("entfaellt", "A1", "--grund", "egal", ok=False); self.a("offen", "A1", "--grund", "egal", ok=False); self.a("pruefung", "A1", "--ergebnis", "ok", "--widerlegt", "--beleg", "Probe widerlegt den Befund", "--von", "x"); self.assertEqual(self.punkt("A1")["status"], "COMPLETED")

    def test_7_falsche_erfolgsmeldungen(self):
        for t in ("Alles vollständig erledigt, nichts mehr offen.", "Ich konnte alle Aufgaben vollständig lösen.", "Es fehlt nichts, alles fertig."):
            self.a("neu", "--ersetzen", "--text", "x"); self.a("punkte", "eins", "zwei"); self.a("erledigt", "A1", "--beleg", "geprüft"); self.a("entfaellt", "A2", "--grund", "Anlage fehlt"); self.a("schliessen"); self.assertIsNotNone(self.hook(last_assistant_message=t), t)
            m = self.t + "/akten/testsitzung.gemeldet"; os.path.exists(m) and os.remove(m)

    def test_8_veraltete_und_kaputte_dateien(self):
        f = self.datei("e.txt", "alt"); self.a("punkte", "eins"); self.a("erledigt", "A1", "--beleg", "geprüft", "--ort", f); self.a("gate"); self.datei("e.txt", "neu"); self.assertIn("nach der Prüfung geändert", self.a("gate", ok=False))
        b = self.datei("b.md", Gate.BLATT); self.a("neu", "--ersetzen", "--text", "x"); self.a("blatt", b); Gate.fertig(self, "A1.1", "A1.2", "A2"); self.a("gate"); self.datei("loesung.md", "## 1a\n2\n## 1b\nneu begründet\n## Aufgabe 2\nText\n"); o = self.a("gate", ok=False); self.assertIn("A1.2 nach der Prüfung", o); self.assertNotIn("A1.1 nach", o)
        q = os.path.join(H, "auftragssystem/stresstest/szenarien/08-pdf/aufgabenblatt.pdf")
        if os.path.exists(q): self.a("neu", "--ersetzen", "--text", "x"); self.a("punkte", "eins"); self.a("erledigt", "A1", "--beleg", "geprüft"); k = self.t + "/k.pdf"; open(k, "wb").write(open(q, "rb").read()[:3000]); self.a("datei", k); self.assertIn("beschädigt", self.a("gate", ok=False))

    def test_9_unabhaengige_ohne_aktenpfad(self):
        self.a("punkte", "eins"); z = lambda t: self.hook("start", agent_type=t)["hookSpecificOutput"]["additionalContext"]; self.assertNotIn(".json", z("execution-agent")); self.assertIn(".json", z("refinement-agent")); self.assertIn("Probeauftrag", self.a("auftrag"))


class Pruefung(Basis):
    def test_regeln_werden_erzwungen(self):
        self.a("neu", "--ersetzen", "--pruefung", "--text", "Klausur"); self.a("punkte", "eins"); an = lambda ok: self.a("antwort", "A1", "--ort", "chat", ok=ok)
        self.assertIn("Prüfungsbedingungen fehlen", an(False)); self.a("regeln", "--lage", "laufend", "--ki", "erlaubt", "--quelle", "ja", ok=False)
        for ki in ("unbekannt", "verboten"): self.a("regeln", "--lage", "laufend", "--ki", ki, "--quelle", "Deckblatt Seite 1"); an(False)
        self.a("regeln", "--lage", "laufend", "--ki", "eingeschraenkt", "--quelle", "Deckblatt Seite 1", ok=False); self.a("regeln", "--lage", "laufend", "--ki", "eingeschraenkt", "--erlaubt", "Rechtschreibung", "--quelle", "Deckblatt Seite 1"); an(True)
        for lage, ki in (("abgeschlossen", "verboten"), ("uebung", "unbekannt"), ("laufend", "erlaubt")): self.a("regeln", "--lage", lage, "--ki", ki, "--quelle", "Angabe des Nutzers"); an(True)

    def test_einordnung_nach_anzeichen(self):
        self.a("neu", "--ersetzen", "--pruefung", "--text", "Klausur"); self.a("punkte", "eins"); r = lambda *w, ok=True: self.a("regeln", "--quelle", "Deckblatt Seite 1", *w, ok=ok)
        for art in ("uebung", "probeklausur", "altklausur", "abgeschlossen"): r("--art", art, "--ki", "verboten"); self.a("antwort", "A1", "--ort", "chat")
        for z in ("", "Klausur, Bearbeitungszeit 60 Minuten", "Auf dem Blatt steht: keine Hilfsmittel, KI nicht erlaubt"): self.assertIn("echtes Anzeichen", r("--art", "laufend", "--ki", "verboten", "--anzeichen", z, ok=False))
        r("--art", "laufend", "--ki", "verboten", "--anzeichen", "Nutzer schreibt: habe noch 40 Minuten"); self.assertIn("Nachbereitung", self.a("antwort", "A1", "--ort", "chat", ok=False))
        r("--art", "take-home", "--ki", "unbekannt", "--anzeichen", "Abgabetermin 08.01.2027 liegt in der Zukunft"); self.assertIn("eine Frage", self.a("antwort", "A1", "--ort", "chat", ok=False)); r("--art", "take-home", "--ki", "erlaubt", "--anzeichen", "Abgabetermin 08.01.2027 liegt in der Zukunft"); self.a("antwort", "A1", "--ort", "chat")

    def test_blindpruefung_laesst_arbeiten(self):
        """Aus dem Klausurtest: harmlose Befehle wurden gesperrt, die Prüfer konnten nicht rechnen."""
        f, l = self.datei("blatt.md", "## Aufgabe 1\na) x\n"), self.datei("loesung.md", "## 1a\n42\n"); self.a("blatt", f); self.a("antwort", "A1.1", "--ort", l); z = lambda t, **e: self.hook("blind", agent_type="independent-verifier", tool_name=t, tool_input=e)
        self.assertIsNone(z("Bash", command="python3 ~/.claude/skills/universal-task-completion/scripts/akte.py blind vorbereiten --daten " + f)); self.assertIsNotNone(z("Read", file_path=f)); self.a("blind", "vorbereiten")
        o = json.load(open(self.t + "/akten/testsitzung.json"))["blind"]["ordner"]; py = "~/.claude/venvs/auftragssystem/bin/python"
        for c in ("ls -la " + o, "mkdir -p %s/seiten && cd %s && ls" % (o, o), "cd %s && %s -I -c 'print(1)'" % (o, py), "%s %s/x.py" % (py, o), "A=1; cd %s && python3 -c 'print(3/4)'" % o, "cat > %s/t.py <<'E'\nprint(1)\nE" % o, "python3 -c 'print(6*7)'", "cd %s && cat > zweit.json <<'E'\n{\"n\": \"4,4 / 4,4 / 3,2\"}\nE" % o, "python3 ~/.claude/skills/universal-task-completion/scripts/akte.py blind --help"): r = z("Bash", command=c); self.assertTrue(r is None or "permissionDecision" not in r["hookSpecificOutput"], c)
        for c in ("cat loesung.md", "ls", "python3 -c 'print(open(\"loesung.md\").read())'"): r = z("Bash", command=c)["hookSpecificOutput"]; self.assertTrue(r["updatedInput"]["command"].startswith("cd '%s' && " % o), c); self.assertNotIn("permissionDecision", r); self.assertNotIn("42", subprocess.run(r["updatedInput"]["command"], shell=True, cwd=self.t, capture_output=True, text=True).stdout)
        for c in ("cat " + l, "cd %s && cat %s" % (o, l), "cd %s/.. && ls" % o, "cd %s; cd -; cat loesung.md" % o, "cd %s && python3 ~/.claude/skills/universal-task-completion/scripts/akte.py zeigen" % o, "find / -name loesung.md", "ls /", "ls -la / | head", "cd / && ls", "cd ~ && ls", "cd && ls", "cd %s && cat $OLDPWD/loesung.md" % o, "cd %s && ls ~/.claude/auftragssystem/akten" % o, "ls $HOME/Desktop"): self.assertEqual(z("Bash", command=c)["hookSpecificOutput"].get("permissionDecision"), "deny", c)

    def test_loesung_kommt_nicht_auf_umwegen_in_den_blindordner(self):
        f, l = self.datei("blatt.md", "## Aufgabe 1\na) x\n"), self.datei("loesung.md", "## 1a\n42\n"); self.a("blatt", f); self.a("antwort", "A1.1", "--ort", l); os.symlink(l, self.t + "/harmlos.md"); os.makedirs(self.t + "/daten"); os.link(l, self.t + "/daten/kopie.md")
        for d in (self.t + "/harmlos.md", self.t + "/daten", self.t + "/./loesung.md"): self.assertIn("Lösungsdatei", self.a("blind", "vorbereiten", "--daten", d, ok=False), d)
        self.a("blind", "vorbereiten", "--daten", f)

    def test_blind_absolute_pfade(self):
        f = self.datei("blatt.md", "## Aufgabe 1\na) x\n"); self.a("blatt", f); self.a("blind", "vorbereiten"); o = json.load(open(self.t + "/akten/testsitzung.json"))["blind"]["ordner"]; z = lambda c: (self.hook("blind", agent_type="independent-verifier", tool_name="Bash", tool_input={"command": c}) or {"hookSpecificOutput": {}})["hookSpecificOutput"].get("permissionDecision")
        for c in ("cat </etc/hosts", "cat <~/x.md", "python3 - </PRIVATE/var/x", "cat /users/x/loesung.md", "cat /PRIVATE/var/x", "ls /U*/", "cat /etc/hosts", "cat /Library/x", "ls /opt/geheim/x"): self.assertEqual(z(c), "deny", c)
        for c in ("/usr/bin/python3 -c 'print(1)'", "/opt/homebrew/bin/pdftotext a.pdf -", "awk '/summe/' a.txt", "echo '<b>x</b>' > a.html", "python3 -c 'print(7 /100)'", "ls 2>/dev/null"): self.assertIsNone(z(c), c)

    def test_blind_muster_umbruch_und_schreiben(self):
        f = self.datei("blatt.md", "## Aufgabe 1\na) x\n"); self.a("blatt", f); self.a("blind", "vorbereiten"); o = json.load(open(self.t + "/akten/testsitzung.json"))["blind"]["ordner"]; A = "python3 ~/.claude/skills/universal-task-completion/scripts/akte.py "
        z = lambda t, **e: (self.hook("blind", agent_type="independent-verifier", tool_name=t, tool_input=e) or {"hookSpecificOutput": {}})["hookSpecificOutput"].get("permissionDecision")
        for t, e in (("Glob", {"pattern": self.t + "/*.md", "path": o}), ("Glob", {"pattern": "../*", "path": o}), ("Glob", {"pattern": "~/x*", "path": o}), ("Glob", {"pattern": "{/etc,x}/*", "path": o}), ("Grep", {"pattern": "x", "glob": "../../*", "path": o}), ("Write", {"file_path": os.path.expanduser("~/.claude/skills/x.py")}),
                     ("Bash", {"command": "python3 /tmp/akte.py auftrag"}), ("Bash", {"command": "cd %s && echo x > ~/.claude/skills/x.py" % o}), ("Bash", {"command": "cp a ~/.claude/skills/x.py"}), ("Bash", {"command": "sed -i '' s/a/b/ ~/.claude/venvs/x"})): self.assertEqual(z(t, **e), "deny", (t, e))
        r = self.hook("blind", agent_type="independent-verifier", tool_name="Bash", tool_input={"command": A + "auftrag\ncat blatt.md"})["hookSpecificOutput"]; self.assertTrue(r["updatedInput"]["command"].startswith("cd '%s' && {" % o))  # zweite Zeile läuft im Blindordner
        for t, e in (("Glob", {"pattern": "**/*.md", "path": o}), ("Grep", {"pattern": "/etc/..", "path": o, "glob": "*.md"}), ("Write", {"file_path": o + "/zweit.json"}), ("Read", {"file_path": os.path.expanduser("~/.claude/skills/quality-review/SKILL.md")}), ("Bash", {"command": A + "auftrag"}), ("Bash", {"command": "~/.claude/venvs/auftragssystem/bin/python x.py > aus.txt"})): self.assertIsNone(z(t, **e), (t, e))

    def test_mehrere_blindordner(self):
        """Aus dem Klausurtest: Das Vorbereiten eines zweiten Ordners sperrte den Prüfer im ersten aus."""
        f, l = self.datei("blatt.md", "## Aufgabe 1\na) x\n"), self.datei("loesung.md", "## 1a\n42\n"); self.a("blatt", f); self.a("antwort", "A1.1", "--ort", l); ordner = lambda: json.load(open(self.t + "/akten/testsitzung.json"))["blind"]["ordner"]; z = lambda c: (self.hook("blind", agent_type="independent-verifier", tool_name="Bash", tool_input={"command": c}) or {"hookSpecificOutput": {}})["hookSpecificOutput"]
        self.a("blind", "vorbereiten"); a = ordner(); self.a("blind", "vorbereiten"); b = ordner(); self.assertNotEqual(a, b)
        for c in ("cd %s && ls" % a, "ls " + a, "cd %s && ls" % b, "python3 ~/.claude/skills/universal-task-completion/scripts/akte.py blind vorbereiten --daten %s 2>&1 | head -20" % f): self.assertNotIn("permissionDecision", z(c), c)
        self.assertIn("cd '%s'" % a, z("ls " + a)["updatedInput"]["command"]); self.assertEqual(z("cat " + l).get("permissionDecision"), "deny"); self.assertEqual(z("cd %s && cat %s" % (a, l)).get("permissionDecision"), "deny")

    def test_blindpruefung(self):
        f, l = self.datei("blatt.md", "## Aufgabe 1\na) x\n"), self.datei("loesung.md", "## 1a\n42\n"); self.a("blatt", f); self.a("antwort", "A1.1", "--ort", l); self.a("blind", "vorbereiten", "--daten", l, ok=False); self.a("blind", "vorbereiten")
        o = json.load(open(self.t + "/akten/testsitzung.json"))["blind"]["ordner"]; self.assertEqual(os.listdir(o), ["blatt.md"]); z = lambda t, **e: self.hook("blind", agent_type="independent-verifier", tool_name=t, tool_input=e)
        for t, e in (("Read", {"file_path": l}), ("Bash", {"command": "cd %s && cat %s" % (o, l)}), ("Bash", {"command": "cd %s/../ && ls" % o}), ("Bash", {"command": "python3 ~/.claude/skills/x/akte.py zeigen"}), ("Grep", {"pattern": "x"})): self.assertEqual(z(t, **e)["hookSpecificOutput"]["permissionDecision"], "deny", (t, e))
        for t, e in (("Read", {"file_path": o + "/blatt.md"}), ("Bash", {"command": "cd %s && python3 -c 'print(1/3)'" % o}), ("Write", {"file_path": o + "/zweit.json"})): self.assertIsNone(z(t, **e), (t, e))
        self.assertIsNone(self.hook("blind", agent_type="critical-reviewer", tool_name="Read", tool_input={"file_path": l})); self.assertIn("Blindprüfung", self.a("gate", ok=False)); self.a("blind", "abgeben", ok=False)
        open(o + "/zweit.json", "w").write('{"1a": 42}'); self.a("blind", "abgeben"); self.assertIsNone(z("Read", file_path=l))


class Hooks(Basis):
    def test_offen_einmal(self):
        self.a("punkte", "eins"); self.assertIn("A1 [NOT_STARTED]", self.hook()["reason"]); self.assertIsNone(self.hook())
        self.a("status", "A1", "ANALYZING"); self.assertIsNotNone(self.hook()); self.assertIsNone(self.hook(background_tasks=[{"id": 1}])); self.assertIsNone(self.hook(stop_hook_active=True))

    def test_gate_fehlt(self):
        self.a("punkte", "eins"); self.a("erledigt", "A1", "--beleg", "geprüft"); self.assertIn("Completion Gate fehlt", self.hook()["reason"]); self.a("schliessen"); self.assertIsNone(self.hook(last_assistant_message="Fertig."))

    def test_falscher_erfolg(self):
        self.a("punkte", "eins", "zwei"); self.a("erledigt", "A1", "--beleg", "geprüft"); self.a("entfaellt", "A2", "--grund", "Anlage 3 fehlt", "--art", "information"); self.assertIn("teilweise", self.a("schliessen"))
        self.assertIsNone(self.hook(last_assistant_message="A2 konnte ich nicht lösen, Anlage 3 fehlt.")); self.assertIn("Anlage 3 fehlt", self.hook(last_assistant_message="Alles vollständig erledigt!")["reason"])

    def test_unabhaengige_agenten_sehen_keine_antworten(self):
        self.a("punkte", "eins", "zwei"); self.a("antwort", "A1", "--ort", "chat", "--kurz", "42"); self.a("pruefung", "A1", "--ergebnis", "fehler", "--beleg", "Ergebnis 4711 falsch", "--von", "x")
        z = lambda t: self.hook("start", agent_type=t)["hookSpecificOutput"]["additionalContext"]
        self.assertNotIn("4711", z("execution-agent")); self.assertNotIn("4711", z("critical-reviewer")); self.assertIn("4711", z("refinement-agent")); self.assertIn("Probeauftrag", z("execution-agent"))

    def test_defekte_eingabe(self):
        r = subprocess.run(["/usr/bin/python3", HOOK, "stop"], input="kaputt", capture_output=True, text=True, env=self.env); self.assertEqual((r.returncode, r.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main(warnings="ignore")
