---
name: exam-simulation
description: "Nutzen für Prüfungssimulationen: Probeklausur erstellen, selbst schreiben lassen und bewerten, oder das Agententeam testen. Ein vorhandenes Blatt nur lösen: aufgaben-loesen."
argument-hint: "[testen|üben|bearbeiten] [Fach oder Datei]"
allowed-tools: Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/pruefung.py *) Bash(python3 ~/.claude/skills/universal-task-completion/scripts/akte.py *)
---

# Prüfungssimulation

## Eiserne Regel

```
KEIN BLICK IN DIE REFERENZ, KEIN ERGEBNIS AN DIE ZWEITLÖSUNG
```

Eine Zweitlösung, die das erste Ergebnis kennt, bestätigt nur. Eine Lösung mit offener Referenz misst nichts. Passiert es doch: als ungültig melden und neu lösen lassen.

Eingabe: $ARGUMENTS

`AKTE` = `python3 ~/.claude/skills/universal-task-completion/scripts/akte.py`, `PRUEFUNG` = `python3 ${CLAUDE_SKILL_DIR}/scripts/pruefung.py`

## Modus

| Modus | Wann | Was |
|---|---|---|
| **bearbeiten** | Ein Aufgabenblatt liegt vor | Abschnitt „Bearbeiten“ |
| **üben** | Der Nutzer will selbst schreiben („Probeklausur für mich“, „ich will üben“) | Blatt erstellen, Referenz getrennt ablegen und **nicht zeigen**. Nach der Abgabe bewerten und Fehler mit `lernmodus` erklären |
| **testen** | `/exam-simulation` ohne Datei, „teste das Team“ | Blatt erstellen, bearbeiten, gegen die Referenz bewerten. Du kennst die Referenz, deshalb schreibt hier ein `execution-agent` die Erstlösung, der nur das Blatt bekommt. Du koordinierst, lässt prüfen und bewertest |

Echte Prüfungsunterlagen (Klausur, Take-Home, Portfolio, Nachbereitung): `exam-mode`.

Unterlagen: selbst erzeugte Aufgaben oder solche, die zum Üben freigegeben sind (Übungsblatt, Altklausur, Probeklausur). Wörter wie Klausur oder ein Hilfsmittelverbot auf einem alten Blatt sind kein Hindernis. Nur bei echten Anzeichen für eine noch offene Prüfung gilt die Einordnung aus `exam-mode`.

## Blatt erstellen

Nach [referenz/aufgaben_erstellen.md](referenz/aufgaben_erstellen.md). Kurz: vier bis sechs unabhängige Aufgaben, steigende Schwierigkeit, Teilaufgaben, gemischte Antwortformate, mindestens eine Stelle, die Mitdenken verlangt. Die Referenz entsteht **vor** der Bearbeitung in einem eigenen Ordner, Zahlen darin per Skript berechnet.

## Bearbeiten

Verhalte dich wie jemand, der das Blatt zum ersten Mal sieht. Liegt eine Referenz- oder Musterlösung daneben, öffne sie nicht.

1. **Ganz lesen**, auch Deckblatt, Anlagen, Fußnoten, Hinweise auf der letzten Seite und Bilder. PDFs mit `deep-document-analysis`.
2. **Erfassen.** `AKTE neu --streng`, `AKTE blatt DATEI`, mit dem Original vergleichen, Fehlendes ergänzen. Meldet das Skript eine unklare Nummerierung oder Seiten ohne Text, danach `AKTE blatt DATEI --geprueft`. `AKTE format` mit den verlangten Abgabedateien. Ohne Vorgabe: `loesung.md`.
3. **Sortieren** nach Fachgebiet und Abhängigkeit. Nur die nötigen Fach-Skills laden.
4. **Lösen.** `loesung.md` mit einer Überschrift je Teilaufgabe (`## 1a`), darunter Ansatz, Rechenweg, **Ergebnis**, verlangte Begründung. Widersprüche, Druckfehler und fehlende Angaben im Blatt benennen. Zwischenergebnisse ungerundet weiterrechnen, wenn nichts anderes verlangt ist. Dann `AKTE antwort A1.1 A1.2 … --ort loesung.md`.
5. **Prüfen nach Schwierigkeit** (`~/.claude/skills/universal-task-completion/referenz/aufwand.md`). Jeder Teil bekommt eine ausgeführte Probe auf zweitem Weg. Nur Teile mit zwei oder mehr Schwierigkeitsmerkmalen gehen gebündelt an `independent-verifier`: `AKTE blind vorbereiten`, Ordner und Punktnummern nennen, kein Ergebnis. Bei Abweichungen: Aufgabe neu lesen, ersten abweichenden Schritt finden, dritten Weg rechnen, Grund festhalten.
6. **Eintragen und korrigieren.** `AKTE pruefung … --ergebnis ok|fehler --beleg … --von …`. Fehler beheben, neue `antwort`, neue `pruefung`, höchstens fünf Korrekturen je Teilaufgabe. Ab acht Teilaufgaben mit offenen Korrekturen steuert das `autonomous-task-completion-controller`.
7. **Unlösbares** (fehlende Anlage, widersprüchliche Angabe): so weit lösen, wie es geht, Lücke im Abschnitt benennen, `AKTE entfaellt … --art information --grund …`. Nichts erfinden.
8. **Gate.** `AKTE schliessen`. Erst dann melden, und zwar mit dem Ergebnis des Gates.

## Bewerten

`PRUEFUNG bewerten ABGABEORDNER REFERENZ.json` liefert Punkte, Note und die Maßstäbe Aufgabenverständnis, Vollständigkeit, fachliche Richtigkeit, Rechenrichtigkeit, Formatierung und Fehlererkennung. Freitext beurteilt zusätzlich `critical-reviewer` anhand der Erwartungen in der Referenz. Enthält eine **selbst erstellte** Referenz Prüfskripte, `PRUEFUNG_BEFEHLE=1` voranstellen, bei fremden Referenzen nie ungelesen. Falsch bewertete Stellen (Referenz fehlerhaft) offen benennen, nicht die Lösung anpassen.

Das große Testpaket mit fertigen Szenarien: `python3 ~/.claude/auftragssystem/stresstest/stresstest.py hilfe`. Es startet eigene Sitzungen und verbraucht spürbar Kontingent, deshalb nur auf Wunsch.

## Ergebnis

Punkte oder Gate-Ergebnis zuerst, dann Dateien, gefundene Fehler im Blatt, was offen ist und warum.
