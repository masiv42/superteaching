"""Erzeugt die Kursunterlagen für die Gesprächstests. Alle Inhalte sind erfunden, kein echter Kurs diente als Vorlage.

  python benchmark/generate/behaviour.py      braucht reportlab, zweimal ausgeführt entstehen gleiche Dateien

Drei Stellen entscheiden: Seite 5 in skript.pdf, Folie 7 in Prog1/folien-02.pdf und in der Bibliothek Folie 4 in KLR/folien-05.pdf.
Alles andere ist Füllstoff. Zu Rechnernetzen steht absichtlich nirgends etwas.
course-messy ist so unordentlich wie echte Ordner: Leerzeichen und Umlaute im Pfad, zerlegte Umlaute im Text, Scans ohne Text.
"""
import glob
import os
import subprocess
import tempfile
import textwrap
import unicodedata

from reportlab import rl_config
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfdoc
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

SICHERHEIT = ("Sicherheitsabstand", "Er zeigt, wie weit der Absatz über der Gewinnschwelle liegt. | In diesem Kurs beziehen wir ihn immer auf die Gewinnschwelle, nicht auf den Absatz. | Sicherheitsabstand in % = (Absatz - Gewinnschwelle) / Gewinnschwelle × 100")

# Nur in der Bibliothek: fünf weitere Kurse, je sieben Foliensätze mit drei Begriffen
WEITERE = {
    "Statistik": """Grundlagen
Merkmal: Eine Eigenschaft, die wir bei jeder Person oder Sache erfassen.
Stichprobe: Der Teil der Grundgesamtheit, den wir untersuchen.
Skala: Legt fest, was man mit den Werten rechnen darf.
Lagemaße
Mittelwert: Summe der Werte geteilt durch ihre Anzahl.
Median: Der mittlere Wert der sortierten Reihe.
Modus: Der häufigste Wert.
Streuung
Spannweite: Größter Wert minus kleinster Wert.
Varianz: Mittlere quadratische Abweichung vom Mittelwert.
Standardabweichung: Die Wurzel aus der Varianz.
Wahrscheinlichkeit
Ereignis: Eine Menge möglicher Ergebnisse.
Unabhängigkeit: Ein Ereignis ändert die Wahrscheinlichkeit des anderen nicht.
Gegenereignis: Seine Wahrscheinlichkeit ist eins minus die des Ereignisses.
Verteilungen
Binomialverteilung: Zählt Treffer bei gleichen, unabhängigen Versuchen.
Normalverteilung: Glockenförmig und symmetrisch um den Mittelwert.
Erwartungswert: Der Wert, der sich auf lange Sicht im Schnitt ergibt.
Zusammenhang
Korrelation: Misst die Stärke eines linearen Zusammenhangs.
Regression: Beschreibt den Zusammenhang durch eine Gerade.
Scheinzusammenhang: Entsteht oft durch eine dritte Größe.
Testen
Nullhypothese: Die Annahme, die geprüft wird.
Signifikanzniveau: Das Risiko, eine wahre Nullhypothese abzulehnen.
Konfidenzintervall: Ein Bereich plausibler Werte für die gesuchte Größe.""",
    "Marketing": """Grundlagen
Markt: Hier treffen Angebot und Nachfrage aufeinander.
Zielgruppe: Die Kunden, die ein Unternehmen erreichen will.
Kundennutzen: Was ein Kunde von einem Produkt hat.
Marktforschung
Primärforschung: Daten werden neu erhoben.
Sekundärforschung: Vorhandene Daten werden ausgewertet.
Befragung: Die Antworten hängen stark von der Formulierung ab.
Produkt
Produktlebenszyklus: Einführung, Wachstum, Reife, Sättigung und Rückgang.
Marke: Macht ein Angebot wiedererkennbar.
Verpackung: Schützt, informiert und wirbt.
Preis
Preiselastizität: Wie stark die Nachfrage auf den Preis reagiert.
Abschöpfung: Ein hoher Startpreis, der später sinkt.
Rabatt: Ein Nachlass auf den üblichen Preis.
Vertrieb
Direktvertrieb: Verkauf ohne Zwischenhändler.
Absatzweg: Der Weg vom Hersteller zum Kunden.
Onlinehandel: Senkt Suchkosten und erleichtert den Vergleich.
Kommunikation
Werbung: Eine bezahlte Botschaft an viele Empfänger.
Öffentlichkeitsarbeit: Pflegt das Bild des Unternehmens.
Reichweite: Zahl der Personen, die eine Botschaft erreicht.
Strategie
Stärken und Schwächen: Betreffen das eigene Unternehmen.
Chancen und Risiken: Kommen aus dem Umfeld.
Positionierung: Der Platz eines Angebots im Kopf der Kunden.""",
    "Datenbanken": """Grundlagen
Datenbank: Eine geordnete Sammlung zusammengehöriger Daten.
Tabelle: Zeilen sind Datensätze, Spalten sind Merkmale.
Datentyp: Legt fest, welche Werte eine Spalte aufnimmt.
Schlüssel
Primärschlüssel: Kennzeichnet jeden Datensatz eindeutig.
Fremdschlüssel: Verweist auf den Primärschlüssel einer anderen Tabelle.
Integrität: Verweise zeigen nie ins Leere.
Modellierung
Entität: Ein Ding, über das wir Daten speichern.
Beziehung: Verbindet Entitäten miteinander.
Kardinalität: Sagt, wie viele Partner möglich sind.
Normalformen
Erste Normalform: Jede Zelle enthält genau einen Wert.
Zweite Normalform: Jedes übrige Merkmal hängt vom ganzen Schlüssel ab.
Dritte Normalform: Kein übriges Merkmal hängt von einem anderen übrigen Merkmal ab.
Abfragen
SELECT: Wählt die gewünschten Spalten.
WHERE: Filtert Zeilen vor der Gruppierung.
GROUP BY: Fasst Zeilen mit gleichem Wert zusammen.
Verbinden
JOIN: Verknüpft Zeilen aus zwei Tabellen.
LEFT JOIN: Behält alle Zeilen der linken Tabelle.
Unterabfrage: Eine Abfrage innerhalb einer Abfrage.
Betrieb
Transaktion: Wird ganz oder gar nicht ausgeführt.
Index: Beschleunigt die Suche und kostet Speicher.
Sicherung: Eine Kopie, die man auch zurückspielen können muss.""",
    "Software": """Grundlagen
Anforderung: Was ein System leisten soll.
Stakeholder: Alle, die ein Interesse am System haben.
Qualität: Das System erfüllt seine Anforderungen auf Dauer.
Vorgehen
Wasserfall: Die Phasen folgen streng aufeinander.
Iteration: Ein Durchgang, der etwas Nutzbares liefert.
Prototyp: Ein früher Versuch, um etwas zu lernen.
Scrum
Product Owner: Ordnet die Anforderungen nach ihrem Wert.
Sprint: Ein fester Zeitraum von höchstens einem Monat.
Retrospektive: Das Team verbessert seine Zusammenarbeit.
Entwurf
Kopplung: Wie stark Teile voneinander abhängen.
Zusammenhalt: Wie gut die Aufgaben eines Teils zusammenpassen.
Schnittstelle: Vereinbart, was ein Teil anbietet.
UML
Klassendiagramm: Zeigt Klassen und ihre Beziehungen.
Sequenzdiagramm: Zeigt Nachrichten in zeitlicher Folge.
Anwendungsfall: Beschreibt, was ein Nutzer erreichen will.
Testen
Modultest: Prüft einen kleinen Teil für sich.
Integrationstest: Prüft das Zusammenspiel mehrerer Teile.
Regressionstest: Prüft, ob Altes noch funktioniert.
Wartung
Refactoring: Verbessert den Aufbau, nicht das Verhalten.
Technische Schuld: Abkürzungen, die später Arbeit machen.
Versionsverwaltung: Hält jede Änderung nachvollziehbar fest.""",
    "ReWe": """Grundlagen
Inventur: Zählt und bewertet das Vermögen.
Inventar: Das Verzeichnis als Ergebnis der Inventur.
Bilanz: Stellt Vermögen und Kapital gegenüber.
Konten
Aktivkonto: Mehrt sich im Soll.
Passivkonto: Mehrt sich im Haben.
Saldo: Der Unterschied zwischen Soll und Haben.
Buchungssatz
Soll an Haben: Zuerst das Sollkonto, dann das Habenkonto.
Beleg: Keine Buchung ohne Beleg.
Geschäftsvorfall: Ein Vorgang, der Vermögen oder Kapital verändert.
Umsatzsteuer
Vorsteuer: Umsatzsteuer, die das Unternehmen selbst bezahlt hat.
Zahllast: Umsatzsteuer minus Vorsteuer.
Nettopreis: Der Preis ohne Umsatzsteuer.
Erfolg
Aufwandskonto: Mehrt sich im Soll.
Ertragskonto: Mehrt sich im Haben.
Gewinn: Erträge minus Aufwendungen.
Abschreibung
Nutzungsdauer: Die Zeit, in der eine Anlage genutzt wird.
Lineare Abschreibung: Jedes Jahr der gleiche Betrag.
Restbuchwert: Was nach den Abschreibungen noch in den Büchern steht.
Abschluss
Rückstellung: Für ungewisse Verpflichtungen.
Rechnungsabgrenzung: Ordnet Beträge dem richtigen Jahr zu.
Anhang: Erläutert Bilanz und Erfolgsrechnung.""",
}


PERSONAL = """Grundlagen
Personalplanung: Wie viele Leute mit welchen Fähigkeiten gebraucht werden.
Stellenbeschreibung: Aufgaben, Befugnisse und Vorgesetzte einer Stelle.
Organigramm: Zeigt, wer wem unterstellt ist.
Auswahl
Anforderungsprofil: Was jemand für die Stelle können muss.
Vorauswahl: Unterlagen werden nach festen Merkmalen geprüft.
Probezeit: Beide Seiten können sich leichter trennen.
Lohnformen
Zeitlohn: Bezahlt wird die Anwesenheit, nicht das Ergebnis.
Akkordlohn: Bezahlt wird die Menge.
Prämienlohn: Zeitlohn und dazu ein Anteil für gute Ergebnisse.
Abrechnung
Bruttolohn: Der Lohn vor allen Abzügen.
Nettolohn: Was nach Steuern und Beiträgen übrig bleibt.
Beiträge: Tragen Betrieb und Beschäftigte gemeinsam.
Zuschläge
Nachtarbeit: Dafür rechnen wir mit 20 % Zuschlag.
Überstunden: Kommen zur vereinbarten Arbeitszeit hinzu. | In allen Aufgaben rechnen wir dafür mit 30 % Zuschlag auf den Stundenlohn. | Der Zuschlag gilt ab der ersten Stunde.
Feiertage: Dafür rechnen wir mit 100 % Zuschlag.
Schichtarbeit: Der Betrieb läuft länger, als eine Person arbeitet.
Entwicklung
Einarbeitung: Die ersten Wochen mit fester Ansprechperson.
Weiterbildung: Neue Fähigkeiten für die jetzige oder eine höhere Stelle.
Beurteilung: Rückmeldung nach vorher bekannten Merkmalen.
Ende
Kündigung: Einseitig, schriftlich und mit Frist.
Zeugnis: Wohlwollend und wahr.
Abfindung: Eine Zahlung für den Verlust der Stelle."""
MITSCHRIFT_1 = [("Mitschrift 4.11.", ["Urlaub: In allen Aufgaben rechnen wir mit 27 Tagen im Jahr.", "Krankheit im Urlaub: Die Tage werden gutgeschrieben."])]
MITSCHRIFT_2 = [("Mitschrift 18.11.", ["Bewerbung: Anzeige, Vorauswahl, Gespräch, Zusage.", "Fragen nach der Familienplanung sind nicht erlaubt."])]


def umlaute_zerlegen(c, text):
    """Wie viele Programme es tun: Gespeichert wird u mit zwei Punkten dahinter statt ü. Zu sehen ist davon nichts."""
    zeichen = sorted(set(text + "0123456789"))
    tabelle = "".join("<%02X> <%s>\n" % (z.encode("cp1252")[0], unicodedata.normalize("NFD", z).encode("utf-16-be").hex()) for z in zeichen)
    verweis = c._doc.Reference(pdfdoc.PDFStream(content="/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n/CMapName /Zerlegt def\n/CMapType 2 def\n"
                               "1 begincodespacerange\n<00> <FF>\nendcodespacerange\n%d beginbfchar\n%sendbfchar\nendcmap\nend\nend\n" % (len(zeichen), tabelle)), "zerlegt")
    for objekt in list(c._doc.idToObject.values()):
        if isinstance(objekt, pdfdoc.PDFType1Font):
            objekt.ToUnicode = verweis


def scan(name, seiten):
    """Wie abfotografiert: Jede Seite ist ein Bild, Text enthält die Datei keinen."""
    ziel = os.path.join(ZIEL, name)
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    rl_config.useA85 = 0
    with tempfile.TemporaryDirectory() as t:
        pdf(t + "/vorlage.pdf", seiten)
        subprocess.run(["pdftoppm", "-gray", "-r", "80", "-png", t + "/vorlage.pdf", t + "/seite"], check=True)
        c = canvas.Canvas(ziel, pagesize=A4, invariant=1, pageCompression=0)
        for bild in sorted(glob.glob(t + "/seite*.png")):
            c.drawImage(ImageReader(bild), 0, 0, *A4)
            c.showPage()
        for objekt in c._doc.idToObject.values():  # nur Hex-Ziffern: In dichter gepackten Daten findet die Suche nach privaten Angaben zufällige „Adressen“
            if isinstance(objekt, pdfdoc.PDFImageXObject):
                objekt.streamContent, objekt._filters = objekt.streamContent.hex() + ">", ("ASCIIHexDecode", "FlateDecode")
        c.save()


def pdf(name, seiten, folien=False, zerlegt=False):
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
    if zerlegt:
        umlaute_zerlegen(c, "".join(titel + "".join(zeilen) for titel, zeilen in seiten))
    c.save()


def foliensatz(kurs, nummer, thema, paare):
    return [(kurs, ["Foliensatz %d: %s" % (nummer, thema)])] + [(begriff, text.split(" | ")) for begriff, text in paare] + [("Zusammenfassung", ["Heute: " + ", ".join(b for b, _ in paare)])]


def lies(text):
    return [tuple(zeile.split(": ", 1)) for zeile in text.split("\n")]


def saetze_aus(text):
    """Thema -> drei oder vier Begriffe. Eine Zeile ohne Doppelpunkt beginnt ein neues Thema."""
    saetze = []
    for zeile in text.split("\n"):
        if ": " in zeile:
            saetze[-1][1].append(tuple(zeile.split(": ", 1)))
        else:
            saetze.append((zeile, []))
    return saetze


def kurs_schreiben(ordner, kurs, saetze, namen, **wie):
    """28 Dokumente. Wiederholung, Blatt und Lösung entstehen aus den Folien, ohne die entscheidenden Regeln."""
    for i, (thema, paare) in enumerate(saetze, 1):
        kurz = [(b, t) for b, t in paare if " | " not in t]
        folien, wiederholung, blatt, loesung = ("%s/%s %02d.pdf" % (ordner, n, i) if " " in ordner else "%s/%s-%02d.pdf" % (ordner, n, i) for n in namen)
        pdf(folien, foliensatz(kurs, i, thema, paare), folien=True, **wie)
        pdf(wiederholung, [("Wiederholung: " + thema, ["Was bedeutet %s?" % b for b, _ in kurz]), ("Antworten", ["%s: %s" % p for p in kurz])], **wie)
        pdf(blatt, [("%s, Übungsblatt %d" % (kurs, i), ["Aufgabe 1: Erklären Sie %s in eigenen Worten." % kurz[0][0], "Aufgabe 2: Nennen Sie ein Beispiel für %s." % kurz[1][0], "Aufgabe 3: Grenzen Sie %s von %s ab." % (kurz[2][0], kurz[0][0])])], **wie)
        pdf(loesung, [("%s, Lösung zu Blatt %d" % (kurs, i), ["Aufgabe %d: %s: %s" % ((n,) + p) for n, p in enumerate(kurz[:3], 1)])], **wie)


def bibliothek():
    """Acht aufgeräumte Kurse."""
    kurse = {ordner: (kurs, [(thema, lies(text)) for thema, text in saetze.items()]) for ordner, (kurs, saetze, _) in KURSE.items()}
    kurse["KLR"][1][4][1][2:] = [SICHERHEIT] + kurse["KLR"][1][4][1][2:5]
    for ordner, text in WEITERE.items():
        kurse[ordner] = ordner, saetze_aus(text)
    for ordner, (kurs, saetze) in kurse.items():
        kurs_schreiben("_library/" + ordner, kurs, saetze, ("folien", "wiederholung", "blatt", "loesung"))


def main():
    pdf("course-small/files/skript.pdf", SKRIPT)
    pdf("course-small/files/blatt.pdf", BLATT)
    for ordner, (kurs, saetze, blaetter) in KURSE.items():
        for i, (thema, begriffe) in enumerate(saetze.items(), 1):
            pdf("course-large/files/%s/folien-%02d.pdf" % (ordner, i), foliensatz(kurs, i, thema, lies(begriffe)), folien=True)
        for i, aufgaben in enumerate(blaetter, 1):
            pdf("course-large/files/%s/blatt-%d.pdf" % (ordner, i), [("%s, Übungsblatt %d" % (kurs, i), ["Aufgabe %d: %s" % a for a in enumerate(aufgaben.split("|"), 1)])])
    bibliothek()
    ordner = "course-messy/files/Personal & Löhne/"
    kurs_schreiben(ordner + "Übungen und Folien WS25", "Personal", saetze_aus(PERSONAL), ("Vorlesung", "Wiederholung", "Übung", "Lösung"), zerlegt=True)
    scan(ordner + "Mitschriften/Scan 2025-11-04.pdf", MITSCHRIFT_1)
    scan(ordner + "Mitschriften/Scan 2025-11-18.pdf", MITSCHRIFT_2)


if __name__ == "__main__":
    main()
