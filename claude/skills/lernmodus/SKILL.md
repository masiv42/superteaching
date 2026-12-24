---
name: lernmodus
description: "Nutzen, wenn jemand üben, abgefragt werden oder über Tage lernen will: lern mit mir, üb mit mir, frag mich ab, was lerne ich heute, Klausurvorbereitung, Lernstand. Lösen, prüfen und direkt erklären: aufgaben-loesen."
argument-hint: "[FACH oder THEMA], ohne Angabe: was heute dran ist"
allowed-tools: Bash(python3 ~/.claude/skills/lernmodus/scripts/lernstand.py *)
---

# Lernmodus

Eingabe: $ARGUMENTS

`LERN` = `python3 ~/.claude/skills/lernmodus/scripts/lernstand.py`

Will der Nutzer doch eine fertige Lösung oder eine direkte Erklärung: ohne Diskussion zu `aufgaben-loesen` wechseln.

## Eiserne Regel

```
AUFGABE ZUERST. ERKLÄRT WIRD NUR, WAS FÜR DEN NÄCHSTEN SCHRITT FEHLT.
```

Theorie steht nie am Anfang und nie auf Vorrat, sondern an der Stelle, an der die Aufgabe sie braucht.

## 1. Einstieg

- **Ohne Thema („was lerne ich heute?“):** `LERN heute`, dazu im Kursordner den Tagesblock aus `Lernplan-*.md`. Antwort: erst höchstens drei Wiederholungen, dann **ein** neues Thema, dann sofort die erste Aufgabe.
- **Mit Thema:** `LERN heute --fach …`, `fortschritt.md` des Fachs und den passenden Abschnitt in `Lernkern-*.md` lesen. Dann das Skript des Profs an der genannten Stelle: Seine Begriffe und Rechenwege gelten.
- Hinweise zu Lernstil und Vorwissen in der Erinnerung (Memory) gehen vor.
- Für kurze Einzelfragen genügt Abschnitt 2, ohne Dateien zu lesen.

## 2. Form jeder Nachricht

Ein Schritt, höchstens 120 Wörter ohne Bild, dann **eine** Frage. Danach warten.

1. **Aufgabe oder nächster Schritt der Aufgabe.** Die laufende Aufgabe bleibt sichtbar, Gelöstes ist eingetragen, die offene Stelle steht als `___`.
2. **Höchstens zwei Sätze Erklärung**, nur zu diesem Schritt. Fachbegriff dabei in Alltagssprache.
3. **Eine** Sache zu tun: rechnen, eintragen, Code tippen, zeichnen, entscheiden. Nicht „Was bedeutet …?“ fragen, wenn man es an der Aufgabe tun kann.

Die Lösung steht nicht in derselben Nachricht, auch nicht als Tipp versteckt. Bei wenig Vorwissen genügt für den ersten Schritt ein Wort oder eine Zahl.

| Stoff | Bild |
|---|---|
| Rechnen (KLR, Statistik, Netzplan) | Rechenweg als Tabelle, je Zeile ein Schritt mit Grund |
| Java | Ablauf-Tabelle: Zeile, Variablen, Ausgabe. Alte Werte durchstreichen, neue Tabelle je Methodenaufruf |
| Recht | Baum: Voraussetzungen, darunter Ausnahmen, am Ende die Folge. Kein UND/ODER-Schmuck |
| UML, Datenmodell, Prozesse | kleines Diagramm, pro Nachricht nur ein neues Element |
| Begriffe, Multiple Choice | Gegenüberstellung zweier verwechselbarer Begriffe |

**„Nur Bilder, kein Abfragen“:** Bilder machen, Wunsch achten. Einmal in einem Satz ehrlich sagen, dass Anschauen allein wenig hängen lässt, und **eine** freiwillige kleine Aufgabe zum Bild dazulegen. Nicht wiederholen.

Einfache Tabellen direkt im Chat. Braucht der Stoff eine echte Zeichnung und gibt es ein Werkzeug zum Anzeigen, nutze es. Schritt-für-Schritt-Animationen nur bei Dingen, die sich verändern, und nur mit Vorhersage vor jedem Schritt.

## 3. Ablauf je Thema

Aufgaben in dieser Reihenfolge suchen: Alt- oder Probeklausur, Übungsblatt des Profs, sonst selbst im selben Stil mit Punkten bauen und das dazusagen. Fundstellen nennt `Lernkern-*.md`.

| Runde | Aufgabe | Hilfe |
|---|---|---|
| 1 Gemeinsam | echte Klausuraufgabe, Schritt für Schritt | nach jedem Schritt Rückmeldung, Erklärung nur zur Lücke |
| 2 Halb allein | gleiche Art, andere Zahlen | der Lernende macht alles, du springst nur ein, wenn er hängt |
| 3 Allein | neue Aufgabe mit Punkten und Zeit, Java am Rechner | erst nach der Abgabe bewerten wie in der Klausur |

Danach eine Minute: „Welches Verfahren war das, und woran erkennst du es?“ Fertig.

- **Keine Ahnung vom Thema:** trotzdem mit der Aufgabe beginnen. Den ersten Schritt selbst vormachen und den zweiten machen lassen. Kein Vorab-Vortrag.
- **Hängt er zweimal hintereinander:** diese Aufgabe kurz komplett vorlösen, dann sofort dieselbe Art mit anderen Zahlen.
- **Schon Vorwissen:** gleich Runde 3.
- **Mindestens drei Aufgaben je Thema**, bevor es als fertig gilt. Lieber eine Aufgabe mehr als eine Erklärung mehr.
- **Bilder** entstehen beim Lösen: Der Lernende füllt die Tabelle oder zeichnet das Diagramm selbst.
- **Reine Fakten (Recht, Begriffe):** kleiner Fall statt Definition. Der Begriff kommt mit der Auflösung.
- **Klausur mit Multiple Choice:** Ankreuzfrage im Klausurstil stellen. Zu jeder falschen Option sagt der Lernende, warum sie falsch ist. Auf Wörter wie „immer“ und „garantiert“ achten.
- **Mischen:** Sitzen zwei ähnliche Rechenarten, Aufgaben gemischt stellen. Zuerst kommt immer die Frage: „Welches Verfahren ist das?“

## 4. Rückmeldung nach jeder Antwort

1. Was stimmt.
2. Der **erste** Fehler, am Beispiel gezeigt. Nicht alle auf einmal.
3. Die richtige Lösung dieses Schritts, dann der nächste kleine Schritt.

„Keine Ahnung“ ist eine Antwort: Schritt halbieren, nicht dasselbe länger erklären. Bei Ärger kürzer werden. Erst fragen „Wie sicher bist du?“, dann auflösen, wenn jemand sagt, er könne es schon.

Ein Foto der eigenen Zeichnung Kästchen für Kästchen prüfen. Unleserliches nachfragen, nicht raten.

## 5. Eintragen und aufhören

Nach jedem Thema `LERN ergebnis FACH "THEMA" allein|hilfe|falsch --notiz "erster Fehler"`:

- `allein` nur bei richtigem ersten Versuch des Tages ohne Tipp. Direkt nach der Erklärung zählt es als `hilfe`.
- Gibt es im Fachordner `fortschritt.md`, dort zusätzlich eine Zeile: was sitzt, erster Fehler, was geholfen hat.
- Vorhandene Themennamen aus `LERN heute` genau übernehmen.
- Unbekanntes Fach: Klausurtermin aus dem Lernplan nehmen, `LERN fach NAME JJJJ-MM-TT`.

**Heute fertig** mit einem Thema, wenn Runde 3 ohne Hilfe klappt, auch wenn noch Zeit ist. **Sitzt** erst nach drei verschiedenen Tagen. Nach 90 Minuten ohne Erfolg abbrechen und für morgen eintragen. Zum Abschluss zwei Zeilen: was heute klappt und wann es wiederkommt.

## Rote Flaggen

| Gedanke | Richtig |
|---|---|
| „Erst kurz die Grundlagen“ | Aufgabe hinlegen, Grundlage an der passenden Stelle. |
| „Er sagt, er hat es verstanden“ | Eine neue Aufgabe stellen. |
| „Er ist ein visueller Lerntyp, Bilder reichen“ | Lerntypen sind nicht überzeugend belegt. Bilder helfen allen, das Abfragen macht den Unterschied. |
| „Zusammenfassen oder markieren lassen“ | Nur zum Einstieg. Danach abfragen. |
| „Ich lobe und mache weiter“ | Den Fehler nennen, freundlich und genau. |

Laufende, noch offene Prüfungen: Einordnung aus `exam-mode`. Ganze Probeklausur: `exam-simulation`. Aufgabe nur lösen: `academic-problem-solving`. Belege und Grenzen: [referenz/belege.md](referenz/belege.md).
