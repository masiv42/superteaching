#!/usr/bin/env python3
"""Verwaltung des Auftragssystems.

  verwalten.py pruefen                      Selbsttest, ändert nichts
  verwalten.py testen                       Tests für Akte, Gate, Hooks und Bewertung
  verwalten.py hooks-an | hooks-aus         Hooks in settings.json ein- oder austragen
  verwalten.py deinstallieren               zeigt, was entfernt würde
  verwalten.py deinstallieren --ausfuehren  verschiebt alles in ~/.claude/backups
"""
import json, os, re, shutil, subprocess, sys, time

C = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
HOOK = os.path.join(C, "auftragssystem", "hook.py")
MARKE = "auftragssystem/hook.py"
AGENTEN = ["master-orchestrator", "intent-analyst", "prompt-architect", "solution-strategist", "domain-router",
           "execution-agent", "critical-reviewer", "refinement-agent", "refusal-recovery", "completion-auditor",
           "autonomous-task-completion-controller", "independent-verifier", "advanced-problem-solver", "benchmark-designer",
           "exam-input-agent", "full-solution-agent", "answer-optimizer"]
SKILLS = ["universal-task-completion", "deep-document-analysis", "academic-problem-solving", "mathematical-reasoning",
          "business-analysis", "excel-execution", "coding-and-debugging", "research-and-verification",
          "writing-and-document-creation", "refusal-analysis-and-recovery", "quality-review", "output-completion", "exam-simulation", "exam-mode", "lernmodus", "aufgaben-loesen"]
TEILE = ["rules/auftragssystem.md", "agents/auftragssystem"] + ["skills/" + s for s in SKILLS] + ["venvs/auftragssystem", "auftragssystem"]
SETTINGS = os.path.join(C, "settings.json")


def eintraege():
    def h(art, text):
        return {"type": "command", "command": "[ ! -f '%s' ] || /usr/bin/python3 '%s' %s" % (HOOK, HOOK, art), "timeout": 10, "statusMessage": text}
    return {"Stop": {"hooks": [h("stop", "Auftragsakte prüfen")]},
            "SubagentStart": {"matcher": "|".join(AGENTEN), "hooks": [h("start", "Auftragsakte übergeben")]}}


def settings_lesen():
    with open(SETTINGS, encoding="utf-8") as f:
        return json.load(f)


def settings_schreiben(d):
    sicherung = os.path.join(C, "backups", "settings-vor-auftragssystem-%s.json" % time.strftime("%Y%m%d-%H%M%S"))
    os.makedirs(os.path.dirname(sicherung), exist_ok=True)
    basis, n = sicherung[:-5], 1
    while os.path.exists(sicherung):
        n += 1; sicherung = "%s-%d.json" % (basis, n)
    shutil.copy2(SETTINGS, sicherung)
    tmp = SETTINGS + ".tmp-auftragssystem"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2); f.write("\n")
    shutil.copymode(SETTINGS, tmp)
    with open(tmp, encoding="utf-8") as f:
        json.load(f)
    os.replace(tmp, SETTINGS)
    print("settings.json geändert, Sicherung: " + sicherung)


def ohne_eigene(d):
    for ereignis in list(d.get("hooks", {})):
        gruppen = []
        for g in d["hooks"][ereignis]:
            rest = [h for h in g.get("hooks", []) if MARKE not in h.get("command", "")]
            if len(rest) == len(g.get("hooks", [])): gruppen.append(g)
            elif rest: gruppen.append(dict(g, hooks=rest))
        if gruppen: d["hooks"][ereignis] = gruppen
        else: del d["hooks"][ereignis]
    return d


def hooks_an():
    d = ohne_eigene(settings_lesen())
    for ereignis, gruppe in eintraege().items():
        d.setdefault("hooks", {}).setdefault(ereignis, []).append(gruppe)
    settings_schreiben(d)


def kopf(datei):
    with open(datei, encoding="utf-8") as f:
        m = re.match(r"---\n(.*?)\n---\n", f.read(), re.S)
    return m.group(1) if m else ""


def pruefen():
    fehler, ok = [], 0

    def test(name, bedingung, hinweis=""):
        nonlocal ok
        if bedingung: ok += 1
        else: fehler.append(name + (": " + hinweis if hinweis else ""))

    test("Regel", os.path.isfile(os.path.join(C, "rules/auftragssystem.md")))
    regel = open(os.path.join(C, "rules/auftragssystem.md"), encoding="utf-8").read() if not fehler else ""
    for a in AGENTEN:
        f = os.path.join(C, "agents/auftragssystem", a + ".md")
        k = kopf(f) if os.path.isfile(f) else ""
        test("Agent " + a, "name: " + a in k and "description:" in k, "fehlt oder Kopf fehlerhaft")
        for s in re.findall(r"^  - (\S+)", k, re.M):
            test("Agent %s lädt %s" % (a, s), os.path.isfile(os.path.join(C, "skills", s, "SKILL.md")))
        if a != "master-orchestrator": test("Regel nennt Agent " + a, "`%s`" % a in regel)
    for s in SKILLS:
        f = os.path.join(C, "skills", s, "SKILL.md")
        k = kopf(f) if os.path.isfile(f) else ""
        test("Skill " + s, "name: " + s in k and "description:" in k, "fehlt oder Kopf fehlerhaft")
        test("Regel nennt Skill " + s, "`%s`" % s in regel)
    for name in ("Stop", "SubagentStart"):
        try: treffer = json.dumps(settings_lesen().get("hooks", {}).get(name, [])).count(MARKE)
        except (OSError, ValueError): treffer = 0
        test("Hook " + name, treffer >= 1, "nicht eingetragen, siehe hooks-an")
    r = subprocess.run(["/usr/bin/python3", HOOK, "stop"], input='{"session_id":"selbsttest"}', capture_output=True, text=True, timeout=10)
    test("Hook läuft", r.returncode == 0 and not r.stdout and not r.stderr, r.stderr[:200])
    py = os.path.join(C, "venvs/auftragssystem/bin/python")
    r = subprocess.run([py, "-c", "import openpyxl, reportlab"], capture_output=True, text=True) if os.path.exists(py) else None
    if r is None: print("Hinweis, Python-Umgebung fehlt: installieren.py --mit-python legt sie an (für Excel und PDF)")
    else: test("Python-Umgebung", r.returncode == 0)
    if r is not None:
        q = "import importlib.util as u;print(','.join(m for m in ['sympy','numpy','scipy','pandas','docx','pdfplumber'] if not u.find_spec(m)))"
        fehlt = subprocess.run([py, "-c", q], capture_output=True, text=True).stdout.strip()
        if fehlt: print("Hinweis, optionale Python-Pakete fehlen: " + fehlt)
    for w in ("pdfinfo", "pdftotext", "pdftoppm", "textutil"):
        if shutil.which(w): ok += 1
        else: print("Hinweis, Werkzeug fehlt: " + w)
    if not os.path.exists("/Applications/LibreOffice.app/Contents/MacOS/soffice"):
        print("Hinweis, LibreOffice fehlt: Excel-Prüfung läuft mit eingebautem Formelrechner")
    print("%d Prüfungen bestanden, %d fehlgeschlagen" % (ok, len(fehler)))
    for f in fehler: print("  FEHLER " + f)
    return 1 if fehler else 0


def deinstallieren(ausfuehren):
    da = [t for t in TEILE if os.path.exists(os.path.join(C, t))]
    print("Entfernt werden die beiden Hook-Einträge und:")
    for t in da: print("  " + os.path.join(C, t))
    if not ausfuehren:
        print("Noch nichts geändert. Zum Ausführen: deinstallieren --ausfuehren"); return
    ziel = os.path.join(C, "backups", "auftragssystem-entfernt-" + time.strftime("%Y%m%d-%H%M%S"))
    settings_schreiben(ohne_eigene(settings_lesen()))
    for t in da:
        n = os.path.join(ziel, t); os.makedirs(os.path.dirname(n), exist_ok=True)
        shutil.move(os.path.join(C, t), n)
    print("Verschoben nach %s. Dieser Ordner kann gelöscht werden." % ziel)


if __name__ == "__main__":
    b = sys.argv[1] if len(sys.argv) > 1 else ""
    if b == "pruefen": sys.exit(pruefen())
    elif b == "testen":
        o = os.path.join(C, "auftragssystem")
        klassen = re.findall(r"^class (\w+)\(Basis\)", open(os.path.join(o, "test_akte.py"), encoding="utf-8").read(), re.M)
        laeufe = [(k, subprocess.Popen(["/usr/bin/python3", os.path.join(o, "test_akte.py"), k], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)) for k in klassen]
        if os.path.exists(os.path.join(C, "venvs/auftragssystem/bin/python")): laeufe.append(("Bewertung", subprocess.Popen(["/usr/bin/python3", os.path.join(o, "stresstest/test_stresstest.py")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)))
        laeufe.append(("Lernstand", subprocess.Popen(["/usr/bin/python3", "-W", "ignore", os.path.join(o, "test_lernstand.py")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)))
        if len(laeufe) == len(klassen) + 1: print("Bewertung  übersprungen, Python-Umgebung fehlt (installieren.py --ja --mit-python)")
        code = 0
        for k, r in laeufe:
            aus = r.communicate()[0]; code |= r.returncode; n = re.search(r"Ran (\d+) test", aus)
            print("%-10s %s Tests, %s" % (k, n.group(1) if n else "?", "alle bestanden" if not r.returncode else "FEHLER\n" + aus[-1500:]))
        sys.exit(code)
    elif b == "hooks-an": hooks_an()
    elif b == "hooks-aus": settings_schreiben(ohne_eigene(settings_lesen()))
    elif b == "deinstallieren": deinstallieren("--ausfuehren" in sys.argv[2:])
    else: print(__doc__)
