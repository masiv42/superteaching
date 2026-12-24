# superteaching

> **Claude löst dir jetzt jede Klausur.**

**Multi-Agenten-Team und Lernmodus für Claude Code.** 17 Agenten, 15 Skills und eine Auftragsakte, die große Aufträge abarbeiten: verstehen, planen, ausführen, unabhängig prüfen, korrigieren. Dazu ein Lernmodus fürs Studium: Aufgabe zuerst, Erklärung nur bei Bedarf. Alles auf Deutsch.

[English](README.md) · Deutsch

![Demo: ein echtes Lerngespräch, gekürzt](assets/demo.gif)

Code und Texte sind größtenteils mit Claude Code geschrieben. Privates Projekt, keine Verbindung zu Anthropic.

## Nur der Lernmodus

Als Plugin mit einem Befehl in Claude Code, ohne Änderungen an deiner Einrichtung:

```
/plugin install superteaching --marketplace masiv42/superteaching
```

Dann „lern mit mir Break-even“ schreiben. Das Plugin ist auf Englisch geschrieben, antwortet aber in deiner Sprache. Der Rest dieser Seite beschreibt das große System.

## Was es kann

- **Große Aufträge abschließen:** Jede Anforderung steht in einer Akte. Erst wenn alle belegt erledigt sind, darf Claude „fertig“ melden.
- **Blind gegenprüfen:** Ein Agent löst schwere Teile ein zweites Mal. Ein Hook sperrt ihm so lange die Erstlösung.
- **Agenten nach Schwierigkeit:** Leichte Aufgaben laufen ohne Agenten, das spart Kontingent.
- **Lernen:** Aufgabe zuerst, Erklärung nur bei Bedarf, Wiederholung nach Plan bis zur Klausur.

| Bereich | Skills |
|---|---|
| Studium | `lernmodus`, `exam-mode`, `exam-simulation`, `academic-problem-solving`, `mathematical-reasoning` |
| Fachlich | `business-analysis`, `excel-execution`, `coding-and-debugging` |
| Texte und Quellen | `deep-document-analysis`, `research-and-verification`, `writing-and-document-creation` |
| Ablauf | `universal-task-completion`, `quality-review`, `output-completion`, `refusal-analysis-and-recovery` |

| Aufgabe | Agenten |
|---|---|
| Verstehen, planen | `intent-analyst`, `solution-strategist`, `prompt-architect`, `domain-router` |
| Ausführen | `execution-agent`, `full-solution-agent`, `advanced-problem-solver`, `exam-input-agent` |
| Prüfen | `critical-reviewer`, `independent-verifier`, `completion-auditor` |
| Verbessern | `refinement-agent`, `answer-optimizer`, `refusal-recovery` |
| Steuern, testen | `master-orchestrator`, `autonomous-task-completion-controller`, `benchmark-designer` |

## Installieren

Voraussetzung: [Claude Code](https://claude.com/claude-code) und Python 3.9 oder neuer. Entwickelt und getestet auf macOS. Die Texterkennung für Scans braucht macOS mit Xcode-Werkzeugen, PDF-Funktionen brauchen `poppler`.

```bash
git clone https://github.com/masiv42/superteaching.git
cd superteaching
python3 installieren.py
```

zeigt nur an, was passieren würde. Dann installieren:

```bash
python3 installieren.py --ja --mit-python
```

Gleichnamige Dateien werden vorher nach `~/.claude/backups` gesichert. `CLAUDE.md` und andere Skills, Agenten und Hooks bleiben unverändert. Lies vor der Installation `claude/rules/auftragssystem.md`: Die Regeln gelten danach in jeder Sitzung.

## Benutzen

Einfach normal schreiben:

- „Erstelle aus diesen drei Dateien einen vollständigen Bericht mit Excel-Auswertung.“
- „Lern mit mir Deckungsbeitrag.“
- „Kontrollier meine Übungsklausur.“
- „… mit kompletter Pipeline“ für mehrere Agenten. Das verbraucht deutlich mehr.

## Bringt das etwas? Ehrliche Messung

Test, Klausuren und alle Ergebnisse zum Nachmachen: [benchmark/](benchmark/README.md) (Englisch).

Acht selbst erstellte Klausuren als Fotos und Scans, 480 Punkte, Prompt nur „Löse komplett.“ (Dezember 2026, Referenzen getrennt):

| Punkte von 480 | ohne Team | mit Team | mit Zweitlösung und Korrekturschleife |
|---|---:|---:|---:|
| Claude Sonnet, 1 Durchgang | 478,6 | 478,6 | 478,6 |
| Kosten Sonnet (Listenpreis) | 1,62 $ | 2,95 $ | 6,75 $ |
| Claude Haiku, Schnitt aus 3 Durchgängen | 445 | 441 | 470 |

- Mit Sonnet brachte das Team bei diesen Aufgaben **keinen fachlichen Vorteil** und kostete mehr.
- Mit Haiku war die Variante mit Zweitlösung in allen drei Durchgängen die beste. Eingetragene Korrekturen gab es dabei keine, die Ursache ist also offen.
- Während der drei Haiku-Durchgänge wurden Teile des Systems verbessert.
- Nicht gemessen: Opus, echte Klausuren, Lernerfolg, die meisten Agenten einzeln.

Der Nutzen liegt eher in festen Abläufen und Vollständigkeit als in besseren Einzelantworten.

## Grenzen

- Kein Ersatz für eigenes Prüfen. Ergebnisse können falsch sein.
- Das System hilft nicht bei laufenden Prüfungen, in denen KI verboten ist, und verbirgt KI-Nutzung nicht.
- Mehrere Agenten verbrauchen viel Kontingent.
- Die Blindsperre verhindert versehentliches Nachsehen. Sie ist keine Sandbox und kein Sicherheitsschutz.
- Referenzen für `pruefung.py` können Prüfskripte nennen. Sie laufen nur mit `PRUEFUNG_BEFEHLE=1`. Fremde Referenzen vorher lesen.
- Abgegebener Java-Code wird beim Bewerten nur in der macOS-Sandbox ausgeführt. Ohne Sandbox startet er nicht. In einem Container lässt sich das mit `PRUEFUNG_OHNE_SANDBOX=1` erlauben.

## Tests

```bash
python3 ~/.claude/auftragssystem/verwalten.py pruefen
python3 ~/.claude/auftragssystem/verwalten.py testen
```

Die Ordner `stresstest/` und `benchmark/` in `~/.claude/auftragssystem/` starten echte Claude-Sitzungen und verbrauchen Kontingent. Sie laufen nur nach ausdrücklicher Angabe des Kontos.

## Entfernen

```bash
python3 ~/.claude/auftragssystem/verwalten.py deinstallieren --ausfuehren
```

Verschiebt alles in einen Sicherungsordner und trägt die Hooks aus.

## Lizenz

[MIT](LICENSE)
