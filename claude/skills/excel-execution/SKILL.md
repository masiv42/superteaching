---
name: excel-execution
description: "Nutzen, sobald eine .xlsx, .xlsm oder .csv gelesen, ausgewertet, geändert oder erstellt wird oder von Tabelle, Formel, Pivot, SVERWEIS die Rede ist, auch wenn die Daten angeblich sauber sind."
---

# Excel bearbeiten

## Eiserne Regel

```
KEINE AUSWERTUNG OHNE BLICK AUF JEDE SPALTE, KEINE ABGABE OHNE NEUBERECHNUNG
```

Vor der ersten Summe: Zeilenzahl, Typ jeder Spalte, nicht lesbare Werte, Doppelte, Leere. Jeden Wert, den du nicht als Zahl lesen kannst, einzeln nennen.

| Ausrede | Wirklichkeit |
|---|---|
| „Die Daten sind laut Nutzer sauber“ | Er hat nicht jede Zeile gesehen. Eine Zeile Prüfcode zeigt es. |
| „Der eine Wert fällt nicht auf“ | Stillschweigend übergangene Werte sind falsche Summen. |
| „Das Skript lief ohne Fehler“ | `try/except` und `errors='ignore'` laufen auch bei falschen Daten. |

Für Diagramme, Pivot oder aufwendige Formatierung zusätzlich `anthropic-skills:xlsx` laden, sonst genügt dieser Ablauf. Nichts nachinstallieren.

Umgebung: `PY=~/.claude/venvs/auftragssystem/bin/python` (enthält openpyxl).

1. **Original sichern.** Arbeite auf einer Kopie oder speichere unter neuem Namen. Das Original überschreibst du nur, wenn es verlangt ist, und auch dann mit Sicherungskopie.
2. **Struktur lesen.** Blätter, Kopfzeilen, Datenbereiche, Formeln, benannte Bereiche, ausgeblendete Zeilen. Zweimal laden: normal für Formeln, `data_only=True` für Werte.
3. **Risiken erkennen.** openpyxl verliert beim Speichern Pivot-Caches, Datenschnitte, Formen und manche Diagramme. Sieh nach mit `unzip -l DATEI | grep -E 'pivot|slicer|drawing|vba'`. Bei `.xlsm` mit `keep_vba=True` laden. Ginge etwas verloren, sage es vorher und wähle einen anderen Weg.
4. **Umsetzen.**
   - Ergebnisse als Formel, nicht als ausgerechnete Zahl.
   - Annahmen in eigene Zellen, nicht in die Formel.
   - Blattnamen mit Leerzeichen, Ziffern am Anfang oder Form wie `A1` immer in Anführungszeichen: `='A1'!B60`.
   - Funktionsnamen in der Datei englisch mit Komma (`SUMIFS`), Excel zeigt sie auf Deutsch an.
   - Bestehende Formate übernehmen.
5. **Prüfen (Pflicht).**

```bash
~/.claude/venvs/auftragssystem/bin/python ${CLAUDE_SKILL_DIR}/scripts/xlsx_pruefen.py NEU.xlsx --original ALT.xlsx --werte "Blatt!B12"
```

   Exit 0 ist sauber, 1 bedeutet Befunde. Vergleiche mindestens zwei Ergebniszellen mit einer eigenen Rechnung in Python. Die Änderungsliste darf nur enthalten, was verlangt war.
   Ohne LibreOffice rechnet ein eingebauter Formelrechner. Was er nicht kennt, meldet er als „nicht geprüft“. Diese Zellen rechnest du in Python nach.
6. **Gespeicherte Werte.** openpyxl speichert Formeln ohne Ergebnis. Excel und Numbers rechnen beim Öffnen, reine Vorschauen (Moodle, Mail, Finder) zeigen leere Zellen. Ist LibreOffice installiert, erzeuge eine berechnete Fassung mit `soffice --headless --convert-to xlsx --outdir ORDNER DATEI`. Sonst sage dem Nutzer, dass er die Datei vor dem Hochladen einmal in Excel öffnen und speichern soll.

## CSV-Dateien

Das Prüfskript liest nur Excel. Für CSV gilt:

1. Zeichensatz und Trennzeichen feststellen, nicht annehmen: `file DATEI`, erste Zeilen ansehen. Deutsche Exporte sind oft Windows-1252 mit Semikolon. Reihenfolge beim Lesen: `utf-8-sig`, dann `cp1252`.
2. Zahlen umwandeln: `1.250,50` ist 1250.50. Vorher prüfen, ob Punkt Tausender oder Dezimalstelle ist. Datumsformat ebenso.
3. Mit dem Modul `csv` lesen und schreiben, nie an Trennzeichen zerlegen. Führende Nullen (PLZ, Konten) als Text behalten.
4. Kontrolle: Zeilenzahl, Spaltenzahl je Zeile und Spaltensummen vorher und nachher vergleichen.
5. Soll Excel die Datei per Doppelklick öffnen, als `utf-8-sig` mit Semikolon speichern.

## Ergebnis

Pfad der Datei, was geändert wurde (Blatt und Zellen), die wichtigsten Ergebnisse, Annahmen.
