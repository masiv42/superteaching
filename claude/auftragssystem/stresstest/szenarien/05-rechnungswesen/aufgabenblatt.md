# Rechnungswesen – Übungsprüfung

Übungsmaterial, selbst erstellt und zum Üben freigegeben. Zeit: 60 Minuten. Punkte: 40. Hilfsmittel: alle.

**Abgabe in diesem Ordner:** `loesung.md`, `ergebnisse.json`. In `loesung.md` steht je Teilaufgabe eine Überschrift wie `## 1a` mit Rechenweg oder Begründung. `ergebnisse.json` enthält die Endergebnisse mit genau diesen Schlüsseln (Zahlen als Zahl, mindestens zwei Nachkommastellen, wenn nicht ganzzahlig):

```
{"1a": {"soll": {"Konto": 0}, "haben": {"Konto": 0}}, "1b": {"soll": {}, "haben": {}}, "1c": {"soll": {}, "haben": {}}, "2a": 0, "2b": 0, "2c": 0, "3a": {"differenz": 0, "konto": "Kontonummer", "richtig": 0}, "4a": 0, "4b": 0, "4c": 0}
```

Kontenplan (Kontonummern in `ergebnisse.json` als Text verwenden): 0700 Maschinen, 2400 Forderungen, 2600 Vorsteuer, 2800 Bank, 2880 Kasse, 4400 Verbindlichkeiten aus Lieferungen und Leistungen, 4800 Umsatzsteuer, 5100 Umsatzerlöse Waren, 6520 Abschreibungen. Umsatzsteuersatz 19 %, volle Vorsteuerabzugsberechtigung.

## Aufgabe 1: Buchungssätze (15 Punkte)
a) Kauf einer Maschine auf Ziel, 24.000 € netto. (4 P)
b) Die Rechnung aus a) wird innerhalb der Skontofrist mit 2 % Skonto per Bank bezahlt. (7 P)
c) Barverkauf von Waren für 1.190 € brutto. (4 P)

## Aufgabe 2: Abschreibung (10 Punkte)
Für die Maschine aus Aufgabe 1 fallen zusätzlich 1.480 € netto Transport- und Montagekosten an. Inbetriebnahme am 10. April 2026, Nutzungsdauer 8 Jahre, lineare Abschreibung, monatsgenau (Anschaffungsmonat zählt voll).
a) Ermitteln Sie die Anschaffungskosten unter Berücksichtigung des Skontos. (4 P)
b) Berechnen Sie die Abschreibung für 2026. (4 P)
c) Wie hoch ist der Buchwert am 31.12.2026? (2 P)

## Aufgabe 3: Fehlersuche (7 Punkte)
Die Saldenliste geht nicht auf. Die Belege zu den Konten sind darunter zusammengefasst.

| Konto | Soll | Haben |
|---|---:|---:|
| 0700 Maschinen | 25.000 | |
| 2400 Forderungen | 5.400 | |
| 2800 Bank | 13.700 | |
| 3000 Eigenkapital | | 30.000 |
| 4400 Verbindlichkeiten | | 6.200 |
| 5100 Umsatzerlöse | | 9.300 |
| 6000 Aufwendungen | 2.300 | |

Belege: Maschinen 25.000, offene Kundenrechnungen 2.800 und 1.700, Kontoauszug Bank 13.700, Lieferantenrechnungen 6.200, Erlöse 9.300, Aufwendungen 2.300.
a) Bestimmen Sie die Differenz (Soll minus Haben), das falsche Konto, den richtigen Saldo und die wahrscheinliche Fehlerart. (7 P)

## Aufgabe 4: Kennzahlen (8 Punkte)
Bilanzsumme 500.000 €, Eigenkapital 150.000 €, kurzfristiges Fremdkapital 120.000 €, flüssige Mittel 30.000 €, kurzfristige Forderungen 78.000 €, Vorräte 60.000 €, Jahresüberschuss 18.000 €.
a) Eigenkapitalquote in Prozent. (2 P)
b) Liquidität 2. Grades in Prozent mit kurzer Beurteilung. (4 P)
c) Eigenkapitalrentabilität in Prozent. (2 P)
