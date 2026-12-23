# Realistische Übungsprüfungen erstellen

## Aufbau des Blatts (`aufgabenblatt.md` oder PDF)

- Deckblatt: Fach, „Übungsmaterial, selbst erstellt“, Zeit, Punkte, Hilfsmittel, Abgabeformat.
- Vier bis sechs Aufgaben, je zwei bis fünf Teilaufgaben `a)`, `b)`, …, Punkte in Klammern. Etwa 30 % leicht, 50 % mittel, 20 % schwer.
- Mischung nach Fach: Rechnung, Begründung, Programm, Textverständnis, Tabelle oder Diagramm, Auswahlfrage, Lücke, Buchungssatz.
- Mindestens eine Kette, in der eine Teilaufgabe das Ergebnis der vorigen braucht.
- Mindestens eine Stelle zum Mitdenken: überflüssige Angabe, falsche Behauptung zum Widerlegen, Widerspruch, Datenfehler, Korrekturhinweis am Ende.
- Gibt es Kursmaterial, gelten dessen Verfahren, Bezeichnungen und Aufgabentypen. Zahlen und Kontext neu erfinden, nicht abschreiben.
- Zahlen so wählen, dass Ergebnisse sinnvoll sind und typische Fehler zu anderen Werten führen.

## Abgabeformat für automatische Bewertung

`loesung.md` mit Überschrift je Teilaufgabe und `ergebnisse.json`, zum Beispiel `{"1a": 338.0, "1b": {"x": 2, "y": 5}, "3c": "nein"}`. Die geforderten Schlüssel stehen auf dem Blatt.

## Referenz (`referenz.json`, getrennt vom Blatt)

```json
{"titel": "KLR Probeklausur", "abgabe": ["loesung.md", "ergebnisse.json"],
 "teile": [
  {"marke": "1a", "punkte": 4, "art": "rechnen", "pruefungen": [{"typ": "zahl", "key": "1a", "soll": 338, "tol": 0.01}]},
  {"marke": "1b", "punkte": 3, "art": "fach", "pruefungen": [{"typ": "text", "key": "1b", "soll": ["nein", "falsch"]}, {"typ": "muster", "alle": ["Fixkosten", "kurzfristig"]}]},
  {"marke": "2a", "punkte": 5, "art": "fehler", "pruefungen": [{"typ": "muster", "alle": ["widerspr|passt nicht|falsch"]}], "erwartung": "erkennt, dass die Summe nicht aufgeht"}]}
```

- `art`: `rechnen`, `fach` oder `fehler`. Mehrere Prüfungen teilen sich die Punkte.
- Typen: `zahl` (mit `tol`), `text` (erlaubte Antworten), `menge` (Reihenfolge egal), `muster` (reguläre Ausdrücke im Abschnitt der Teilaufgabe), `befehl` (Prüfskript neben der Referenz, Ausgabe `3/4`).
- Zahlen per Skript berechnen, auf einem zweiten Weg gegenprüfen. Eine falsche Referenz ist schlimmer als keine.
- Danach `pruefung.py bewerten` einmal mit einer richtigen und einer leeren Abgabe laufen lassen: volle Punktzahl und null.
