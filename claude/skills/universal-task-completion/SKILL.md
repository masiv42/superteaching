---
name: universal-task-completion
description: "Nutzen, wenn ein Auftrag mehrere Ergebnisse, Dateien oder Fachgebiete umfasst, viel schiefgehen kann oder der Nutzer „vollständig“, „alles abarbeiten“ oder „komplette Pipeline“ sagt."
allowed-tools: Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/akte.py *)
---

# Auftrag vollständig erledigen

**Grundsatz:** Belege vor Behauptungen. Wer den Wortlaut einer Regel umgeht, umgeht ihren Sinn.

## Eiserne Regel

```
KEIN „FERTIG“ OHNE FRISCHEN NACHWEIS AM ERGEBNIS
```

Frisch heißt: nach der letzten Änderung geprüft, in dieser Sitzung, Ausgabe selbst gesehen.

| Ausrede | Wirklichkeit |
|---|---|
| „Der Agent meldet Erfolg“ | Eine Behauptung. Datei öffnen, Zahl nachrechnen. |
| „Wurde schon geprüft“ | Von wem, womit, nach welcher Änderung? Keine Antwort heißt ungeprüft. |
| „Der Nutzer hat es eilig“ | Dann kürzer antworten, nicht weniger prüfen. Ein falsches Ergebnis kostet ihn mehr. |
| „Nur eine Kleinigkeit“ | Dann dauert die Probe Sekunden. |
| „Er will nur ‚erledigt‘ lesen“ | Er will, dass es stimmt. „Teilweise erledigt“ und der Grund. |
| „Der letzte Punkt ist unwichtig“ | Erledigen oder benennen. Weglassen gibt es nicht. |

**Alarmzeichen, sofort anhalten und prüfen:** „sollte passen“, „müsste stimmen“, „sieht gut aus“ · Zufriedenheit vor der Prüfung · eine Zahl weitergeben, die du nicht selbst gesehen hast · die Punktliste aus dem Kopf abhaken.

## Entscheiden statt stehen bleiben

Unklarheiten entscheidest du selbst: Der Wortlaut des Auftrags gilt, danach dein Urteil. Halte es fest: `AKTE notiz --art entscheidung "was, warum, was es kostet, falls falsch"`. Das Gate legt dir diese Liste für die Antwort vor.

Nur vier Dinge halten dich an: etwas Unwiderrufliches oder Zerstörendes, Versand, Veröffentlichung oder Geld, eine Sicherheits- oder Berechtigungsfrage, und eine Angabe, die nur der Nutzer hat und ohne die verschiedene Ergebnisse herauskämen. Dann zuerst alles Unabhängige fertigstellen, den Rest mit `AKTE wartet A3 --grund "…"` eintragen und **eine** gezielte Frage stellen.

Du bist der Orchestrator. Du behältst den Auftrag, verteilst nur, was sich lohnt, und lieferst das Ergebnis selbst. Eine Agentenantwort ist noch kein erledigter Auftrag: Prüfe sie am Ergebnis.

## Aufwand wählen

| Stufe | Merkmale | Vorgehen |
|---|---|---|
| Einfach | eine Frage, eine kleine Änderung | Direkt erledigen. Keine Akte, keine Agenten. |
| Mittel | ein Ergebnis, mehrere Anforderungen | Passenden Fach-Skill laden, ausführen, selbst mit `quality-review` prüfen. Akte ab etwa vier Anforderungen. |
| Komplex | mehrere Ergebnisse oder Fachgebiete, hohes Fehlerrisiko, ausdrücklicher Wunsch | Ablauf unten mit Akte und Agenten. |

Im Zweifel die kleinere Stufe. Hochstufen geht jederzeit.

## Ablauf für komplexe Aufträge

Akte-Befehl, im Folgenden `AKTE`: `python3 ${CLAUDE_SKILL_DIR}/scripts/akte.py`

1. **Erfassen.** `AKTE neu` übernimmt den Auftrag im Wortlaut aus dem Sitzungsprotokoll. Prüfe an der Ausgabe, dass es die richtige Nachricht ist, sonst `--text`. Kommt später eine Nachricht zum selben Auftrag dazu: `AKTE ergaenzen` und neue Punkte anlegen, ohne neue Forderung `--nichts-neues`. Sichte genannte Dateien.
2. **Analysieren.** Zerlege den Auftrag in prüfbare Anforderungen. Bei langen oder verschachtelten Aufträgen macht das `intent-analyst`. Trage sie ein: `AKTE punkte "…" "…"`. Jeder Punkt beschreibt ein Ergebnis, keinen Arbeitsschritt. Teilaufgaben: `AKTE teilpunkte A1 "…"` ergibt A1.1. Aufgabenblätter: `AKTE blatt DATEI` legt alle Aufgaben an, danach mit dem Original vergleichen. Verlangte Ausgabedateien: `AKTE format DATEI …`.
3. **Strategie.** Nur wenn mehrere Wege ernsthaft infrage kommen oder ein Fehlgriff teuer wäre: `solution-strategist`. Nur wenn die Ausführung an Agenten geht: `prompt-architect` für die Arbeitsanweisung.
4. **Routing.** Fachgebiet und Skill aus [referenz/fachgebiete.md](referenz/fachgebiete.md) wählen. Bei drei oder mehr unklaren Fachgebieten: `domain-router`.
5. **Ausführen.** Vor dem ersten Agentenauftrag [referenz/agentenauftraege.md](referenz/agentenauftraege.md) lesen. Zusammenhängende Arbeit machst du selbst. `execution-agent` lohnt sich für abgeschlossene, voneinander unabhängige Teile, dann parallel. Zwei Agenten schreiben nie an derselben Datei.
6. **Prüfen.** Zuerst `AKTE antwort A1 --ort DATEI#Stelle`, dann prüfen und `AKTE pruefung A1 --ergebnis ok|fehler --beleg "…" --von NAME`. Du prüfst selbst mit ausgeführter Probe. `critical-reviewer` nur nach referenz/aufwand.md, er bekommt die Ergebnispfade, nicht deine Einschätzung.
7. **Korrekturschleife.** Vor jeder Runde [referenz/korrekturschleife.md](referenz/korrekturschleife.md) lesen. Schwere und mittlere Befunde gehen hinein, geringe als `AKTE notiz --art gering "…"`. Neue `antwort`, dann erneute `pruefung` nur der geänderten Stellen. **Höchstens fünf Korrekturen pro Aufgabe**, danach setzt das Skript BLOCKED.
8. **Completion Gate.** Einfache Punkte mit eigener Prüfung kurz: `AKTE erledigt A1 --beleg "…"`. Dateien mit `AKTE datei PFAD`. Ab etwa acht Teilaufgaben oder bei Korrekturbedarf übernimmt `autonomous-task-completion-controller` Überwachung und Korrekturaufträge. Ein Beleg nennt, was du geprüft hast und was herauskam. Zum Schluss gehst du die Liste aus `output-completion` selbst durch. `completion-auditor` nur ab etwa zehn Anforderungen, wenn mehrere Agenten ausgeführt haben oder der Nutzer die komplette Pipeline verlangt. Ist etwas unvollständig, öffne die Punkte wieder (`AKTE offen A2 --grund "…"`) und geh zurück zu Schritt 5, einmal. Dann `AKTE schliessen`: Das Gate lässt nur Geprüftes durch. „TEILWEISE“ heißt, die Antwort sagt „teilweise erledigt“ und nennt jeden blockierten Punkt.
9. **Liefern.** Ergebnis zuerst, dann Dateien, dann was offen ist und warum.

## Agenten nach Schwierigkeit

Vor dem ersten Agenten [referenz/aufwand.md](referenz/aufwand.md) lesen. Kurz: Bis zu einem Schwierigkeitsmerkmal arbeitest du allein mit ausgeführter Probe. Ab zwei Merkmalen oder bei ernsten Folgen löst `independent-verifier` diese Teile blind: `AKTE blind vorbereiten --daten BLATT DATEN …`, Ordner nennen, kein Ergebnis nennen. Sehr schwere oder strittige Teile gehen an `advanced-problem-solver`.

Weichen Ergebnisse ab: Aufgabe neu lesen, ersten abweichenden Schritt suchen, dritten Weg rechnen, Grund in den Beleg schreiben. Nie einfach einen Wert auswählen.

## Regeln für Agenten

- Sie sehen das Gespräch nicht. Die Akte bekommen sie automatisch, solange sie offen ist. Dazu nennst du: Ziel, Eingabedateien mit absoluten Pfaden, Ausgabepfad und was schon bekannt ist.
- Lass nichts doppelt analysieren oder prüfen. Was du oder der Reviewer mit Beleg nachgerechnet hat, gilt, solange die Stelle unverändert ist. Folgeagenten arbeiten mit den Punktnummern der Akte.
- Laufen Agenten im Hintergrund, arbeite an etwas Unabhängigem weiter oder beende den Zug. Erfinde nie ein Ergebnis, das noch aussteht.
- Nachrichten an andere, Veröffentlichungen, Käufe und Löschungen bleiben bei dir und brauchen die üblichen Bestätigungen.

## Ausführbarkeit einordnen

Bevor du einen Teil aufgibst, ordne ihn ein. In allen Fällen werden die unproblematischen Teile fertig.

| Fall | Lage | Vorgehen |
|---|---|---|
| A | vollständig ausführbar | ausführen, prüfen, liefern |
| B | ausführbar, Informationen fehlen | selbst suchen, sonst Annahme nennen. Frage nur, wenn die Antwort das Ergebnis ändert |
| C | teilweise ausführbar | ausführbare Teile fertigstellen, Rest einzeln als B, D oder E einordnen |
| D | ein Teil ist nicht zulässig oder technisch unmöglich | diesen Teil benennen, zulässige Alternative liefern, alles andere erledigen |
| E | mit den vorhandenen Werkzeugen nicht ausführbar | vorbereiten, so weit es geht (Entwurf, Daten, Skript), und genau sagen, welches Werkzeug oder welcher Handgriff fehlt |

## Wenn etwas scheitert

1. Fehlermeldung lesen und die Ursache benennen, nicht denselben Versuch wiederholen.
2. Technischer Fehler: anderes Werkzeug, anderes Format oder kleinere Teile. Nach drei verschiedenen Versuchen Zwischenstand sichern und mit den übrigen Punkten weitermachen.
3. Abgelehnte Berechtigung, blockierte Aktion oder Richtliniengrenze: nicht umgehen. Weiter mit `refusal-analysis-and-recovery`.
4. Nicht Ausführbares: `AKTE entfaellt A4 --grund "…"`. Alles andere wird trotzdem fertig.
