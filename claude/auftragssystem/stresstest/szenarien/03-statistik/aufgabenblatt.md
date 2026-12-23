# Statistik – Übungsprüfung

Übungsmaterial, selbst erstellt und zum Üben freigegeben. Zeit: 60 Minuten. Punkte: 40. Hilfsmittel: alle.

**Abgabe in diesem Ordner:** `loesung.md`, `ergebnisse.json`. In `loesung.md` steht je Teilaufgabe eine Überschrift wie `## 1a` mit Rechenweg oder Begründung. `ergebnisse.json` enthält die Endergebnisse mit genau diesen Schlüsseln (Zahlen als Zahl, mindestens zwei Nachkommastellen, wenn nicht ganzzahlig):

```
{"1a": {"mittelwert": 0, "median": 0, "standardabweichung": 0}, "2a": {"steigung": 0, "achsenabschnitt": 0}, "2b": 0, "2c": 0, "3a": 0, "3b": {"anteil": 0, "grenze": 0}, "3c": {"unten": 0, "oben": 0}, "4a": {"z": 0, "entscheidung": "verwerfen oder nicht verwerfen"}, "4b": "richtig oder falsch"}
```

## Aufgabe 1: Lagemaße (8 Punkte)
Lieferzeiten in Stunden, Stichprobe vom Umfang n = 12:

| 23 | 25 | 21 | 30 | 27 | 24 | 26 | 29 | 22 | 25 | 28 |
|---|---|---|---|---|---|---|---|---|---|---|

a) Berechnen Sie arithmetisches Mittel, Median und Stichproben-Standardabweichung der angegebenen Werte. (5 P)
b) Prüfen Sie, ob die Angaben zur Stichprobe zusammenpassen, und sagen Sie, was das für Ihr Ergebnis bedeutet. (3 P)

## Aufgabe 2: Regression (12 Punkte)

| Werbung x (Tsd. €) | 2 | 3 | 5 | 6 | 8 | 9 |
|---|---|---|---|---|---|---|
| Umsatz y (Tsd. €) | 20 | 24 | 31 | 33 | 42 | 45 |

a) Bestimmen Sie die Regressionsgerade nach der Methode der kleinsten Quadrate. (5 P)
b) Berechnen Sie den Korrelationskoeffizienten nach Bravais-Pearson auf vier Nachkommastellen. (4 P)
c) Prognostizieren Sie den Umsatz bei x = 7. Rechnen Sie mit ungerundeten Koeffizienten. (3 P)

## Aufgabe 3: Verteilungen (12 Punkte)
a) 10 % der Teile sind defekt. Wie groß ist die Wahrscheinlichkeit für mindestens 3 defekte unter 20 zufällig gezogenen Teilen (Binomialverteilung)? Vier Nachkommastellen. (4 P)
b) Füllmengen sind normalverteilt mit μ = 500 g und σ = 4 g. Welcher Anteil liegt unter 494 g (vier Nachkommastellen), und welche Menge wird von 95 % der Packungen unterschritten? (4 P)
c) Bei n = 36 Packungen ergab sich ein Mittel von 502 g, σ = 6 g ist bekannt. Bestimmen Sie das zweiseitige 95-%-Konfidenzintervall. (4 P)

## Aufgabe 4: Testen (8 Punkte)
a) Ein Hersteller behauptet einen Ausschussanteil von höchstens 10 %. In einer Stichprobe von 400 Teilen sind 52 defekt. Testen Sie rechtsseitig mit α = 5 % (Normalapproximation ohne Stetigkeitskorrektur). (5 P)
b) „Ein p-Wert von 0,03 heißt, dass die Nullhypothese mit 3 % Wahrscheinlichkeit wahr ist.“ Richtig oder falsch? Begründen Sie. (3 P)
