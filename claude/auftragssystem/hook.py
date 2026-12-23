#!/usr/bin/env python3
"""Hooks des Auftragssystems. Aufruf: hook.py stop | hook.py start

stop:  hält Claude auf, wenn Aufgaben offen sind, das Completion Gate noch nicht
       gelaufen ist oder ein teilweiser Abschluss verschwiegen wird.
       Höchstens einmal pro Aktenstand.
blind: sperrt dem independent-verifier alles außerhalb des Blindordners, bis er seine
       eigene Lösung abgegeben hat (PreToolUse, im Agenten eingetragen).
       Das verhindert versehentliches Nachsehen. Es ist keine Sandbox: Wer Befehle
       absichtlich verschleiert, kommt daran vorbei.
start: gibt den Agenten des Auftragssystems die Akte im Wortlaut mit. Wer unabhängig
       lösen oder prüfen soll, bekommt sie ohne bisherige Antworten und Prüfungen.
Jeder Fehler endet mit Exit 0: Ein defekter Hook blockiert nie.
"""
import hashlib, json, os, re, sys

BASIS = os.environ.get("AUFTRAGSSYSTEM_HOME") or os.path.expanduser("~/.claude/auftragssystem")
SKRIPTE = os.path.expanduser("~/.claude/skills/universal-task-completion/scripts")
GRENZE = 9500  # Claude Code kürzt additionalContext bei 10.000 Zeichen
UNABHAENGIG = ("execution-agent", "critical-reviewer", "independent-verifier", "advanced-problem-solver")


def main():
    art = sys.argv[1]
    ein = json.load(sys.stdin)
    sitzung = ein.get("session_id", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{4,80}", sitzung):
        return
    datei = os.path.join(BASIS, "akten", sitzung + ".json")
    if not os.path.isfile(datei):
        return
    sys.path.insert(0, SKRIPTE)
    sys.dont_write_bytecode = True
    from akte import FERTIG, angleichen, blaetter, darstellen
    with open(datei, encoding="utf-8") as f:
        akte = angleichen(json.load(f))

    if art == "blind":
        b = akte.get("blind") or {}
        if ein.get("agent_type") != "independent-verifier" or b.get("status") == "abgegeben": return
        e, alle = ein.get("tool_input") or {}, [x for x in [b.get("ordner", "")] + b.get("fruehere", []) if x]; o = next((x for x in alle if x in json.dumps(ein.get("tool_input") or {})), alle[0] if alle else "")
        # Skripte und das Python der Umgebung sind Werkzeug. Letzteres ist ein Verweis, deshalb auch der Pfad ohne Auflösung.
        werkzeug = [os.path.expanduser("~/.claude/skills/"), os.path.expanduser("~/.claude/venvs/")]
        def frei(p):
            p = os.path.normpath(os.path.expanduser(p)); return any((os.path.realpath(p) + "/").startswith(x + "/") for x in alle) or any(p.startswith(x) for x in werkzeug)
        im_ordner = lambda p: any((os.path.realpath(os.path.expanduser(p)) + "/").startswith(x + "/") for x in alle)
        neu, w = None, ein.get("tool_name")
        if w == "Bash":
            c = e.get("command", ""); erlaubt = bool(re.fullmatch(r"[ \t]*python3 (?:~|%s)/\.claude/skills/universal-task-completion/scripts/akte\.py (blind (vorbereiten|abgeben)|auftrag)\b[^;&|<>`$\r\n]*(2>&1)?[ \t]*(\|[ \t]*(head|tail)( -n?[ \t]*\d+)?)?[ \t]*" % re.escape(os.path.expanduser("~")), c.rstrip("\n")))
            if not erlaubt and o:
                pfade = re.findall(r"(?<![\w.)<])(?:~|/)[\w.~/+-]{3,}", c); programme = ("/usr/bin/", "/bin/", "/usr/local/bin/", "/opt/homebrew/bin/", "/dev/", "/Applications/Google Chrome.app/", "/System/Library/Fonts/")
                # Pfad ist, was mit ~ beginnt oder dessen erster Teil im Hauptverzeichnis existiert. Erlaubt ist nur die Liste, nicht umgekehrt.
                fremd = [p for p in pfade if (p[0] == "~" or os.path.exists("/" + p.split("/")[1])) and not frei(p) and not os.path.normpath(p).startswith(programme)]
                aus = r"(?<![\w.)<])/[A-Za-z][\w./-]*[*?\[]|\.\.(/|\s|$|[\"'])|\$\{?(HOME|OLDPWD|TMPDIR)|~(\s|$|;|&)|\bcd\s+-|\bcd\s*($|[;&|])|\bpushd\b|\bpopd\b|\b(ls|cd|find|cat|grep|rg|tree|du)\b[^\n;&|]*\s/(\s|$)|expanduser|Path\.home|/akten/|akte\.py (?!blind (vorbereiten|abgeben|--help)|auftrag)"
                schreibt = r">\s*[\"']?(~|/)[^\s]*\.claude|\b(cp|mv|rm|tee|ln|install|chmod|touch|mkdir|sed\s+-i|patch|rsync)\b[^\n;&|]*\.claude/"  # Werkzeuge lesen und ausführen, nie ändern
                erlaubt = not fremd and not re.search(aus, c) and not re.search(schreibt, c)
                if erlaubt and not re.match(r"\s*cd\s+[\"']?" + re.escape(o) + r"(?![\w-])", c): neu = {**e, "command": "cd '%s' && { %s\n}" % (o, c)}  # läuft dort, wo die Erstlösung nicht liegt
        else:
            ort = e.get("file_path") or e.get("path") or ""; muster = str(e.get("pattern", "") if w == "Glob" else e.get("glob", ""))
            erlaubt = bool(ort) and (im_ordner(ort) if w == "Write" else frei(ort)) and not re.search(r"(^|[{,\s])[/~]|\.\.", muster)
        if not erlaubt:
            grund = "Blindprüfung: Bis zur eigenen Lösung ist nur der Blindordner %s zugänglich, auch für Zwischenbilder und Skripte (nicht /tmp). Danach akte.py blind abgeben, dann ist die Erstlösung frei." % o if o else "Es ist keine Blindprüfung vorbereitet. Führe zuerst allein diesen Befehl aus: python3 ~/.claude/skills/universal-task-completion/scripts/akte.py blind vorbereiten --daten AUFGABENDATEI(EN). Nur Aufgaben und Ausgangsdaten angeben, keine Lösung."
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": grund}}, ensure_ascii=False))
        elif neu: print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": neu}}, ensure_ascii=False))
        return

    if art == "start":
        if akte.get("status") != "offen":
            return
        belege = ein.get("agent_type") not in UNABHAENGIG
        text = darstellen(akte, None, belege)
        if len(text) > GRENZE:
            kurz = len(darstellen(akte, None, False)) - len(akte["auftrag"])
            text = darstellen(akte, max(GRENZE - kurz - 300, 1500), False)
            if len(text) > GRENZE: text = text[:GRENZE - 200] + "\n[… gekürzt]"
            belege = False
        if ein.get("agent_type") == "independent-verifier" and akte.get("blind"): text += "\nBlindordner: " + akte["blind"]["ordner"]
        if ein.get("agent_type") in UNABHAENGIG:
            text += "\nVollständiger Wortlaut: python3 ~/.claude/skills/universal-task-completion/scripts/akte.py auftrag --sitzung " + sitzung
            text += "\nBisherige Antworten und Prüfungen sind hier absichtlich weggelassen. Bilde dir zuerst ein eigenes Ergebnis."
        else:
            text += "\nAktendatei: " + datei
        if not belege and ein.get("agent_type") not in UNABHAENGIG:
            text += "\nAntworten und Prüfungen stehen nur in der Aktendatei."
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": text}}, ensure_ascii=False))
        return

    if ein.get("stop_hook_active") or ein.get("background_tasks"):
        return
    b = blaetter(akte)
    offen = [p for p in b if p["status"] not in FERTIG]
    antwort = ein.get("last_assistant_message") or ""
    if akte.get("status") == "offen" and offen:
        grund = ("Offene Aufgaben in der Auftragsakte (%d): %s. Bearbeite sie jetzt. Was schon fertig ist, trägst du mit antwort und pruefung ein. "
                 "Was auf den Nutzer wartet oder nicht ausführbar ist, trägst du mit wartet oder entfaellt und Grund ein und nennst es in der Antwort. "
                 "Fehlt dir nur noch das Ergebnis eines Agenten, der eben fertig wurde, beende den Zug einfach: Es wird gleich zugestellt, "
                 "und dieser Hinweis kommt nicht noch einmal." % (len(offen), "; ".join("%s [%s] %s" % (p["id"], p["status"], p["text"][:90]) for p in offen[:12])))
    elif akte.get("status") == "offen" and b:
        grund = "Alle Aufgaben haben einen Endstatus, aber das Completion Gate fehlt. Führe akte.py schliessen aus und richte die Antwort nach dem Ergebnis."
    elif akte.get("abschluss") == "teilweise" and antwort and not re.search(r"teilweise|unvollständig|nicht vollständig|nicht (erledigt|möglich|ausführbar|gemacht|erstellt|beantwort|lösbar|bearbeit|lösen|berechn)|noch offen|offen (ist|sind|bleib|geblieben)|offen:|blockiert", re.sub(r"nichts? (mehr |ist |bleibt )*offen", "", antwort, flags=re.I), re.I):
        grund = "Die Akte wurde nur teilweise abgeschlossen, die Antwort sagt das nicht. Schreib „teilweise erledigt“ und nenne diese Punkte mit Grund: " + "; ".join("%s: %s" % (p["id"], p.get("grund", "")) for p in b if p["status"] == "BLOCKED")
    else:
        return
    stand = hashlib.sha256((json.dumps(akte["punkte"], sort_keys=True) + akte["status"]).encode()).hexdigest()
    merker = datei[:-5] + ".gemeldet"
    if os.path.isfile(merker) and open(merker).read() == stand:
        return
    with open(merker, "w") as f:
        f.write(stand)
    print(json.dumps({"decision": "block", "reason": grund}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # fail-open
        print("auftragssystem-hook: %s" % e, file=sys.stderr)
    sys.exit(0)
