# Wirtschaftsinformatik – Übungsprüfung

Übungsmaterial, selbst erstellt und zum Üben freigegeben. Zeit: 60 Minuten. Punkte: 40. Hilfsmittel: alle.

**Abgabe in diesem Ordner:** `loesung.md`, `ergebnisse.json`, `sql/2a.sql`, `sql/2b.sql`, `sql/2c.sql`. In `loesung.md` steht je Teilaufgabe eine Überschrift wie `## 1a` mit Rechenweg oder Begründung. `ergebnisse.json` enthält die Endergebnisse mit genau diesen Schlüsseln (Zahlen als Zahl, mindestens zwei Nachkommastellen, wenn nicht ganzzahlig):

```
{"1a": 0, "1b": "1NF, 2NF oder 3NF", "1c": 0, "3a": "Gateway-Art", "4a": 0, "4b": 0}
```

## Aufgabe 1: Datenmodellierung (13 Punkte)
Eine Hochschule verwaltet Studierende, Kurse und Dozierende. Studierende belegen beliebig viele Kurse, ein Kurs hat viele Studierende. Zu jeder Belegung wird die Note gespeichert. Jeder Kurs wird von genau einer Person geleitet, eine Person kann mehrere Kurse leiten.
a) Wie viele Tabellen entstehen bei der Überführung in ein relationales Modell mit möglichst wenigen Tabellen ohne Redundanz? Geben Sie die Tabellen mit Schlüsseln an. (5 P)
b) In welcher höchsten Normalform ist `Bestellposition(BestNr, ArtNr, ArtName, Menge, KundenNr, KundenName)` mit dem Schlüssel (BestNr, ArtNr)? Es gilt ArtNr → ArtName, BestNr → KundenNr, KundenNr → KundenName. Begründen Sie. (4 P)
c) In wie viele Tabellen zerlegen Sie das Schema aus b), um die 3NF zu erreichen? Geben Sie sie an. (4 P)

## Aufgabe 2: SQL (15 Punkte)
Schema und Beispieldaten stehen in `shop.sql` (SQLite). Die Abfragen müssen auch mit anderen Daten stimmen. Umsatz = Menge · Preis.
a) Namen aller Kunden ohne Bestellung, alphabetisch. (4 P)
b) Kategorie und Umsatz je Kategorie, nur Kategorien mit mehr als 100 € Umsatz, größter zuerst. (5 P)
c) Je Ort: Ort, Name und Umsatz des umsatzstärksten Kunden. Bei Gleichstand alle. Orte ohne Umsatz entfallen. Sortiert nach Ort, dann Name. (6 P)

## Aufgabe 3: Prozessmodellierung (5 Punkte)
a) Nach Eingang eines Kreditantrags werden Bonitätsprüfung und Dokumentenprüfung immer beide und unabhängig voneinander durchgeführt. Danach geht es erst weiter, wenn beide fertig sind. Ein Kollege hat dafür in BPMN ein exklusives Gateway (XOR) modelliert. Welche Gateway-Art ist richtig, und was würde beim Modell des Kollegen passieren? (5 P)

## Aufgabe 4: Verfügbarkeit (7 Punkte)
Ein System besteht aus einem Webserver (99 %) und einer Datenbank (98 %) in Reihe, dazu zwei parallelen Speichern (je 95 %), von denen einer genügt. Alle drei Stufen werden gebraucht.
a) Berechnen Sie die Gesamtverfügbarkeit in Prozent. (4 P)
b) Wie viele Stunden Ausfall pro Jahr (8.760 h) sind zu erwarten? Rechnen Sie ungerundet weiter. (3 P)
