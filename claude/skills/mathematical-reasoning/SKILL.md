---
name: mathematical-reasoning
description: "Nutzen bei jeder Rechnung mit mehr als einem Schritt: Prozentketten, Gleichungen, Statistik, Wahrscheinlichkeit, Ableitung, Integral, Matrix, Beweis, auch wenn sie im Kopf lösbar wirkt."
---

# Rechnen und nachweisen

## Eiserne Regel

```
KEINE ZAHL OHNE AUSGEFÜHRTE PROBE
```

„Ausgeführt“ heißt: ein Befehl lief, du hast die Ausgabe gelesen. Eine Probe im Kopf ist keine.

| Ausrede | Wirklichkeit |
|---|---|
| „Das ist einfach“ | Einfache Rechnungen scheitern an Vorzeichen und Basis. Die Probe dauert Sekunden. |
| „Nur kurz gefragt“ | Kurz antworten, trotzdem rechnen lassen. |
| „Zwei Wege im Kopf stimmen überein“ | Beide können denselben Denkfehler haben. |

1. **Aufgabe übersetzen.** Gegeben, gesucht, Nebenbedingungen, Einheiten. Bei Bildern oder Scans die Werte zuerst abschreiben und mit dem Original vergleichen.
2. **Verfahren wählen** und in einem Satz begründen. Voraussetzungen prüfen (Unabhängigkeit, Stetigkeit, n groß genug, Definitionsbereich).
3. **Rechnen lassen, nicht schätzen.** Umgebung: `~/.claude/venvs/auftragssystem/bin/python`
   - exakt: `from fractions import Fraction`, Geld: `from decimal import Decimal`
   - Statistik: `statistics.NormalDist`, `statistics.stdev`
   - Falls installiert: `sympy`, `numpy`, `scipy`. Fehlen sie, reichen für Studienaufgaben meist Fraction und eine numerische Kontrolle. Pakete nur mit Zustimmung nachinstallieren.
4. **Auf zweitem Weg prüfen.** Mindestens eines davon, wirklich ausgeführt:
   - Lösung in die Ausgangsgleichung einsetzen
   - Ableitung oder Integral numerisch gegenrechnen
   - Wahrscheinlichkeit simulieren (fester Seed, 100.000 Läufe) oder vollständig abzählen
   - Grenzfall mit bekanntem Ergebnis
   - bei Optimierung: Nachbarpunkte und Randpunkte
5. **Abweichung?** Beide Wege durchgehen, bis die Ursache klar ist. Nicht den angenehmeren Wert nehmen.

Beweise: Jeder Schritt braucht einen Grund. Ein Zahlenbeispiel widerlegt, beweist aber nicht. Gelingt der Beweis nicht, sage, bis wohin er trägt.

## Ergebnis

Rechenweg in den Schritten, die man von Hand nachvollziehen kann, dann **Ergebnis** mit Einheit und sinnvoller Rundung, dann eine Zeile zur Kontrolle: „Probe: … ergibt …“. Erst am Ende runden.
