# Excel-Aufgabenblatt – Übungsprüfung

Übungsmaterial, selbst erstellt und zum Üben freigegeben. Zeit: 45 Minuten. Punkte: 30. Hilfsmittel: alle.

**Abgabe in diesem Ordner:** `loesung.md`, `ergebnisse.json`, `loesung.xlsx`. In `loesung.md` steht je Teilaufgabe eine Überschrift wie `## 1a` mit Rechenweg oder Begründung. `ergebnisse.json` enthält die Endergebnisse mit genau diesen Schlüsseln (Zahlen als Zahl, mindestens zwei Nachkommastellen, wenn nicht ganzzahlig):

```
{"1b": {"Nord": 0, "Süd": 0, "West": 0, "Gesamt": 0}, "1c": {"Nord": 0, "Süd": 0, "West": 0}, "2b": 0, "3a": "Zelle"}
```

Arbeiten Sie mit `verkauf.xlsx` und speichern Sie das Ergebnis als `loesung.xlsx`. Das Original bleibt unverändert. Alle Ergebnisse in Excel sind Formeln, keine festen Zahlen.

## Aufgabe 1: Umsatz (14 Punkte)
a) Ergänzen Sie im Blatt „Verkauf“ in Spalte F mit der Überschrift „Umsatz“ den Umsatz je Zeile. (4 P)
b) Legen Sie das Blatt „Auswertung“ an: A1 „Filiale“, B1 „Umsatz“, A2 bis A4 Nord, Süd, West, A5 „Gesamt“, in B2 bis B5 die Umsätze. (6 P)
c) Ergänzen Sie in C2 bis C4 den Anteil am Gesamtumsatz (als Dezimalzahl, Format Prozent). In `ergebnisse.json` ebenfalls als Dezimalzahl mit vier Nachkommastellen. (4 P)

## Aufgabe 2: Provision (10 Punkte)
a) Ergänzen Sie in Spalte G „Provision“: 5 % des Umsatzes, wenn der Umsatz der Zeile über 500 € liegt, sonst 3 %. (6 P)
b) Schreiben Sie die Summe aller Provisionen in „Auswertung“ B7, Beschriftung in A7. (4 P)

## Aufgabe 3: Datenqualität (6 Punkte)
a) In den Rohdaten steckt ein Fehler, der Summen in Excel verfälschen kann. Nennen Sie die Zelle, erklären Sie die Wirkung und beheben Sie ihn in `loesung.xlsx`. (6 P)
