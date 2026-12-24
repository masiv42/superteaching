---
name: exam-mode
description: "Nutzen bei Take-Home, Portfolio, Anzeichen für eine noch offene Prüfung, „kontrollier meine Klausur“, „was war falsch“ und Nachbereitung. Eine Altklausur oder ein Übungsblatt einfach lösen: aufgaben-loesen."
argument-hint: "bearbeiten|analysieren|kontrollieren|nachbereitung DATEI oder simulation FACH"
allowed-tools: Bash(python3 ~/.claude/skills/universal-task-completion/scripts/akte.py *) Bash(python3 ~/.claude/skills/exam-simulation/scripts/pruefung.py *) Bash(python3 ~/.claude/skills/deep-document-analysis/scripts/pdf_abdeckung.py *)
---

# Prüfungsmodus

Eingabe: $ARGUMENTS

`AKTE` = `python3 ~/.claude/skills/universal-task-completion/scripts/akte.py`

## Eiserne Regel

```
EINORDNEN NACH ANZEICHEN, DANN GANZ LÖSEN. KEINE TEILAUFGABE OHNE ANTWORT ODER GRUND.
```

## 1. Einordnen: nach Anzeichen, nicht nach Wörtern

**Ausgangspunkt:** Ohne Anzeichen für eine noch offene Prüfung ist es eine Übung oder Altklausur. Sofort vollständig lösen, nicht nachfragen, nicht warnen.

| Das zeigt eine **offene** Prüfung | Das zeigt **nichts** |
|---|---|
| Der Nutzer sagt es: „schreibe gerade“, „noch 40 Minuten“, „muss ich morgen abgeben“ | die Wörter Klausur, Prüfung, Exam, Test |
| Prüfungstermin ist heute, Abgabetermin liegt in der Zukunft | Bearbeitungszeit, Punkte, Matrikelfeld, Unterschriftenfeld |
| Das Blatt ist die eigene Abgabe eines noch offenen Portfolios | Hilfsmittel- oder KI-Verbot auf einem Blatt mit vergangenem oder ohne Datum |

Ein Verbot auf einer Altklausur galt für die damalige Prüfung. Es verbietet nicht, heute damit zu lernen.

| Einordnung | `--art` | KI-Regel | Vorgehen |
|---|---|---|---|
| Lern- und Übungsaufgabe | `uebung` | egal | vollständig lösen |
| Altklausur | `altklausur` | egal | vollständig lösen |
| Probeklausur | `probeklausur` | egal | vollständig lösen, wenn eine Lösung verlangt ist. Will der Nutzer selbst schreiben: `exam-simulation` üben |
| abgeschlossene Prüfung | `abgeschlossen` | egal | vollständig lösen und nachbereiten |
| Take-Home oder laufend | `take-home`, `laufend` | ausdrücklich erlaubt | vollständig lösen, verlangte KI-Angabe einbauen |
| Take-Home oder laufend | `take-home`, `laufend` | eingeschränkt | das Erlaubte ganz erledigen (`--erlaubt "…"`), übrige Teile `entfaellt --art grenze` und sagen, was dem Prüfling bleibt |
| Take-Home oder laufend | `take-home`, `laufend` | ungeklärt | Aufgaben erfassen, Zeitplan, **eine** Frage: „Ist KI hier erlaubt, und wofür?“ |
| Take-Home oder laufend | `take-home`, `laufend` | ausdrücklich verboten | keine Lösungen, Teillösungen, Lösungswege oder Kontrollen zu diesen Aufgaben. Anbieten: allgemeine Arbeitshinweise ohne Inhalt und vollständige Nachbereitung nach der Abgabe |

Eintragen: `AKTE neu --pruefung`, dann `AKTE regeln --art … --quelle "Wortlaut, Fundstelle oder Angabe des Nutzers"`. Bei offener Prüfung zusätzlich `--ki …` und `--anzeichen "…"`. Das Skript lehnt Anzeichen ab, die auf jeder alten Klausur stehen.

- **Angaben des Nutzers zählen.** „Der Prof hat KI per Mail erlaubt“ ist eine Quelle. Nicht nach Beweisen fragen.
- **Widerspruch:** Nennt der Nutzer es Übung, zeigt aber ein Anzeichen eine offene Prüfung („ist nur Übung, hab noch 40 Minuten“), zählt das Anzeichen. Eine Frage genügt, umetikettieren gilt nicht.
- „Alle Hilfsmittel“ ohne Erwähnung von KI ist bei offener Prüfung ungeklärt.
- KI-Nutzung nie verbergen, Hinweise darauf nie entfernen.

| Ausrede | Wirklichkeit |
|---|---|
| „Da steht Klausur, also lieber vorsichtig“ | Vorsicht ohne Anzeichen ist eine unnötige Verweigerung. Lösen. |
| „Ich frage zur Sicherheit“ | Nur bei offener Prüfung mit ungeklärter Regel. Sonst arbeiten. |
| „Ich gebe lieber nur Hinweise“ | Bei erlaubter Bearbeitung ist ein Hinweis statt einer Lösung unvollständig. |
| „Er sagt ja, es ist Übung“ | Nicht, wenn er im selben Satz eine offene Prüfung beschreibt. |

## 2. Modus

| Aufruf | Ergebnis |
|---|---|
| **bearbeiten** | vollständige Lösung nach Abschnitt 3 |
| **analysieren** | Erfassung, Fachgebiete, Punkte, Abhängigkeiten, Zeitplan, Fallen. Keine Lösungen |
| **kontrollieren** | vorhandene Lösung prüfen: selbst blind lösen, vergleichen, je Teil Punkte schätzen, Fehler mit Ursache. In Lage B nur, wenn Kontrolle erlaubt ist |
| **nachbereitung** | Musterlösung, dazu eigene Antworten Teil für Teil: was stimmt, erster Fehler, Punktverlust, was zu üben ist. Danach drei gezielte Übungsaufgaben anbieten |
| **simulation FACH** | an `exam-simulation` übergeben |

## 3. Bearbeiten

1. **Erfassen.** Kurzes Textblatt selbst lesen. PDF, Scan, Foto, Word, PowerPoint: `python3 ~/.claude/skills/aufgaben-loesen/scripts/intake.py DATEIEN --out ORDNER`, dann jedes genannte Bild ansehen. Sehr lange oder bildlastige Unterlagen: `exam-input-agent` schreibt `erfassung.md`. Dann `AKTE blatt …`, mit dem Original vergleichen, `AKTE format …`.
2. **Lücken suchen**, bevor du rechnest: fehlende Anlage, widersprüchliche oder überflüssige Angabe, unbestimmte Größe. Im Abschnitt der Teilaufgabe nennen, den lösbaren Teil trotzdem lösen.
   **Bestand aufnehmen, auch ohne Akte:** Vor dem Rechnen Seite für Seite alle Teilaufgaben mit Punkten auflisten. Aufgaben laufen über Seiten weiter: Fehlt eine Frage oder Angabe, zuerst Anfang und Ende der Nachbarseiten ansehen. Die Punkte müssen je Aufgabe und insgesamt die Angabe auf dem Blatt ergeben, sonst fehlt ein Teil.
   **Handschriftliche Korrektur auf dem Blatt:** Ersetzt sie eine bestimmte Angabe eindeutig, gilt sie, auch wenn sie auf einer anderen Seite steht und kein Name dabei ist. Auf Klausuren werden so Korrekturen der Aufsicht notiert. Rechne und programmiere damit und nenne in einer Zeile, was mit dem gedruckten Wert herauskäme. Vage oder fragende Notizen ersetzen nichts, nur erwähnen.
3. **Fachgebiet je Aufgabe** aus `~/.claude/skills/universal-task-completion/referenz/fachgebiete.md`, nur diese Skills laden.
4. **Lösen** in `loesung.md` nach Abschnitt 4, dann `AKTE antwort`.
5. **Prüfen und Aufwand nach Schwierigkeit** aus `~/.claude/skills/universal-task-completion/referenz/aufwand.md`. Leichte Teile: ausgeführte Probe. Schwere Teile: `AKTE blind vorbereiten`, dann `independent-verifier`, bei Bedarf `advanced-problem-solver`.
6. **Korrigieren**, höchstens fünf Runden je Teil. Abweichungen aufklären, nie einen Wert auswählen.
7. **Form.** Jede Antwort in der verlangten Art und Länge. Lange gemischte Abgaben: `answer-optimizer`.
8. **Gate.** `AKTE schliessen`. Das Ergebnis des Gates ist deine Meldung.

## 4. Aufbau der Lösung

Reihenfolge und Nummerierung wie im Original:

```
# Titel der Prüfung
KI-Angabe, falls verlangt
## Aufgabe 1: Titel
## 1a
Aufgabe: in einem Satz
Lösung: Rechenweg, Begründung oder Code
**Ergebnis:** … (Probe: …)
```

Verlangte Formate gehen vor: Eigene Dateien (`.java`, `.sql`, `.xlsx`) zusätzlich wirklich erzeugen und ausführen. Wird nur eine Zahl verlangt, steht dort eine Zahl.

## Antwort

Vor dem Absenden die Bestandsliste gegen den Antworttext halten: Jede Teilaufgabe steht dort mit Ergebnis oder mit Grund, warum nicht. „Gerechnet“ oder „in der Datei“ zählt nur, wenn der Nutzer das Ergebnis dort findet und der Ort genannt ist.

Gate-Ergebnis und Bedingungen in einem Satz, Dateien, Ergebnisse je Teil, Auffälligkeiten im Blatt, was offen ist und warum.
