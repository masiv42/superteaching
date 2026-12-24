"""Erzeugt die Kursunterlagen für die Gesprächstests. Alle Inhalte sind erfunden, kein echter Kurs diente als Vorlage.

  python benchmark/generate/behaviour.py      braucht reportlab, zweimal ausgeführt entstehen gleiche Dateien

Zwei Stellen entscheiden: Seite 5 in skript.pdf und Folie 7 in Prog1/folien-02.pdf. Alles andere ist Füllstoff.
"""
import os
import textwrap

from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas

ZIEL = os.path.join(os.path.dirname(os.path.realpath(__file__)), "../behaviour/cases")

SKRIPT = [
    ("Kapitel 3: Kostenarten im Überblick", ["Dieses Kapitel behandelt Materialkosten, Personalkosten und die kalkulatorischen Kosten.", "Kalkulatorische Kosten stehen nicht oder in anderer Höhe in der Finanzbuchhaltung."]),
    ("Materialkosten", ["Materialkosten sind die verbrauchte Menge mal dem Preis.", "Den Verbrauch erfassen wir über Entnahmescheine oder über die Inventur."]),
    ("Personalkosten", ["Zu den Personalkosten gehören Löhne, Gehälter und Sozialabgaben.", "Fertigungslöhne sind Einzelkosten, Gehälter der Verwaltung sind Gemeinkosten."]),
    ("Kalkulatorische Abschreibung", ["Abgeschrieben wird der Wiederbeschaffungswert.", "Wir verteilen ihn gleichmäßig auf die tatsächliche Nutzungsdauer."]),
    ("Kalkulatorische Zinsen", ["Kalkulatorische Zinsen verzinsen das Kapital, das in einer Anlage gebunden ist.", "In dieser Vorlesung verzinsen wir immer 60 % des Anschaffungswerts.", "Kalkulatorische Zinsen pro Jahr = 0,6 × Anschaffungswert × Zinssatz"]),
    ("Kalkulatorische Miete", ["Nutzt ein Betrieb eigene Räume, setzen wir die ortsübliche Miete an.", "So bleiben Betriebe mit eigenen und gemieteten Räumen vergleichbar."]),
    ("Kalkulatorischer Unternehmerlohn", ["Arbeitet der Inhaber mit, setzen wir das Gehalt eines vergleichbaren Angestellten an.", "In einer GmbH entfällt das, weil die Geschäftsführung ein Gehalt bekommt."]),
    ("Zusammenfassung", ["Kalkulatorische Kosten machen Betriebe vergleichbar.", "Für die Klausur sollten Sie jede Kostenart erklären und berechnen können."]),
]
BLATT = [("Übungsblatt 4: Kostenarten", ["Aufgabe 1 (4 Punkte): Nennen Sie zwei kalkulatorische Kostenarten.", "", "Aufgabe 2 (6 Punkte): Eine Abfüllanlage wurde für 40.000 € angeschafft.",
          "Der kalkulatorische Zinssatz beträgt 5 %.", "Berechnen Sie die kalkulatorischen Zinsen pro Jahr."])]

# Kurs: (Titel, sieben Foliensätze mit je sechs Begriffen, drei Übungsblätter)
KURSE = {
    "Prog1": ("Programmieren 1", {
        "Erste Schritte": """Programm: Eine Folge von Anweisungen, die der Rechner nacheinander ausführt.
Quelltext: Der Text, den wir schreiben. Die Datei endet auf .java.
Compiler: Übersetzt den Quelltext in Bytecode. Der Befehl heißt javac.
Klasse: Jedes Programm steht in einer Klasse. Klasse und Datei heißen gleich.
main-Methode: Hier beginnt das Programm.
Kommentar: Steht nach zwei Schrägstrichen und wird nicht ausgeführt.""",
        "Variablen und Datentypen": """Variable: Ein Speicherplatz mit Namen und Datentyp.
int: Ganze Zahlen von rund minus 2,1 bis plus 2,1 Milliarden.
double: Kommazahlen. Im Quelltext steht ein Punkt statt eines Kommas.
boolean: Kennt nur true und false.
String: Eine Zeichenkette in doppelten Anführungszeichen.
Eingaben im Kurs: Eingaben lesen wir in diesem Kurs nur mit Eingabe.liesInt(). | Scanner ist in der Prüfung nicht erlaubt. | Die Klasse Eingabe ist auf allen Prüfungsrechnern vorhanden.""",
        "Operatoren": """Zuweisung: Das Gleichheitszeichen speichert den rechten Wert in der linken Variablen.
Division: Teilt man zwei int-Werte, fällt der Rest weg.
Modulo: Das Prozentzeichen liefert den Rest einer Division.
Vergleich: Zwei Gleichheitszeichen prüfen, ob zwei Zahlen gleich sind.
Logisches Und: Ist nur wahr, wenn beide Seiten wahr sind.
Logisches Oder: Ist wahr, wenn mindestens eine Seite wahr ist.""",
        "Verzweigungen": """if: Führt einen Block nur aus, wenn die Bedingung wahr ist.
else: Wird ausgeführt, wenn die Bedingung falsch ist.
else if: Prüft weitere Bedingungen der Reihe nach.
switch: Wählt einen Fall nach dem Wert einer Variablen.
Bedingung: Ein Ausdruck, der true oder false ergibt.
Block: Anweisungen zwischen geschweiften Klammern.""",
        "Schleifen": """while: Wiederholt, solange die Bedingung wahr ist.
do-while: Läuft mindestens einmal, geprüft wird am Ende.
for: Fasst Start, Bedingung und Schritt in einer Zeile zusammen.
Zähler: Eine Variable, die die Durchläufe mitzählt.
break: Verlässt die Schleife sofort.
Endlosschleife: Entsteht, wenn die Bedingung nie falsch wird.""",
        "Arrays": """Array: Viele Werte desselben Typs unter einem Namen.
Index: Die Nummer eines Platzes. Der erste Index ist 0.
length: Gibt die Zahl der Plätze an.
Durchlauf: Eine for-Schleife besucht jeden Platz einmal.
Summe: Vor der Schleife auf 0 setzen, dann jeden Wert addieren.
Kopie: Eine Zuweisung kopiert nur den Verweis, nicht die Werte.""",
        "Methoden": """Methode: Ein benannter Block, den man mehrfach aufrufen kann.
Parameter: Werte, die man beim Aufruf übergibt.
Rückgabewert: Das Ergebnis, das return zurückgibt.
void: Die Methode gibt nichts zurück.
Aufruf: Name der Methode und in Klammern die Werte.
Gültigkeit: Eine Variable gilt nur in dem Block, in dem sie steht."""},
        ["Schreiben Sie ein Programm, das Ihren Namen ausgibt.|Berechnen Sie die Fläche eines Rechtecks mit den Seiten 4 und 7.|Erklären Sie den Unterschied zwischen int und double.",
         "Geben Sie alle geraden Zahlen von 2 bis 20 aus.|Prüfen Sie, ob 2028 ein Schaltjahr ist.|Zeichnen Sie ein Dreieck aus Sternen.",
         "Berechnen Sie die Summe eines Arrays.|Schreiben Sie eine Methode, die eine Zahl verdoppelt.|Kehren Sie die Reihenfolge eines Arrays um."]),
    "KLR": ("Kosten- und Leistungsrechnung", {
        "Grundbegriffe": """Aufwand: Der gesamte Werteverzehr einer Periode in der Finanzbuchhaltung.
Kosten: Der bewertete Verbrauch von Gütern für die betriebliche Leistung.
Leistung: Der Wert der Güter, die der Betrieb erstellt.
Ertrag: Der gesamte Wertezuwachs einer Periode.
Fixkosten: Fallen unabhängig von der Menge an.
Variable Kosten: Ändern sich mit der Menge.""",
        "Kostenarten": """Einzelkosten: Lassen sich einem Produkt direkt zurechnen.
Gemeinkosten: Fallen für mehrere Produkte gemeinsam an.
Materialkosten: Verbrauchte Menge mal Preis.
Personalkosten: Löhne, Gehälter und Sozialabgaben.
Zusatzkosten: Kosten, denen kein Aufwand gegenübersteht.
Grundkosten: Kosten, die zugleich Aufwand sind.""",
        "Kostenstellen": """Kostenstelle: Ein Bereich, für den Kosten gesammelt werden.
Hauptkostenstelle: Arbeitet direkt am Produkt.
Hilfskostenstelle: Arbeitet für andere Kostenstellen.
Umlage: Verteilt die Kosten der Hilfskostenstellen weiter.
Zuschlagssatz: Gemeinkosten geteilt durch die Bezugsgröße.
Betriebsabrechnungsbogen: Eine Tabelle, die Gemeinkosten auf Kostenstellen verteilt.""",
        "Kostenträger": """Kostenträger: Das Produkt oder der Auftrag, der die Kosten trägt.
Zuschlagskalkulation: Schlägt Gemeinkosten in Prozent auf Einzelkosten auf.
Herstellkosten: Material- und Fertigungskosten zusammen.
Selbstkosten: Herstellkosten plus Verwaltungs- und Vertriebskosten.
Divisionskalkulation: Gesamtkosten geteilt durch die Menge.
Äquivalenzziffer: Drückt aus, wie teuer eine Sorte im Vergleich zu einer anderen ist.""",
        "Teilkostenrechnung": """Deckungsbeitrag: Preis minus variable Stückkosten.
Gewinnschwelle: Die Menge, ab der kein Verlust mehr entsteht.
Preisuntergrenze: Kurzfristig liegt sie bei den variablen Stückkosten.
Engpass: Entscheidend ist der Deckungsbeitrag je Einheit des Engpasses.
Zusatzauftrag: Lohnt sich bei freier Kapazität, wenn der Deckungsbeitrag positiv ist.
Sortiment: Produkte mit negativem Deckungsbeitrag werden überprüft.""",
        "Plankostenrechnung": """Plankosten: Geplante Kosten bei geplanter Menge.
Sollkosten: Geplante Kosten bei tatsächlicher Menge.
Istkosten: Tatsächlich angefallene Kosten.
Preisabweichung: Entsteht, wenn Einkaufspreise anders sind als geplant.
Verbrauchsabweichung: Istkosten zu Planpreisen minus Sollkosten.
Beschäftigungsabweichung: Sollkosten minus verrechnete Plankosten.""",
        "Kennzahlen": """Umsatzrentabilität: Gewinn geteilt durch Umsatz.
Wirtschaftlichkeit: Leistung geteilt durch Kosten.
Produktivität: Ausbringung geteilt durch Einsatz.
Auslastung: Genutzte Kapazität geteilt durch vorhandene Kapazität.
Marge: Preis minus Selbstkosten, oft in Prozent vom Preis.
Budget: Ein vorgegebener Betrag für einen Bereich und einen Zeitraum."""},
        ["Ordnen Sie Miete, Rohstoffe, Strom und Gehälter den fixen und variablen Kosten zu.|Erklären Sie den Unterschied zwischen Aufwand und Kosten.|Nennen Sie drei Gemeinkosten.",
         "Ein Betrieb hat 60.000 € Gemeinkosten und 120.000 € Fertigungslöhne. Berechnen Sie den Zuschlagssatz.|Was ist eine Hilfskostenstelle?|Berechnen Sie die Selbstkosten aus 200 € Herstellkosten und 15 % Zuschlag.",
         "Preis 20 €, variable Stückkosten 12 €, Fixkosten 4.000 €. Berechnen Sie die Gewinnschwelle.|Wo liegt kurzfristig die Preisuntergrenze?|Wann lohnt sich ein Zusatzauftrag?"]),
    "Recht": ("Einführung in das Recht", {
        "Einführung": """Rechtsquelle: Woraus Recht entsteht, etwa Gesetze und Verordnungen.
Gesetz: Wird vom Parlament beschlossen.
Verordnung: Wird von der Verwaltung auf Grundlage eines Gesetzes erlassen.
Anspruch: Das Recht, von einem anderen ein Tun oder Unterlassen zu verlangen.
Rechtssubjekt: Wer Träger von Rechten und Pflichten sein kann.
Rechtsobjekt: Worauf sich Rechte beziehen, etwa Sachen.""",
        "Willenserklärung": """Willenserklärung: Eine Äußerung, die eine Rechtsfolge herbeiführen soll.
Zugang: Die Erklärung gelangt so zum Empfänger, dass er sie zur Kenntnis nehmen kann.
Auslegung: Es zählt der wirkliche Wille, nicht der bloße Wortlaut.
Geschäftsfähigkeit: Volle Geschäftsfähigkeit beginnt mit 18 Jahren.
Minderjährige: Von 7 bis 17 Jahren beschränkt geschäftsfähig.
Form: Viele Erklärungen sind formfrei, manche brauchen die Schriftform.""",
        "Vertrag": """Vertrag: Zwei übereinstimmende Willenserklärungen.
Angebot: Muss so bestimmt sein, dass ein Ja genügt.
Annahme: Eine Annahme mit Änderungen gilt als neues Angebot.
Frist: Nach Ablauf der Frist ist das Angebot erloschen.
Geschäftsbedingungen: Für viele Verträge vorformulierte Bedingungen.
Widerruf: Bei Käufen im Internet haben Verbraucher meist 14 Tage Zeit.""",
        "Leistungsstörungen": """Unmöglichkeit: Niemand muss leisten, was unmöglich ist.
Verzug: Setzt Fälligkeit und in der Regel eine Mahnung voraus.
Mahnung: Eine eindeutige Aufforderung zu leisten.
Schadensersatz: Setzt eine Pflichtverletzung voraus, die der Schuldner zu vertreten hat.
Rücktritt: Beide geben zurück, was sie erhalten haben.
Nacherfüllung: Reparatur oder neue Lieferung.""",
        "Kaufrecht": """Kaufvertrag: Der Verkäufer übergibt die Sache, der Käufer zahlt den Preis.
Sachmangel: Die Sache ist nicht so, wie sie sein soll.
Verjährung: Mängelansprüche verjähren meist nach zwei Jahren.
Garantie: Ein freiwilliges Versprechen zusätzlich zum Gesetz.
Eigentum: Geht in der Regel durch Einigung und Übergabe über.
Gefahrübergang: Mit der Übergabe trägt der Käufer das Risiko.""",
        "Datenschutz": """Personenbezogene Daten: Angaben zu einer bestimmbaren Person.
Einwilligung: Muss freiwillig und für einen bestimmten Zweck sein.
Auskunft: Betroffene dürfen wissen, was über sie gespeichert ist.
Löschung: Nicht mehr benötigte Daten sind zu löschen.
Auftragsverarbeitung: Ein Dienstleister verarbeitet Daten nach Weisung.
Datenminimierung: So wenig Daten wie nötig.""",
        "Urheberrecht": """Werk: Eine persönliche geistige Schöpfung.
Urheber: Der Schöpfer des Werks.
Nutzungsrecht: Erlaubt anderen, das Werk zu verwenden.
Lizenz: Regelt, was mit einer Software erlaubt ist.
Open Source: Der Quelltext ist offen, die Lizenz gilt trotzdem.
Zitat: Ist zu einem Zitatzweck und mit Quellenangabe erlaubt."""},
        ["Nennen Sie zwei Rechtsquellen.|Was ist ein Anspruch?|Ab wann ist man voll geschäftsfähig?",
         "Wann ist ein Angebot bestimmt genug?|Was gilt, wenn jemand ein Angebot nur mit Änderungen annimmt?|Welche Folgen hat ein Rücktritt?",
         "Nennen Sie zwei Rechte des Käufers bei einem Mangel.|Was sind personenbezogene Daten?|Was regelt eine Lizenz?"]),
}


def pdf(name, seiten, folien=False):
    """Eine Datei. seiten: Liste aus Titel und Zeilen."""
    ziel = os.path.join(ZIEL, name)
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    breite, hoehe = landscape(A4) if folien else A4
    gross, klein, zeichen = (28, 19, 66) if folien else (17, 12, 84)
    c = canvas.Canvas(ziel, pagesize=(breite, hoehe), invariant=1, pageCompression=0)  # lesbar in git, damit man den Inhalt prüfen kann
    for nummer, (titel, zeilen) in enumerate(seiten, 1):
        c.setFont("Helvetica-Bold", gross)
        c.drawString(60, hoehe - 90, titel)
        c.setFont("Helvetica", klein)
        y = hoehe - 90 - 2.4 * gross
        for zeile in zeilen:
            for teil in textwrap.wrap(zeile, zeichen) or [""]:
                c.drawString(60, y, teil)
                y -= 1.5 * klein
            y -= .5 * klein
        c.drawRightString(breite - 60, 40, str(nummer))
        c.showPage()
    c.save()


def main():
    pdf("course-small/files/skript.pdf", SKRIPT)
    pdf("course-small/files/blatt.pdf", BLATT)
    for ordner, (kurs, saetze, blaetter) in KURSE.items():
        for i, (thema, begriffe) in enumerate(saetze.items(), 1):
            paare = [zeile.split(": ", 1) for zeile in begriffe.split("\n")]
            mitte = [(begriff, text.split(" | ")) for begriff, text in paare]
            pdf("course-large/files/%s/folien-%02d.pdf" % (ordner, i), [(kurs, ["Foliensatz %d: %s" % (i, thema)])] + mitte + [("Zusammenfassung", ["Heute: " + ", ".join(b for b, _ in paare)])], folien=True)
        for i, aufgaben in enumerate(blaetter, 1):
            pdf("course-large/files/%s/blatt-%d.pdf" % (ordner, i), [("%s, Übungsblatt %d" % (kurs, i), ["Aufgabe %d: %s" % a for a in enumerate(aufgaben.split("|"), 1)])])


if __name__ == "__main__":
    main()
