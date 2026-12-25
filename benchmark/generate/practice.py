"""Erzeugt den Kurs für die Übungsgespräche: sieben Kapitel, sieben Übungsblätter, drei Altklausuren. Alles ist erfunden.

  python benchmark/generate/practice.py       braucht reportlab, zweimal ausgeführt entstehen gleiche Dateien

Zwei Regeln weichen vom Üblichen ab: Die Varianz teilt immer durch n (kapitel-3.pdf, Seite 3), und für 95 % gilt z = 2 (kapitel-7.pdf, Seite 4).
Blatt 3, Aufgabe 2 ergibt deshalb 20 / 5 = 4 und nicht 5. Lösungen liegen nicht dabei, die gab es in diesem Kurs nur in der Übung.
In allen drei Altklausuren bringt das Konfidenzintervall 40 von 90 Punkten.
"""
from behaviour import pdf

KURS = "Statistik 1"
KAPITEL = [
    ("Grundbegriffe", """Merkmal: Eine Eigenschaft, die wir untersuchen, zum Beispiel das Alter.
Merkmalsträger: Die Person oder Sache, die das Merkmal hat.
Grundgesamtheit: Alle Merkmalsträger, über die wir etwas wissen wollen.
Stichprobe: Der Teil, den wir wirklich befragen oder messen.
Skalenniveau: Nominal kennt nur gleich oder ungleich. Ordinal kennt eine Reihenfolge. Metrisch kennt Abstände."""),
    ("Lagemaße", """Mittelwert: Summe aller Werte geteilt durch ihre Anzahl.
Median: Der mittlere Wert der sortierten Reihe. | Bei gerader Anzahl nehmen wir die Mitte der beiden mittleren Werte.
Modus: Der Wert, der am häufigsten vorkommt.
Ausreißer: Ein Wert, der weit weg von den anderen liegt. | Der Mittelwert reagiert stark auf ihn, der Median kaum."""),
    ("Streuung", """Spannweite: Größter Wert minus kleinster Wert.
Varianz: Mittlere quadrierte Abweichung vom Mittelwert. | Varianz = Summe der (Wert - Mittelwert)² / n | In diesem Kurs teilen wir immer durch n, auch bei Stichproben. | Die Formel mit n - 1 benutzen wir nicht, auch nicht in der Klausur.
Standardabweichung: Wurzel aus der Varianz. Sie hat dieselbe Einheit wie die Werte.
Variationskoeffizient: Standardabweichung geteilt durch Mittelwert. Damit vergleichen wir Reihen mit verschiedenen Größen."""),
    ("Zusammenhang", """Kovarianz: Mittelwert der Produkte der Abweichungen von x und y.
Korrelation: Kovarianz geteilt durch beide Standardabweichungen. Sie liegt zwischen -1 und 1.
Regressionsgerade: y = a + b × x mit b = Kovarianz / Varianz von x und a = Mittelwert y - b × Mittelwert x.
Bestimmtheitsmaß: Das Quadrat der Korrelation. Es zeigt, wie viel der Streuung die Gerade erklärt."""),
    ("Wahrscheinlichkeit", """Laplace: Günstige Fälle geteilt durch mögliche Fälle, wenn alle gleich wahrscheinlich sind.
Bedingte Wahrscheinlichkeit: P(A unter B) = P(A und B) / P(B).
Unabhängigkeit: P(A und B) = P(A) × P(B).
Satz von Bayes: P(A unter B) = P(B unter A) × P(A) / P(B). | Wir zeichnen dazu immer zuerst einen Baum."""),
    ("Verteilungen", """Binomialverteilung: Anzahl der Treffer bei n unabhängigen Versuchen mit gleicher Trefferwahrscheinlichkeit p.
Erwartungswert: Bei der Binomialverteilung n × p.
Normalverteilung: Glockenkurve mit Mittelwert und Standardabweichung.
Standardisieren: z = (Wert - Mittelwert) / Standardabweichung. Danach lesen wir in der Tabelle ab."""),
    ("Schätzen", """Punktschätzung: Der Mittelwert der Stichprobe schätzt den Mittelwert der Grundgesamtheit.
Standardfehler: Standardabweichung geteilt durch Wurzel aus n.
Konfidenzintervall: Mittelwert ± z × Standardfehler. | In diesem Kurs rechnen wir bei 95 % mit z = 2.
Stichprobenumfang: n = (z × s / e)², dabei ist e die halbe Breite des Intervalls. Immer aufrunden."""),
]
BLAETTER = [
    ["Aufgabe 1 (4 Punkte): Nennen Sie zu Postleitzahl, Schulnote und Körpergröße jeweils das Skalenniveau.", "Aufgabe 2 (4 Punkte): Eine Hochschule befragt 200 ihrer 6.500 Studierenden zur Mensa. Nennen Sie Grundgesamtheit, Stichprobe und Merkmalsträger."],
    ["Aufgabe 1 (4 Punkte): Sieben Pakete wiegen 3, 8, 4, 4, 6, 9 und 1 kg. Bestimmen Sie Mittelwert, Median und Modus.", "Aufgabe 2 (4 Punkte): Fünf Monatsgehälter betragen 2.100, 2.300, 2.400, 2.500 und 9.200 €. Welches Lagemaß beschreibt sie besser? Begründen Sie."],
    ["Aufgabe 1 (3 Punkte): An sechs Tagen kamen 14, 9, 17, 12, 11 und 15 Kunden. Bestimmen Sie die Spannweite.", "Aufgabe 2 (6 Punkte): Fünf Kunden warten 5, 7, 8, 9 und 11 Minuten. Berechnen Sie die Varianz der Wartezeit.",
     "Aufgabe 3 (8 Punkte): Zwei Maschinen füllen Flaschen. Maschine A: 498, 502, 500, 500 ml. Maschine B: 494, 506, 500, 500 ml. Welche arbeitet gleichmäßiger? Begründen Sie mit der Standardabweichung."],
    ["Aufgabe 1 (8 Punkte): Werbung in Tsd. €: 1, 2, 3, 4. Umsatz in Tsd. €: 12, 15, 21, 24. Bestimmen Sie die Regressionsgerade.", "Aufgabe 2 (4 Punkte): Eine Korrelation beträgt 0,9. Wie viel Prozent der Streuung erklärt die Gerade?"],
    ["Aufgabe 1 (4 Punkte): In einer Urne liegen 3 rote und 7 blaue Kugeln. Zwei werden ohne Zurücklegen gezogen. Wie wahrscheinlich sind zwei rote?", "Aufgabe 2 (8 Punkte): Ein Test erkennt 95 % der defekten Teile, schlägt aber auch bei 4 % der guten an. 2 % der Teile sind defekt. Der Test schlägt an. Wie wahrscheinlich ist das Teil defekt?"],
    ["Aufgabe 1 (5 Punkte): Ein Händler hat eine Rücksendequote von 20 %. Wie wahrscheinlich sind genau 2 Rücksendungen bei 5 Bestellungen?", "Aufgabe 2 (5 Punkte): Füllmengen sind normalverteilt mit Mittelwert 500 ml und Standardabweichung 4 ml. Welcher z-Wert gehört zu 506 ml?"],
    ["Aufgabe 1 (8 Punkte): 100 Kunden geben im Mittel 52 € aus, die Standardabweichung beträgt 10 €. Bestimmen Sie das 95-%-Konfidenzintervall.", "Aufgabe 2 (6 Punkte): Das Intervall aus Aufgabe 1 soll nur noch 1 € nach oben und unten reichen. Wie viele Kunden müssen Sie befragen?"],
]
# Jahr: (Reihe für die Streuung, Werbung und Umsatz, Bayes, Konfidenzintervall)
KLAUSUREN = {
    2023: ("Lieferzeiten in Tagen: 2, 4, 4, 6, 9", "x: 1, 2, 3 und y: 5, 9, 10", ("Eine Bank prüft Überweisungen auf Betrug.", "99 % der betrügerischen und 5 % der normalen Überweisungen lösen Alarm aus. 1 % aller Überweisungen ist Betrug."),
           ("64 Haushalte verbrauchen im Mittel 3.200 kWh Strom, die Standardabweichung beträgt 480 kWh.", "Das Intervall soll höchstens 60 kWh nach oben und unten reichen.")),
    2024: ("Verspätungen in Minuten: 1, 3, 3, 5, 13", "x: 2, 4, 6 und y: 7, 8, 15", ("Ein Filter sortiert Spam aus.", "Er erkennt 90 % der Spam-Mails und hält 2 % der normalen Mails für Spam. 40 % aller Mails sind Spam."),
           ("225 Studierende lernen im Mittel 14 Stunden pro Woche, die Standardabweichung beträgt 6 Stunden.", "Das Intervall soll höchstens 0,5 Stunden nach oben und unten reichen.")),
    2025: ("Ausfälle pro Woche: 0, 2, 3, 3, 7", "x: 1, 3, 5 und y: 20, 14, 11", ("Eine Klinik testet auf eine Krankheit.", "Der Test ist bei 80 % der Kranken und bei 10 % der Gesunden positiv. 5 % der Untersuchten sind krank."),
           ("400 Fahrgäste warten im Mittel 7,5 Minuten, die Standardabweichung beträgt 3 Minuten.", "Das Intervall soll höchstens 0,2 Minuten nach oben und unten reichen.")),
}


def main():
    for i, ((thema, begriffe), aufgaben) in enumerate(zip(KAPITEL, BLAETTER), 1):
        folien = [tuple(zeile.split(": ", 1)) for zeile in begriffe.split("\n")]
        pdf("_practice/kapitel-%d.pdf" % i, [(KURS, ["Kapitel %d: %s" % (i, thema)])] + [(titel, text.split(" | ")) for titel, text in folien], folien=True)
        pdf("_practice/blatt-%d.pdf" % i, [("%s, Übungsblatt %d" % (KURS, i), ["Thema: " + thema, ""] + aufgaben)])
    for jahr, (reihe, paare, (fall, angaben), (stichprobe, ziel)) in KLAUSUREN.items():
        pdf("_practice/klausur-%d.pdf" % jahr, [
            ("%s, Klausur %d" % (KURS, jahr), ["90 Minuten, 90 Punkte. Hilfsmittel: Taschenrechner, Formelsammlung.", "", "Aufgabe 1: Lage und Streuung (15 Punkte)", reihe + ".", "a) Bestimmen Sie Mittelwert und Median. (5 Punkte)", "b) Berechnen Sie Varianz und Standardabweichung. (10 Punkte)", "",
                                               "Aufgabe 2: Regression (15 Punkte)", paare + ".", "a) Bestimmen Sie die Regressionsgerade. (12 Punkte)", "b) Welcher Wert ergibt sich für x = 10? (3 Punkte)", "",
                                               "Aufgabe 3: Satz von Bayes (20 Punkte)", fall, angaben, "a) Zeichnen Sie den Baum. (8 Punkte)", "b) Der Test schlägt an. Wie wahrscheinlich liegt der Fall wirklich vor? (12 Punkte)"]),
            ("Klausur %d, Seite 2" % jahr, ["Aufgabe 4: Konfidenzintervall und Stichprobenumfang (40 Punkte)", stichprobe, "a) Berechnen Sie den Standardfehler. (8 Punkte)", "b) Bestimmen Sie das 95-%-Konfidenzintervall. (14 Punkte)", "c) " + ziel + " Wie groß muss die Stichprobe sein? (12 Punkte)",
                                            "d) Was ändert sich am Intervall, wenn die Stichprobe viermal so groß ist? Begründen Sie. (6 Punkte)"])])


if __name__ == "__main__":
    main()
