---
name: output-completion
description: "Nutzen unmittelbar bevor du fertig, erledigt oder vollständig sagst, und wenn eine Ausgabe abgebrochen ist."
---

# Abschluss kontrollieren

## Eiserne Regel

```
ERST GATE, DANN „FERTIG“
```

Gilt auch für Umschreibungen: „passt“, „steht“, „alles drin“, „kannst du so abgeben“.

Hier geht es um Vollständigkeit, nicht um die fachliche Prüfung (`quality-review`).

1. **Teilaufgaben zählen.** Jede Forderung aus dem Wortlaut bekommt ein Ergebnis: geliefert (wo?), wartet auf den Nutzer (worauf?), nicht ausführbar (warum?).
2. **Dateien öffnen.** Für jede zugesagte Datei: vorhanden, nicht leer, richtiges Format, richtiger Ort. `file PFAD` und ein kurzer Blick in den Inhalt.
3. **Lücken suchen.** Zuerst Text erzeugen, denn in Word, Excel und PDF findet `grep` direkt nichts: `textutil -convert txt -stdout DATEI.docx`, `pdftotext DATEI.pdf -`, `unzip -p DATEI.xlsx xl/sharedStrings.xml 'xl/worksheets/*.xml'`. Dann `| grep -nEi 'TODO|TBD|FIXME|Lorem|Platzhalter|XXX|hier einfügen|\[[A-ZÄÖÜ][^]]*\]'`. Absichtliche Lücken wie `[Matrikelnummer]` bleiben und werden in der Antwort genannt. Bei Aufzählungen: angekündigte gegen gelieferte Anzahl.
4. **Berechnungen kontrolliert?** Zu jeder Kernzahl gibt es einen Beleg für eine zweite Rechnung. Fehlt er, ist der Punkt offen.
5. **Anleitung oder Ausführung?** Wurde eine Datei, Rechnung oder Änderung verlangt und nur beschrieben, ist der Punkt offen.
6. **Abgebrochene Ausgabe fortsetzen.** An der letzten vollständigen Stelle weitermachen, nichts wiederholen. Lange Inhalte abschnittsweise in eine Datei schreiben statt in den Chat.
7. **Abgleich mit der Antwort.** Alles, was die Schlussantwort behauptet, muss stimmen. Nicht Geprüftes als ungeprüft benennen.

Gibt es eine Auftragsakte, führe danach `python3 ~/.claude/skills/universal-task-completion/scripts/akte.py gate` aus. Es prüft Erfassung, offene Fragen, Dateien, Prüfungen, Korrekturen, Probleme und Format. Bei „TEILWEISE“ oder „NICHT BESTANDEN“ nie „vollständig“ melden.

Ergebnis:

```
STATUS: vollständig | unvollständig
OFFEN: nur Unerledigtes mit nächstem Schritt, sonst „keine“
DATEIEN: Pfad, Größe, geprüft wie
```

In der Hauptsitzung: Offene Punkte, die du erledigen kannst, erledigst du jetzt, danach kontrollierst du sie erneut. Nur der Rest geht an den Nutzer. Als `completion-auditor` meldest du sie nur.
