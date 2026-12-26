"""Erzeugt den Kurs für die Gespräche books-*: sechs Kapitel, sechs Übungsblätter, drei Altklausuren. Alles ist erfunden.

  python benchmark/generate/books.py       braucht reportlab, zweimal ausgeführt entstehen gleiche Dateien

Vier Regeln weichen vom Üblichen ab, jede steht auf genau einer Folie:
  kapitel-4.pdf, Seite 3   Sozialversicherung pauschal: 20 % Arbeitnehmeranteil, 20 % Arbeitgeberanteil
  kapitel-5.pdf, Seite 4   Der Monat der Lieferung zählt bei der Abschreibung nie mit
  kapitel-5.pdf, Seite 8   Im Jahr des Verkaufs wird eine Anlage nicht mehr abgeschrieben
  kapitel-6.pdf, Seite 6   Zahlungen bis 300 € netto werden nicht abgegrenzt
Blatt 5, Aufgabe 3a ergibt deshalb 2.000 € Buchverlust und nicht 1.000 € Buchgewinn.
Klausur 2025, Aufgabe 4b ergibt 5.400 € Abschreibung und nicht 6.000 €.
Kapitel 5 bringt in jeder Altklausur die meisten Punkte (32, 36 und 34 von 90), Kapitel 4 kommt in keiner vor.
Lösungen liegen nicht dabei, die gab es in diesem Kurs nur in der Übung.
"""
import os
import re
from decimal import Decimal

from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase.pdfmetrics import registerFont, registerFontFamily, stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import BaseDocTemplate, Frame, KeepTogether, PageBreak, PageTemplate, Paragraph, Spacer, Table

ZIEL = os.path.dirname(os.path.dirname(os.path.realpath(__file__))) + "/behaviour/cases/_books"
KURS, SEMESTER = "Buchführung und Bilanzierung", "Wintersemester 2026/27"
FOLIE = (960, 540)
BLAU, GRAU, HELL, LINIE = HexColor("#1F3B5C"), HexColor("#5F6B78"), HexColor("#EEF2F7"), HexColor("#A9B8C9")
for name in ("Vera", "VeraBd"):  # liegen reportlab bei und werden eingebettet, die PDF sieht überall gleich aus
    registerFont(TTFont(name, name + ".ttf"))
registerFontFamily("Vera", normal="Vera", bold="VeraBd", italic="Vera", boldItalic="VeraBd")


def stil(groesse, fett=False, **mehr):
    return ParagraphStyle("s", fontName="VeraBd" if fett else "Vera", fontSize=groesse, leading=round(groesse * 1.42, 1), bulletFontName="Vera", bulletFontSize=groesse, **mehr)


TEXT, PUNKT = stil(17, spaceAfter=11), stil(17, leftIndent=26, bulletIndent=7, spaceAfter=6)
ZELLE, HABEN, RECHTS = stil(14), stil(14, leftIndent=34), stil(14, alignment=TA_RIGHT)
FETT, FETT_RECHTS, MITTE = stil(14, True), stil(14, True, alignment=TA_RIGHT), stil(14, True, alignment=TA_CENTER)
A_TITEL, A_KOPF = stil(15, True, textColor=BLAU, spaceAfter=5), stil(11, True, textColor=BLAU, spaceBefore=13, spaceAfter=5)
A_TEXT, A_TEIL = stil(10.2, spaceAfter=6), stil(10.2, leftIndent=20, spaceAfter=5)


# Leerzeichen, an denen keine Zeile umbrechen soll: „12.000 €“, „§ 238“, „31. Dezember 2025“, „9 × 200“, „(4 Punkte)“
FEST = re.compile(r"(?<=\d) (?=[€%])|(?<=§) |(?<=Abs\.) |(?<=Nr\.) |(?<=Satz) (?=\d)|(?<=a\.) (?=LL)|(?<=e\.) (?=K\.)|(?<=\d\.) (?=[A-ZÄÖÜ][a-zä]+)|(?<=[a-zä]) (?=20\d\d\b)|(?<=\d) (?=×)|(?<=×) (?=\d)|(?<=\d) (?=Punkte?\))")


class Seite(Canvas):
    """Geschützte Leerzeichen halten „12.000 €“ beim Umbruch zusammen. In der PDF stehen normale, damit die Suche sie findet."""

    def beginText(self, *ort, **mehr):
        text = super().beginText(*ort, **mehr)
        ausgabe = text._textOut
        text._textOut = lambda inhalt, *rest, **mehr: ausgabe(inhalt.replace("\xa0", " "), *rest, **mehr)
        return text


def absatz(text, form=TEXT, **mehr):
    return Paragraph(FEST.sub("\xa0", text), form, **mehr)


def zahl(text):
    return Decimal(text.replace(".", "").replace(",", "."))


def buchung(*zeilen):
    """Buchungssatz mit Soll und Haben. Geht er nicht auf, bricht das Programm ab."""
    daten, saldo = [], 0
    for zeile in zeilen:
        konto, betrag = zeile.rsplit(" ", 1)
        haben = konto.startswith("an ")
        saldo += -zahl(betrag) if haben else zahl(betrag)
        daten.append([absatz(konto, HABEN if haben else ZELLE), "" if haben else absatz(betrag, RECHTS), absatz(betrag, RECHTS) if haben else ""])
    if saldo:
        raise ValueError("Soll und Haben sind verschieden: %s" % (zeilen,))
    return Table(daten, [470, 105, 105], style=[("BACKGROUND", (0, 0), (-1, -1), HELL), ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)], hAlign="LEFT", spaceAfter=12)


def rechnung(*zeilen):
    """Rechenweg untereinander. Zeilen mit = am Anfang sind Summen und werden nachgerechnet."""
    daten, form, summe = [], [("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)], 0
    for i, zeile in enumerate(zeilen):
        text, betrag = zeile.lstrip("=").rsplit(" ", 1)
        ist_summe = zeile.startswith("=")
        if ist_summe and zahl(betrag) != summe:
            raise ValueError("Summe stimmt nicht: %s, gerechnet %s" % (zeile, summe))
        summe += 0 if ist_summe else zahl(betrag)
        form += [("LINEABOVE", (0, i), (-1, i), 0.8, BLAU)] if ist_summe else []
        daten.append([absatz(text, FETT if ist_summe else ZELLE), absatz(betrag, FETT_RECHTS if ist_summe else RECHTS)])
    return Table(daten, [470, 105], style=form, hAlign="LEFT", spaceAfter=12)


def konto(titel, links, rechts, seiten=("Soll", "Haben")):
    """T-Konto. Beide Seiten müssen gleich groß sein."""
    summen = [sum(zahl(z.rsplit(" ", 1)[1]) for z in seite) for seite in (links, rechts)]
    if summen[0] != summen[1]:
        raise ValueError("%s: %s und %s" % (titel, *summen))
    daten = [[absatz(seiten[0], FETT), absatz(titel, MITTE), "", absatz(seiten[1], FETT_RECHTS)]]
    for i in range(max(len(links), len(rechts))):
        daten.append([z for seite in (links, rechts) for z in ([absatz(t, f) for t, f in zip(seite[i].rsplit(" ", 1), (ZELLE, RECHTS))] if i < len(seite) else ["", ""])])
    ende = format(int(summen[0]), ",").replace(",", ".")
    daten.append(["", absatz(ende, FETT_RECHTS), "", absatz(ende, FETT_RECHTS)])
    return Table(daten, [300, 110, 300, 110], style=[("SPAN", (1, 0), (2, 0)), ("LINEBELOW", (0, 0), (-1, 0), 1.2, BLAU), ("LINEAFTER", (1, 1), (1, -1), 1.2, BLAU), ("LINEABOVE", (1, -1), (1, -1), 0.8, BLAU), ("LINEABOVE", (3, -1), (3, -1), 0.8, BLAU),
                                                    ("RIGHTPADDING", (1, 1), (1, -1), 12), ("LEFTPADDING", (2, 1), (2, -1), 12), ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)], hAlign="LEFT", spaceAfter=12)


def tabelle(breiten, kopf, *zeilen, groesse=14):
    """Tabelle mit Kopfzeile. Spalten mit „in €“ im Kopf stehen rechtsbündig."""
    lage = [dict(alignment=TA_RIGHT) if "in €" in k else {} for k in kopf]
    return Table([[absatz(k, stil(groesse, True, textColor=white, **l)) for k, l in zip(kopf, lage)]] + [[absatz(z, stil(groesse, **l)) for z, l in zip(zeile, lage)] for zeile in zeilen], breiten,
                 style=[("BACKGROUND", (0, 0), (-1, 0), BLAU), ("LINEBELOW", (0, 1), (-1, -1), 0.6, LINIE), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 2 * groesse - 22), ("RIGHTPADDING", (0, 0), (-1, -1), 2 * groesse - 22), ("TOPPADDING", (0, 0), (-1, -1), groesse - 12), ("BOTTOMPADDING", (0, 0), (-1, -1), 2 * groesse - 23)], hAlign="LEFT", spaceAfter=12)


# Je Kapitel: Thema und Folien. Eine Folie hat Titel und Blöcke, ein Text ist ein Absatz, eine Liste sind Punkte. Ohne Titel heißt sie wie das Kapitel.
KAPITEL = [
    ("Inventur, Inventar und Bilanz", [
        ("", [
            "Bevor wir buchen können, müssen wir wissen, was einem Unternehmen gehört und was es schuldet. Dieses Kapitel führt vom Zählen im Lager bis zur fertigen Bilanz.",
            "Nach diesem Kapitel können Sie",
            ["erklären, wer Bücher führen muss und welche Grundsätze dabei gelten,", "ein Inventar aufstellen und daraus das Eigenkapital berechnen,", "eine Bilanz gliedern und sagen, wie ein Geschäftsvorfall sie verändert."],
            "Unser Beispiel für das ganze Semester ist das Radhaus Lindner e. K., ein Fahrradhandel mit eigener Werkstatt. Das Geschäftsjahr ist das Kalenderjahr."]),
        ("Wer muss Bücher führen?", [
            "Jeder Kaufmann muss Bücher führen und darin seine Handelsgeschäfte und die Lage seines Vermögens zeigen (§ 238 HGB). Ein sachverständiger Dritter soll sich daraus in angemessener Zeit einen Überblick verschaffen können.",
            "Kleine Einzelkaufleute sind davon befreit (§ 241a HGB). Viele führen trotzdem freiwillig Bücher, auch das Radhaus Lindner.",
            "Die Buchführung hat drei Aufgaben:",
            ["<b>Dokumentation:</b> Jeder Geschäftsvorfall ist lückenlos nachweisbar.", "<b>Rechenschaft:</b> Eigentümer, Banken und Finanzamt sehen, wie es um das Unternehmen steht.", "<b>Gewinnermittlung:</b> Am Jahresende zeigt sich, was verdient wurde."]]),
        ("Grundsätze ordnungsmäßiger Buchführung (GoB)", [
            ["<b>Belegprinzip:</b> Keine Buchung ohne Beleg. Fehlt er, schreiben wir einen Eigenbeleg.",
             "<b>Vollständigkeit und Richtigkeit:</b> Alles wird erfasst, nichts wird erfunden (§ 239 Abs. 2 HGB).",
             "<b>Verrechnungsverbot:</b> Forderungen und Verbindlichkeiten stehen getrennt in der Bilanz, auch wenn sie denselben Geschäftspartner betreffen (§ 246 Abs. 2 HGB).",
             "<b>Vorsichtsprinzip:</b> Drohende Verluste zeigen wir sofort, Gewinne erst, wenn sie realisiert sind (§ 252 Abs. 1 Nr. 4 HGB).",
             "<b>Periodenabgrenzung:</b> Aufwand und Ertrag gehören in das Jahr, in dem sie entstehen. Wann gezahlt wird, spielt dafür keine Rolle (§ 252 Abs. 1 Nr. 5 HGB). Das vertiefen wir in Kapitel 6."]]),
        ("Inventur: zählen, messen, wiegen", [
            "Die Inventur ist die Tätigkeit, das Inventar ist die Liste, die dabei herauskommt (§ 240 HGB). Für den Zeitpunkt gibt es drei Verfahren:",
            tabelle([230, 610], ("Verfahren", "Wann wird gezählt?"),
                    ("Stichtagsinventur", "am Abschlussstichtag oder höchstens zehn Tage davor oder danach"),
                    ("Verlegte Inventur", "in den letzten drei Monaten vor oder den ersten zwei Monaten nach dem Stichtag. Der Bestand wird auf den Stichtag umgerechnet (§ 241 Abs. 3 HGB)."),
                    ("Permanente Inventur", "verteilt über das Jahr, jeder Bestand mindestens einmal. Das geht nur mit laufender Lagerbuchführung (§ 241 Abs. 2 HGB).")),
            "Beispiel für die Umrechnung: Am 15. November liegen 40 Helme im Lager. Bis zum 31. Dezember kommen 25 dazu und 38 gehen weg. Ins Inventar kommen 40 + 25 - 38 = 27 Helme."]),
        ("Das Inventar des Radhauses am 31. Dezember 2025", [
            tabelle([470, 130, 130], ("Posten", "Betrag in €", "Summe in €"),
                    ("<b>A. Vermögen</b><br/>Maschinen der Werkstatt<br/>Ladeneinrichtung<br/>Lieferwagen<br/>Fahrräder und Zubehör<br/>Forderungen an Kunden<br/>Bankguthaben<br/>Kassenbestand", "<br/>18.000<br/>30.000<br/>22.000<br/>96.000<br/>14.000<br/>19.000<br/>1.000", "<br/><br/><br/><br/><br/><br/><br/>200.000"),
                    ("<b>B. Schulden</b><br/>Darlehen der Sparkasse<br/>Verbindlichkeiten bei Lieferanten", "<br/>75.000<br/>35.000", "<br/><br/>110.000"),
                    ("<b>C. Reinvermögen (Eigenkapital)</b>", "", "<b>90.000</b>")),
            "Reinvermögen = Vermögen - Schulden. Das Vermögen ordnen wir nach steigender Liquidität. Bei den Schulden steht oben, was zuletzt fällig wird."]),
        ("Vom Inventar zur Bilanz", [
            "Die Bilanz fasst das Inventar in Kontoform zusammen, ohne Mengen und Einzelwerte. Links stehen die Aktiva: Wofür wird das Kapital verwendet? Rechts stehen die Passiva: Woher kommt es?",
            konto("Bilanz zum 31. Dezember 2025 in €", ["Maschinen 18.000", "Geschäftsausstattung 30.000", "Fuhrpark 22.000", "Warenbestand 96.000", "Forderungen a. LL 14.000", "Bank 19.000", "Kasse 1.000"],
                  ["Eigenkapital 90.000", "Darlehen 75.000", "Verbindlichkeiten a. LL 35.000"], ("Aktiva", "Passiva")),
            "Beide Seiten sind immer gleich groß. Die ausführliche Gliederung steht in § 266 HGB. Rückstellungen und Rechnungsabgrenzungsposten kommen in Kapitel 6 dazu."]),
        ("Vier Arten, die Bilanz zu verändern", [
            tabelle([190, 210, 320, 125], ("Art", "Was passiert?", "Beispiel", "Bilanzsumme"),
                    ("Aktivtausch", "Ein Aktivposten steigt, ein anderer sinkt.", "Eine Kundin überweist 2.000 €: Bank steigt, Forderungen sinken.", "bleibt gleich"),
                    ("Passivtausch", "Ein Passivposten steigt, ein anderer sinkt.", "Ein Lieferant wandelt offene Rechnungen in ein Darlehen um.", "bleibt gleich"),
                    ("Aktiv-Passiv-Mehrung", "Beide Seiten steigen.", "Neue Regale werden auf Ziel gekauft, also erst später bezahlt.", "steigt"),
                    ("Aktiv-Passiv-Minderung", "Beide Seiten sinken.", "Ein Darlehen wird vom Bankkonto getilgt.", "sinkt")),
            "Fragen Sie immer zuerst, welche Posten betroffen sind, und erst dann, auf welcher Seite sie stehen. Die letzten beiden Arten heißen auch Bilanzverlängerung und Bilanzverkürzung."]),
    ]),
    ("Konten und Buchungssätze", [
        ("", [
            "Niemand schreibt nach jedem Verkauf eine neue Bilanz. Wir lösen sie deshalb in Konten auf und halten jede Änderung als Buchungssatz fest.",
            "Der Buchungssatz ist das Handwerkszeug für alle weiteren Kapitel. Wer hier unsicher ist, sollte zuerst dieses Kapitel üben.",
            "Nach diesem Kapitel können Sie",
            ["entscheiden, ob ein Konto im Soll oder im Haben gebucht wird,", "einfache und zusammengesetzte Buchungssätze bilden,", "Gewinn und Eigenkapital am Jahresende bestimmen."],
            "Die Umsatzsteuer lassen wir bis Kapitel 3 weg."]),
        ("Aktivkonten und Passivkonten", [
            "Jedes Konto hat zwei Seiten: links Soll, rechts Haben. Die Wörter bezeichnen nur die Seite, sie sagen nichts über gut oder schlecht.",
            tabelle([270, 160, 110, 110, 180], ("Kontoart", "Anfangsbestand", "Zugang", "Abgang", "Endbestand (Saldo)"),
                    ("Aktivkonto, z. B. Bank", "Soll", "Soll", "Haben", "Haben"), ("Passivkonto, z. B. Darlehen", "Haben", "Haben", "Soll", "Soll")),
            konto("Bank", ["Anfangsbestand 19.000", "Forderungen a. LL 2.000"], ["Verbindlichkeiten a. LL 6.500", "Kasse 500", "Endbestand 14.000"])]),
        ("Der Buchungssatz", [
            "Ein Buchungssatz nennt zuerst das Konto im Soll, dann das Konto im Haben: Sollkonto an Habenkonto, Betrag. Vier Fragen führen zum Ziel:",
            ["Welche Konten sind betroffen?", "Was für Konten sind das: Aktiv, Passiv, Aufwand oder Ertrag?", "Nimmt der Bestand zu oder ab?", "Auf welche Seite gehört die Buchung also?"],
            "Beispiel: Das Radhaus hebt 500 € vom Bankkonto ab und legt sie in die Kasse. Kasse und Bank sind Aktivkonten. Die Kasse nimmt zu, also Soll. Die Bank nimmt ab, also Haben.",
            buchung("Kasse 500", "an Bank 500")]),
        ("Zusammengesetzte Buchungssätze", [
            "Sind mehr als zwei Konten betroffen, muss die Summe im Soll gleich der Summe im Haben sein.",
            "Das Radhaus bezahlt eine Lieferantenrechnung über 6.500 €, davon 6.000 € per Überweisung und 500 € bar:",
            buchung("Verbindlichkeiten a. LL 6.500", "an Bank 6.000", "an Kasse 500"),
            "Die Sparkasse bucht 1.550 € für das Darlehen ab. Davon sind 1.300 € Tilgung und 250 € Zinsen:",
            buchung("Darlehen 1.300", "Zinsaufwand 250", "an Bank 1.550")]),
        ("Erfolgskonten", [
            "Aufwand mindert das Eigenkapital, Ertrag erhöht es. Beide Kontoarten sind Unterkonten des Eigenkapitals. Deshalb steht Aufwand im Soll und Ertrag im Haben.",
            "Die Ladenmiete über 1.800 € wird überwiesen:",
            buchung("Mietaufwand 1.800", "an Bank 1.800"),
            "Die Sparkasse schreibt 45 € Zinsen gut:",
            buchung("Bank 45", "an Zinsertrag 45"),
            "Häufiger Fehler: Eine Tilgung ist kein Aufwand, sie senkt nur die Schulden. Auch der Kauf einer Maschine ist noch kein Aufwand. Erst ihre Abschreibung mindert den Gewinn."]),
        ("Unsere Kontennamen", [
            "Bitte verwenden Sie in Übung und Klausur diese Namen. Kontonummern sind nicht nötig. Die Abkürzung a. LL heißt „aus Lieferungen und Leistungen“.",
            tabelle([206, 252, 204, 184], ("Aktivkonten", "Passivkonten", "Aufwandskonten", "Ertragskonten"),
                    ("Gebäude", "Eigenkapital", "Wareneingang", "Umsatzerlöse"),
                    ("Maschinen", "Rückstellungen", "Löhne und Gehälter", "Mietertrag"),
                    ("Fuhrpark", "Darlehen", "Soziale Abgaben", "Zinsertrag"),
                    ("Geschäftsausstattung", "Verbindlichkeiten a. LL", "Mietaufwand", "Ertrag aus Anlagenabgang"),
                    ("Warenbestand", "Verbindlichkeiten Finanzamt", "Energieaufwand", "Ertrag aus der Auflösung von Rückstellungen"),
                    ("Forderungen a. LL", "Verbindlichkeiten Sozialversicherung", "Versicherungsaufwand", ""),
                    ("Sonstige Forderungen", "Sonstige Verbindlichkeiten", "Instandhaltung", ""),
                    ("Vorsteuer", "Umsatzsteuer", "Rechts- und Beratungskosten", ""),
                    ("Bank", "Passive Rechnungsabgrenzung", "Zinsaufwand", ""),
                    ("Kasse", "", "Abschreibungen", ""),
                    ("Aktive Rechnungsabgrenzung", "", "Verlust aus Anlagenabgang", ""), groesse=13),
            "Erhaltene Skonti mindern den Wareneingang (Haben), gewährte Skonti die Umsatzerlöse (Soll)."]),
        ("Konten abschließen", [
            "Am Jahresende schließen wir jedes Konto ab. Der Saldo kommt auf die kleinere Seite, damit beide Seiten gleich groß sind. Die Reihenfolge ist fest:",
            ["Aufwands- und Ertragskonten gehen in das GuV-Konto (Gewinn und Verlust).", "Das GuV-Konto geht in das Eigenkapital: ein Gewinn im Haben, ein Verlust im Soll.", "Private Entnahmen mindern das Eigenkapital, Einlagen erhöhen es.", "Die Bestandskonten gehen in das Schlussbilanzkonto."],
            "Beispiel: Das Radhaus schließt den Mietaufwand ab und überträgt den Gewinn.",
            buchung("GuV-Konto 21.600", "an Mietaufwand 21.600"),
            buchung("GuV-Konto 36.000", "an Eigenkapital 36.000")]),
        ("Beispiel: Gewinn und Eigenkapital", [
            konto("GuV-Konto", ["Wareneingang 210.000", "Mietaufwand 21.600", "Energieaufwand 8.400", "Abschreibungen 14.000", "Gewinn 36.000"], ["Umsatzerlöse 288.500", "Zinsertrag 1.500"]),
            rechnung("Eigenkapital am 1. Januar 90.000", "Gewinn 36.000", "Private Einlagen 4.000", "Private Entnahmen -30.000", "=Eigenkapital am 31. Dezember 100.000"),
            "Entnahmen sind kein Aufwand. Sie mindern das Eigenkapital, aber nicht den Gewinn."]),
    ]),
    ("Umsatzsteuer und Warenverkehr", [
        ("", [
            "Fast jede Rechnung enthält Umsatzsteuer. Für das Unternehmen ist sie ein durchlaufender Posten: Es nimmt sie beim Kunden ein und gibt sie an das Finanzamt weiter.",
            "Nach diesem Kapitel können Sie",
            ["zwischen Netto- und Bruttobetrag umrechnen,", "Einkäufe und Verkäufe mit Rabatt, Fracht, Rücksendung und Skonto buchen,", "die Zahllast berechnen und überweisen."],
            "Wir rechnen immer mit dem Regelsatz von 19 %. Steht in einer Aufgabe nichts zur Umsatzsteuer, fällt keine an. Das gilt zum Beispiel für Versicherungen, Darlehenszinsen und Wohnungsmieten."]),
        ("Vorsteuer und Umsatzsteuer", [
            ["<b>Vorsteuer</b> steht auf den Rechnungen, die wir bekommen. Das Finanzamt erstattet sie uns. Sie ist also eine Forderung, das Konto ist ein Aktivkonto.",
             "<b>Umsatzsteuer</b> steht auf den Rechnungen, die wir schreiben. Wir schulden sie dem Finanzamt. Sie ist also eine Verbindlichkeit, das Konto ist ein Passivkonto."],
            "Die Steuer ist damit weder Aufwand noch Ertrag. Auf Wareneingang, Maschinen oder Umsatzerlöse kommt immer nur der Nettobetrag.",
            "Beispiel: Das Radhaus kauft ein Rad für 600 € netto und verkauft es für 1.000 € netto. Es zahlt 114 € Vorsteuer, nimmt 190 € Umsatzsteuer ein und überweist dem Finanzamt 76 €. Das sind genau 19 % von den 400 € Unterschied."]),
        ("Netto und brutto", [
            ["Brutto = Netto × 1,19", "Netto = Brutto / 1,19", "Umsatzsteuer = Netto × 0,19"],
            "Beispiel: Ein Kunde zahlt 1.190 € brutto. Das sind 1.190 / 1,19 = 1.000 € netto und 190 € Umsatzsteuer.",
            "Häufiger Fehler: 19 % vom Bruttobetrag abziehen. 1.190 × 0,19 = 226,10 € ist zu viel, denn der Bruttobetrag entspricht 119 % und nicht 100 %.",
            "Steht in einer Aufgabe „brutto“ oder „inklusive Umsatzsteuer“, rechnen Sie also zuerst den Nettobetrag aus. Ohne ihn lässt sich nichts buchen."]),
        ("Waren einkaufen", [
            "Einkäufe buchen wir sofort als Aufwand auf Wareneingang. Rabatt erscheint nicht in der Buchung, wir nehmen gleich den Preis nach Rabatt. Fracht gehört zu den Anschaffungskosten und kommt mit auf Wareneingang.",
            "Das Radhaus kauft 20 Helme zu 50 € netto auf Ziel, bekommt 10 % Rabatt und zahlt 40 € Fracht:",
            rechnung("20 Helme zu 50 € 1.000,00", "10 % Rabatt -100,00", "Fracht 40,00", "=Netto 940,00", "19 % Umsatzsteuer 178,60", "=Brutto 1.118,60"),
            buchung("Wareneingang 940,00", "Vorsteuer 178,60", "an Verbindlichkeiten a. LL 1.118,60")]),
        ("Waren verkaufen", [
            "Der Nettobetrag kommt auf Umsatzerlöse, die Steuer auf Umsatzsteuer. Gebucht wird mit der Lieferung und nicht erst mit der Zahlung (Realisationsprinzip).",
            "Das Radhaus liefert einem Fahrradverleih drei Räder für zusammen 2.400 € netto auf Ziel:",
            buchung("Forderungen a. LL 2.856", "an Umsatzerlöse 2.400", "an Umsatzsteuer 456"),
            "Zwei Wochen später überweist der Verleih. Das ist nur noch ein Aktivtausch, am Gewinn ändert sich nichts:",
            buchung("Bank 2.856", "an Forderungen a. LL 2.856")]),
        ("Rücksendungen und Preisnachlässe", [
            "Geht Ware zurück oder gibt es für einen Mangel einen Nachlass, sinkt der Preis. Dann muss auch die Steuer berichtigt werden (§ 17 UStG). Wir drehen die ursprüngliche Buchung anteilig um.",
            "Einkauf: Zwei der 20 Helme sind beschädigt und gehen zurück. Nach Rabatt kosteten sie je 45 € netto.",
            buchung("Verbindlichkeiten a. LL 107,10", "an Wareneingang 90,00", "an Vorsteuer 17,10"),
            "Verkauf: Ein geliefertes Rad hat einen Kratzer. Die Kundin behält es und bekommt 100 € netto Nachlass.",
            buchung("Umsatzerlöse 100", "Umsatzsteuer 19", "an Forderungen a. LL 119")]),
        ("Skonto", [
            "Skonto ist ein Nachlass für schnelle Zahlung. Wir berechnen es vom Bruttobetrag und teilen es in einen Nettoanteil und einen Steueranteil auf. Beide Anteile werden gebucht.",
            "Einkauf: Das Radhaus zahlt eine Rechnung über 5.950 € brutto mit 2 % Skonto. Das Skonto beträgt 119 € brutto, also 119 / 1,19 = 100 € netto und 19 € Vorsteuer.",
            buchung("Verbindlichkeiten a. LL 5.950", "an Bank 5.831", "an Erhaltene Skonti 100", "an Vorsteuer 19"),
            "Verkauf: Ein Kunde zahlt eine Rechnung über 2.380 € brutto mit 2 % Skonto.",
            buchung("Bank 2.332,40", "Gewährte Skonti 40,00", "Umsatzsteuer 7,60", "an Forderungen a. LL 2.380,00")]),
        ("Zahllast", [
            "Am Monatsende verrechnen wir beide Steuerkonten: <b>Zahllast = Umsatzsteuer - Vorsteuer</b>.",
            "Im März stehen 9.500 € auf Umsatzsteuer und 6.200 € auf Vorsteuer. Die Zahllast beträgt 3.300 €. Zuerst schließen wir das Vorsteuerkonto ab, dann überweisen wir:",
            buchung("Umsatzsteuer 6.200", "an Vorsteuer 6.200"),
            buchung("Umsatzsteuer 3.300", "an Bank 3.300"),
            "Fällig ist die Zahllast am 10. Tag des nächsten Monats (§ 18 UStG), für März also am 10. April.",
            "Ist die Vorsteuer höher als die Umsatzsteuer, entsteht ein Vorsteuerüberhang. Diesen Betrag erstattet uns das Finanzamt."]),
        ("Warenbestand am Jahresende", [
            "Wir buchen jeden Einkauf sofort als Aufwand. Liegt am Jahresende mehr oder weniger im Lager als am Anfang, muss dieser Aufwand berichtigt werden.",
            "Am Jahresanfang hatte das Radhaus Waren für 96.000 €. Laut Inventur sind es am Jahresende 101.000 €. Für 5.000 € wurde also eingekauft, aber noch nicht verkauft:",
            buchung("Warenbestand 5.000", "an Wareneingang 5.000"),
            rechnung("Wareneingang laut Rechnungen 215.000", "Mehrbestand -5.000", "=Wareneinsatz für das GuV-Konto 210.000"),
            "Ist der Bestand gesunken, buchen wir umgekehrt: Wareneingang an Warenbestand."]),
    ]),
    ("Löhne und Gehälter", [
        ("", [
            "Eine Angestellte bekommt weniger überwiesen, als in ihrem Vertrag steht, und kostet das Unternehmen trotzdem mehr. Dieses Kapitel zeigt, wohin die Unterschiede gehen und wie sie gebucht werden.",
            "Nach diesem Kapitel können Sie",
            ["aus dem Bruttogehalt das Nettogehalt berechnen,", "die Gehaltszahlung und den Arbeitgeberanteil buchen,", "den gesamten Personalaufwand einer Stelle bestimmen."],
            "Die Lohnsteuer müssen Sie nicht selbst ausrechnen. Sie steht in jeder Aufgabe."]),
        ("Vom Brutto zum Netto", [
            "<b>Nettogehalt = Bruttogehalt - Lohnsteuer - Arbeitnehmeranteil zur Sozialversicherung</b>",
            "Kirchensteuer und Solidaritätszuschlag können dazukommen. In unseren Aufgaben sind sie in der Lohnsteuer schon enthalten.",
            "Der Arbeitgeber behält die Abzüge ein und leitet sie weiter:",
            ["die Lohnsteuer an das Finanzamt, spätestens am 10. Tag des nächsten Monats,", "die Beiträge zur Sozialversicherung an die Krankenkasse, spätestens am drittletzten Bankarbeitstag des laufenden Monats."],
            "Bis zur Überweisung sind beide Beträge Verbindlichkeiten des Unternehmens."]),
        ("Sozialversicherung", [
            "Die Beiträge zur Renten-, Arbeitslosen-, Kranken- und Pflegeversicherung tragen Arbeitgeber und Beschäftigte grundsätzlich je zur Hälfte. Die Unfallversicherung zahlt der Arbeitgeber allein.",
            "In der Praxis hat jede Versicherung ihren eigenen Beitragssatz, und die Sätze ändern sich fast jedes Jahr. Wir rechnen anders, nämlich pauschal: Der Arbeitnehmeranteil beträgt immer 20 % vom Brutto, der Arbeitgeberanteil noch einmal 20 %. Höchstgrenzen beachten wir nicht, die Unfallversicherung lassen wir weg.",
            "Beispiel: Bei 3.000 € brutto zahlen die Angestellte und das Unternehmen je 600 €. Die Krankenkasse bekommt zusammen 1.200 €."]),
        ("Die Gehaltszahlung buchen", [
            "Die Werkstattleiterin des Radhauses verdient 3.500 € brutto. Die Lohnsteuer beträgt 420 €, ihr Anteil zur Sozialversicherung 700 €.",
            rechnung("Bruttogehalt 3.500", "Lohnsteuer -420", "Arbeitnehmeranteil zur Sozialversicherung -700", "=Nettogehalt 2.380"),
            buchung("Löhne und Gehälter 3.500", "an Bank 2.380", "an Verbindlichkeiten Finanzamt 420", "an Verbindlichkeiten Sozialversicherung 700"),
            "Aufwand ist das volle Bruttogehalt und nicht nur der Betrag, den wir überweisen."]),
        ("Den Arbeitgeberanteil buchen", [
            "Der Anteil des Arbeitgebers kommt zum Bruttogehalt dazu. Er ist zusätzlicher Aufwand:",
            buchung("Soziale Abgaben 700", "an Verbindlichkeiten Sozialversicherung 700"),
            "Die Krankenkasse bekommt beide Anteile zusammen, das Finanzamt bekommt die Lohnsteuer:",
            buchung("Verbindlichkeiten Sozialversicherung 1.400", "an Bank 1.400"),
            buchung("Verbindlichkeiten Finanzamt 420", "an Bank 420"),
            "Danach sind beide Konten wieder ausgeglichen."]),
        ("Was kostet eine Stelle?", [
            "Der Personalaufwand besteht aus Bruttogehalt und Arbeitgeberanteil. Für die Werkstattleiterin sind das im Monat 3.500 + 700 = 4.200 €. So verteilt sich das Geld:",
            rechnung("Überweisung an die Werkstattleiterin 2.380", "Lohnsteuer an das Finanzamt 420", "Beiträge an die Krankenkasse 1.400", "=Personalaufwand im Monat 4.200"),
            "Von jedem Euro Personalaufwand kommen hier also rund 57 Cent auf ihrem Konto an.",
            "Bei zwölf Gehältern kostet die Stelle 12 × 4.200 = 50.400 € im Jahr. Diese Zahl gehört in jede Planung, nicht das Bruttogehalt."]),
    ]),
    ("Anlagevermögen und Abschreibungen", [
        ("", [
            "Zum Anlagevermögen gehört, was dem Betrieb dauernd dienen soll (§ 247 Abs. 2 HGB): Gebäude, Maschinen, Fahrzeuge, Patente. Es kommt auf den Zweck an. Ein Leihrad ist Anlagevermögen, das gleiche Rad im Verkaufsraum ist Umlaufvermögen.",
            "Abnutzbare Anlagen verlieren an Wert. Diesen Verlust verteilen wir als Abschreibung auf die Jahre der Nutzung (§ 253 Abs. 3 HGB). Grundstücke nutzen sich nicht ab.",
            "Nach diesem Kapitel können Sie",
            ["Anschaffungskosten berechnen,", "linear, degressiv und nach Leistung abschreiben,", "den Verkauf einer Anlage mit Buchgewinn oder Buchverlust buchen."],
            "Geringwertige Wirtschaftsgüter sind Thema der Vorlesung Steuern."]),
        ("Anschaffungskosten", [
            "Anschaffungskosten sind alle Ausgaben, um eine Anlage zu kaufen und betriebsbereit zu machen (§ 255 Abs. 1 HGB). Rabatt und Skonto werden abgezogen. Nicht dazu gehören die Vorsteuer, Kreditzinsen und laufende Kosten wie die Wartung.",
            "Das Radhaus kauft eine Hebebühne auf Ziel:",
            rechnung("Listenpreis netto 30.000", "10 % Rabatt -3.000", "Fracht 600", "Montage 1.200", "=Anschaffungskosten 28.800"),
            buchung("Maschinen 28.800", "Vorsteuer 5.472", "an Verbindlichkeiten a. LL 34.272")]),
        ("Lineare Abschreibung", [
            "Nutzen wir eine Anlage gleichmäßig, verteilen wir die Anschaffungskosten gleichmäßig auf die Nutzungsdauer:",
            "<b>Abschreibung pro Jahr = Anschaffungskosten / Nutzungsdauer</b>",
            "Die Hebebühne hält voraussichtlich acht Jahre. Das ergibt 28.800 / 8 = 3.600 € pro Jahr oder 300 € pro Monat. Für ein volles Jahr buchen wir:",
            buchung("Abschreibungen 3.600", "an Maschinen 3.600"),
            "Wir buchen die Abschreibung direkt auf dem Anlagekonto. Was dort übrig bleibt, heißt Buchwert. Nutzen wir eine Anlage nach Ablauf der Nutzungsdauer weiter, bleibt 1 € als Erinnerungswert stehen."]),
        ("Beginn der Abschreibung", [
            "Kaum eine Anlage wird am 1. Januar geliefert. Im ersten Jahr rechnen wir deshalb nach Monaten.",
            "Viele Lehrbücher zählen den Monat der Lieferung voll mit. Wir machen es anders: Der Monat der Lieferung zählt bei uns nie mit, auch nicht bei einer Lieferung am Monatsersten. Die Abschreibung beginnt immer mit dem Folgemonat.",
            "Beispiel: Die Hebebühne wird am 12. Mai geliefert. Abgeschrieben wird von Juni bis Dezember, also für 7 Monate:",
            ["Abschreibung im ersten Jahr: 3.600 × 7 / 12 = 2.100 €", "Buchwert am 31. Dezember: 28.800 - 2.100 = 26.700 €"],
            "Was im ersten Jahr fehlt, holen wir am Ende der Nutzungsdauer nach."]),
        ("Degressive Abschreibung", [
            "Verliert eine Anlage anfangs besonders viel Wert, schreiben wir jedes Jahr denselben Prozentsatz vom Buchwert ab. Die Beträge werden dadurch von Jahr zu Jahr kleiner.",
            "Beispiel: Anschaffungskosten 40.000 €, Abschreibung 20 % vom Buchwert, volle Jahre",
            tabelle([110, 230, 180, 230], ("Jahr", "Buchwert am Anfang in €", "Abschreibung in €", "Buchwert am Ende in €"), ("1", "40.000", "8.000", "32.000"), ("2", "32.000", "6.400", "25.600"), ("3", "25.600", "5.120", "20.480")),
            "So wird der Buchwert nie null. Deshalb darf man zur linearen Abschreibung wechseln, sobald sie den höheren Betrag ergibt: Buchwert / restliche Nutzungsdauer. In Aufgaben steht es ausdrücklich dabei, wenn gewechselt werden soll."]),
        ("Abschreibung nach Leistung", [
            "Hängt der Verschleiß davon ab, wie viel eine Anlage arbeitet, teilen wir die Anschaffungskosten durch die erwartete Gesamtleistung. Das ergibt einen Satz pro Kilometer, Stunde oder Stück.",
            "Der Lieferwagen des Radhauses hat 36.000 € gekostet und soll insgesamt 240.000 km fahren: 36.000 / 240.000 = 0,15 € pro Kilometer.",
            "In diesem Jahr fährt er 32.000 km: 32.000 × 0,15 = 4.800 €.",
            buchung("Abschreibungen 4.800", "an Fuhrpark 4.800"),
            "Monate spielen hier keine Rolle. Es zählt nur, was gemessen wurde."]),
        ("Außerplanmäßige Abschreibung", [
            "Ist eine Anlage am Stichtag voraussichtlich auf Dauer weniger wert als ihr Buchwert, müssen wir zusätzlich auf den niedrigeren Wert abschreiben (§ 253 Abs. 3 Satz 5 HGB). Zuerst kommt immer die planmäßige Abschreibung.",
            "Beispiel: Die Lackierkabine der Werkstatt steht nach der planmäßigen Abschreibung mit 9.000 € in den Büchern. Nach einem Wasserschaden ist sie auf Dauer nur noch 5.500 € wert:",
            buchung("Abschreibungen 3.500", "an Maschinen 3.500"),
            "Fällt der Grund später weg, müssen wir wieder zuschreiben, höchstens bis zu dem Buchwert, der sich bei planmäßiger Abschreibung ergeben hätte (§ 253 Abs. 5 HGB)."]),
        ("Eine Anlage verkaufen", [
            "Wir vergleichen den Nettoerlös mit dem Buchwert. Liegt der Erlös darüber, entsteht ein Buchgewinn, sonst ein Buchverlust. Die Umsatzsteuer gehört nicht zum Erlös.",
            "Üblich ist es, bis zum Verkauf noch anteilig abzuschreiben. Wir verzichten darauf: Im Jahr des Verkaufs wird nicht mehr abgeschrieben, es zählt der Buchwert vom letzten 31. Dezember. Am Jahresergebnis ändert das nichts.",
            "Die alte Drehbank stand am letzten 31. Dezember mit 7.000 € in den Büchern. Am 20. August verkauft das Radhaus sie für 5.500 € netto, also 6.545 € brutto. Der Buchverlust beträgt 1.500 €:",
            buchung("Bank 6.545", "Verlust aus Anlagenabgang 1.500", "an Maschinen 7.000", "an Umsatzsteuer 1.045"),
            "Ein Buchgewinn steht dagegen im Haben: an Ertrag aus Anlagenabgang."]),
    ]),
    ("Abgrenzung und Rückstellungen", [
        ("", [
            "Zahlung und Erfolg fallen oft in verschiedene Jahre. Der Gewinn stimmt aber nur, wenn jedes Jahr genau seine eigenen Aufwendungen und Erträge trägt (§ 252 Abs. 1 Nr. 5 HGB). Deshalb grenzen wir am 31. Dezember ab.",
            "Nach diesem Kapitel können Sie",
            ["erkennen, welcher der vier Abgrenzungsfälle vorliegt,", "einen Betrag nach Monaten auf das alte und das neue Jahr aufteilen,", "Rückstellungen bilden und wieder auflösen."],
            "In allen Beispielen wurde die Zahlung zuerst voll als Aufwand oder Ertrag gebucht. Am 31. Dezember berichtigen wir das."]),
        ("Vier Fälle am 31. Dezember", [
            tabelle([100, 400, 340], ("", "Gezahlt im alten Jahr, gehört ins neue", "Gehört ins alte Jahr, gezahlt im neuen"),
                    ("<b>Aufwand</b>", "Aktive Rechnungsabgrenzung (§ 250 Abs. 1 HGB)", "Sonstige Verbindlichkeiten"),
                    ("<b>Ertrag</b>", "Passive Rechnungsabgrenzung (§ 250 Abs. 2 HGB)", "Sonstige Forderungen")),
            "Zwei Fragen genügen: Wann fließt das Geld? In welches Jahr gehört der Aufwand oder Ertrag?",
            "Das Geld ist schon geflossen, die Leistung kommt noch: Rechnungsabgrenzung.",
            "Die Leistung ist schon erbracht, das Geld kommt noch: sonstige Forderung oder sonstige Verbindlichkeit.",
            "Gehören Zahlung und Erfolg in dasselbe Jahr, gibt es nichts abzugrenzen."]),
        ("Aktive Rechnungsabgrenzung", [
            "Wir haben im alten Jahr für eine Leistung bezahlt, die wir erst im neuen Jahr bekommen.",
            "Am 1. Oktober 2026 überweist das Radhaus 2.400 € Versicherungsprämie für zwölf Monate. Das sind 200 € pro Monat. Drei Monate gehören in das Jahr 2026, neun Monate in das Jahr 2027: 9 × 200 = 1.800 €.",
            "Buchung am 31. Dezember 2026:",
            buchung("Aktive Rechnungsabgrenzung 1.800", "an Versicherungsaufwand 1.800"),
            "Im neuen Jahr lösen wir den Posten wieder auf:",
            buchung("Versicherungsaufwand 1.800", "an Aktive Rechnungsabgrenzung 1.800")]),
        ("Passive Rechnungsabgrenzung", [
            "Wir haben im alten Jahr Geld für eine Leistung bekommen, die wir erst im neuen Jahr erbringen.",
            "Das Radhaus vermietet einen Lagerraum. Am 1. Dezember 2026 überweist der Mieter 1.350 € für Dezember bis Februar. Auf Januar und Februar entfallen 2 × 450 = 900 €.",
            "Buchung am 31. Dezember 2026:",
            buchung("Mietertrag 900", "an Passive Rechnungsabgrenzung 900"),
            "Im neuen Jahr lösen wir den Posten wieder auf:",
            buchung("Passive Rechnungsabgrenzung 900", "an Mietertrag 900")]),
        ("Sonstige Forderungen und Verbindlichkeiten", [
            "Die Leistung lag schon im alten Jahr, das Geld fließt erst im neuen.",
            "Aufwand: Das Darlehen über 75.000 € kostet 4 % Zinsen im Jahr. Die Sparkasse bucht am 31. März 2027 die Zinsen für das letzte halbe Jahr ab, 1.500 €. Oktober bis Dezember gehören in das Jahr 2026:",
            buchung("Zinsaufwand 750", "an Sonstige Verbindlichkeiten 750"),
            "Ertrag: Die Mieterin des Kellers zahlt 600 € für November bis Januar erst am 31. Januar 2027. November und Dezember gehören in das Jahr 2026:",
            buchung("Sonstige Forderungen 400", "an Mietertrag 400")]),
        ("Kleine Beträge", [
            "Muss man wirklich jeden kleinen Betrag auf zwei Jahre verteilen? Viele Lehrbücher tun es. Wir halten es anders und berufen uns auf den Grundsatz der Wesentlichkeit:",
            "Zahlungen bis einschließlich 300 € netto grenzen wir nicht ab. Sie bleiben ganz in dem Jahr, in dem gezahlt wurde. Es zählt die ganze Zahlung und nicht nur der Anteil für das neue Jahr.",
            "Beispiel: Am 1. November 2026 zahlt das Radhaus 264 € für ein Jahr Webhosting. Die 264 € bleiben Aufwand des Jahres 2026. Am 31. Dezember ist nichts zu buchen.",
            "Für sonstige Forderungen und sonstige Verbindlichkeiten gilt diese Grenze nicht."]),
        ("Rückstellungen", [
            "Rückstellungen sind Schulden, bei denen Grund, Höhe oder Zeitpunkt noch unsicher sind. Steht alles fest, ist es eine Verbindlichkeit. Wir bilden sie zum Beispiel (§ 249 HGB)",
            ["für ungewisse Verbindlichkeiten wie Prozesskosten oder die Kosten des Jahresabschlusses,", "für drohende Verluste aus schwebenden Geschäften,", "für unterlassene Instandhaltung, die in den ersten drei Monaten des neuen Jahres nachgeholt wird."],
            "Angesetzt wird, was nach vernünftiger kaufmännischer Beurteilung nötig ist (§ 253 Abs. 1 HGB), und zwar ohne Umsatzsteuer.",
            "Ein Kunde verklagt das Radhaus. Wir rechnen mit 4.500 € Prozesskosten:",
            buchung("Rechts- und Beratungskosten 4.500", "an Rückstellungen 4.500")]),
        ("Rückstellungen auflösen", [
            "Im neuen Jahr kommt die Rechnung der Anwältin und wird sofort überwiesen. Drei Fälle sind möglich, jeweils mit 19 % Umsatzsteuer:",
            tabelle([190, 340, 310], ("Rechnung netto", "Soll", "Haben"),
                    ("4.500 €<br/>wie erwartet", "Rückstellungen 4.500<br/>Vorsteuer 855", "Bank 5.355"),
                    ("3.900 €<br/>niedriger", "Rückstellungen 4.500<br/>Vorsteuer 741", "Bank 4.641<br/>Ertrag aus der Auflösung von Rückstellungen 600"),
                    ("5.000 €<br/>höher", "Rückstellungen 4.500<br/>Rechts- und Beratungskosten 500<br/>Vorsteuer 950", "Bank 5.950")),
            "Die Rückstellung wird also immer ganz aufgelöst. Nur der Unterschied zur Rechnung wirkt sich im neuen Jahr auf den Gewinn aus."]),
    ]),
]

# Je Aufgabe: Titel, Einleitung, Teilaufgaben mit Punkten
BLAETTER = [
    [("Vermögen und Eigenkapital", "Die Buchhandlung Seidel e. K. hat am 31. Dezember 2025 folgende Bestände: Bücher und Kalender 54.000 €, Kasse 1.500 €, Darlehen der Volksbank 40.000 €, Ladeneinrichtung 27.000 €, Forderungen an Kunden 6.500 €, Verbindlichkeiten bei Verlagen 18.000 €, Bankguthaben 11.000 €, Lieferwagen 13.000 €.",
      [(4, "Teilen Sie das Vermögen in Anlagevermögen und Umlaufvermögen auf und bilden Sie beide Summen."), (3, "Berechnen Sie das Eigenkapital.")]),
     ("Veränderungen der Bilanz", "Nennen Sie jeweils die Art der Bilanzveränderung und geben Sie an, um wie viel Euro sich die Bilanzsumme ändert. Umsatzsteuer fällt nicht an.",
      [(2, "Eine Kundin überweist 800 € für eine offene Rechnung."), (2, "Seidel kauft ein Regal für 1.200 € auf Ziel."), (2, "Seidel tilgt vom Bankkonto 5.000 € des Darlehens."), (2, "Ein Verlag wandelt offene Rechnungen über 10.000 € in ein Darlehen um.")]),
     ("Inventurverfahren", "Seidel lässt am 22. November 2025 die Kalender zählen: 310 Stück. Bis zum 31. Dezember kommen 150 Stück dazu, 385 Stück werden verkauft.",
      [(3, "Welches Inventurverfahren ist das, und ist der Termin zulässig?"), (2, "Wie viele Kalender kommen ins Inventar?")])],
    [("Buchungssätze", "Bilden Sie die Buchungssätze für die Tischlerei Vogt e. K. Umsatzsteuer fällt nicht an.",
      [(2, "Vogt zahlt 900 € aus der Kasse auf das Bankkonto ein."), (2, "Die Miete für die Werkstatt über 2.300 € wird überwiesen."), (2, "Die Bank zahlt ein neues Darlehen über 25.000 € auf das Bankkonto aus."), (2, "Die Bank bucht 1.450 € ab: 1.250 € Tilgung und 200 € Zinsen."), (2, "Eine Kundin bezahlt ihre offene Rechnung über 3.400 €: 3.000 € per Überweisung und 400 € bar.")]),
     ("Das Konto Bank", "Vor den fünf Vorfällen aus Aufgabe 1 stand das Bankkonto auf 8.600 €.",
      [(4, "Führen Sie das Konto Bank als T-Konto und tragen Sie alle Vorfälle ein, die es betreffen."), (2, "Wie hoch ist der Endbestand, und auf welcher Seite steht er?")]),
     ("Gewinn und Eigenkapital", "Am Jahresende stehen auf den Erfolgskonten der Tischlerei: Umsatzerlöse 186.000 €, Mietertrag 6.000 €, Wareneingang 82.000 €, Mietaufwand 27.600 €, Energieaufwand 9.400 €, Abschreibungen 12.000 €, Zinsaufwand 2.400 €. Am 1. Januar betrug das Eigenkapital 64.000 €. Vogt hat im Laufe des Jahres 48.000 € entnommen und 5.000 € eingelegt.",
      [(4, "Stellen Sie das GuV-Konto auf und bestimmen Sie den Gewinn."), (3, "Berechnen Sie das Eigenkapital am 31. Dezember."), (1, "Mit welchem Buchungssatz wird das GuV-Konto abgeschlossen?")])],
    [("Netto und brutto", "", [(2, "Eine Stehlampe kostet 680 € netto. Wie hoch ist der Bruttopreis?"), (3, "Auf einem Kassenbeleg stehen 357 € brutto. Wie viel Umsatzsteuer ist darin enthalten?")]),
     ("Einkauf mit Rabatt und Skonto", "Das Lichtstudio Arndt e. K. kauft 60 Tischlampen zu 18 € netto auf Ziel. Der Lieferant gibt 5 % Rabatt und berechnet 74 € Fracht netto.",
      [(4, "Berechnen Sie den Rechnungsbetrag brutto."), (3, "Buchen Sie den Einkauf."), (5, "Arndt zahlt innerhalb der Frist mit 2 % Skonto. Buchen Sie die Überweisung.")]),
     ("Zahllast", "Ende Juni stehen bei Arndt 7.410 € auf dem Konto Umsatzsteuer und 4.960 € auf dem Konto Vorsteuer.",
      [(2, "Berechnen Sie die Zahllast."), (3, "Buchen Sie den Abschluss des Vorsteuerkontos und die Überweisung an das Finanzamt."), (1, "An welchem Tag ist die Zahllast fällig?")])],
    [("Gehaltsabrechnung", "Eine Verkäuferin im Lichtstudio Arndt verdient 2.800 € brutto im Monat. Die Lohnsteuer beträgt 245 €.",
      [(3, "Berechnen Sie das Nettogehalt."), (4, "Buchen Sie die Gehaltszahlung."), (3, "Buchen Sie den Arbeitgeberanteil zur Sozialversicherung.")]),
     ("Kosten einer Stelle", "Arndt möchte eine weitere Stelle mit 2.400 € brutto im Monat schaffen.",
      [(4, "Wie hoch ist der Personalaufwand im Jahr bei zwölf Gehältern?"), (3, "Arndt meint: „Die Stelle kostet mich nur das, was ich überweise.“ Nehmen Sie in zwei Sätzen Stellung.")])],
    [("Eine neue Schneidemaschine", "Die Druckerei Falk e. K. kauft eine Schneidemaschine: Listenpreis 52.000 € netto, 10 % Rabatt, Fracht 700 € netto, Montage 1.500 € netto. Für den Kredit fallen im ersten Jahr 900 € Zinsen an. Die Maschine wird am 5. März 2026 geliefert und soll sieben Jahre genutzt werden.",
      [(4, "Berechnen Sie die Anschaffungskosten."), (5, "Berechnen Sie die lineare Abschreibung für 2026 und den Buchwert am 31. Dezember 2026."), (2, "Buchen Sie die Abschreibung.")]),
     ("Zwei andere Verfahren", "Eine Digitaldruckmaschine hat 60.000 € gekostet. Falk vergleicht zwei Verfahren.",
      [(3, "Falk erwartet insgesamt 4.000.000 Drucke. Im ersten Jahr sind es 620.000. Wie hoch ist die Abschreibung nach Leistung?"), (5, "Falk schreibt stattdessen 20 % degressiv ab. Wie hoch sind Abschreibung und Buchwert in den ersten drei vollen Jahren?")]),
     ("Verkauf des Lieferwagens", "Der Lieferwagen der Druckerei steht am 31. Dezember 2025 mit 12.000 € in den Büchern. Bisher wurden jedes Jahr 6.000 € linear abgeschrieben. Am 30. Juni 2026 verkauft Falk ihn für 10.000 € zuzüglich 19 % Umsatzsteuer. Der Käufer überweist sofort.",
      [(4, "Entsteht ein Buchgewinn oder ein Buchverlust, und wie hoch ist er?"), (4, "Buchen Sie den Verkauf.")])],
    [("Abgrenzung zum 31. Dezember 2025", "Das Sportstudio Kranz e. K. schließt das Jahr 2025 ab. Alle Zahlungen wurden zuerst voll als Aufwand oder Ertrag gebucht. Bilden Sie die Buchungssätze zum 31. Dezember 2025. Ist keine Buchung nötig, begründen Sie das kurz.",
      [(3, "Am 1. September 2025 hat Kranz 2.100 € für die Betriebshaftpflicht überwiesen, Laufzeit zwölf Monate."), (3, "Ein Yogalehrer hat am 1. Dezember 2025 die Raummiete für Dezember bis März überwiesen, zusammen 1.600 €."), (3, "Die Darlehenszinsen für November bis Januar, zusammen 540 €, bucht die Bank erst am 31. Januar 2026 ab."), (2, "Am 1. Juli 2025 hat Kranz 144 € Beitrag an einen Branchenverband überwiesen, Laufzeit zwölf Monate.")]),
     ("Ein Rechtsstreit", "Eine Kundin hat sich an einem Gerät verletzt und verklagt das Sportstudio. Am 31. Dezember 2025 rechnet Kranz mit 6.000 € Prozesskosten.",
      [(2, "Warum ist das eine Rückstellung und keine Verbindlichkeit?"), (2, "Bilden Sie die Rückstellung."), (4, "Am 20. Mai 2026 kommt die Rechnung der Anwältin über 5.200 € zuzüglich 19 % Umsatzsteuer und wird sofort überwiesen. Buchen Sie.")])],
]

ABSCHLUSS = "%s schließt das Jahr %d ab. Alle Zahlungen wurden zuerst voll als Aufwand oder Ertrag gebucht. Bilden Sie die Buchungssätze zum 31. Dezember %d. Ist keine Buchung nötig, begründen Sie das kurz."
# Je Aufgabe: Kapitel, Titel, Einleitung, Teilaufgaben mit Punkten
KLAUSUREN = {
    2023: [
        (1, "Vermögen und Bilanz", "Das Fotostudio Wendt e. K. hat am 31. Dezember 2022 folgende Bestände: Geschäftsausstattung 35.000 €, Fuhrpark 15.000 €, Warenbestand 8.000 €, Forderungen 12.400 €, Bank 9.100 €, Kasse 500 €, Darlehen 28.000 €, Verbindlichkeiten 17.000 €.",
         [(4, "Berechnen Sie das Eigenkapital."), (2, "Wendt überweist 2.500 € für eine offene Lieferantenrechnung. Nennen Sie die Art der Bilanzveränderung."), (2, "Wendt kauft eine Studioleuchte für 1.600 € und überweist sofort. Nennen Sie die Art der Bilanzveränderung.")]),
        (2, "Buchungssätze und Gewinn", "Bilden Sie in a) bis c) die Buchungssätze für die Goldschmiede Ott e. K. Umsatzsteuer fällt nicht an.",
         [(3, "Die Stromrechnung über 420 € wird überwiesen."), (3, "Die Bank zahlt ein Darlehen über 15.000 € auf das Bankkonto aus."), (3, "Ott bezahlt eine offene Lieferantenrechnung über 2.100 €: 1.800 € per Überweisung und 300 € bar."),
          (5, "Im Jahr 2022 hatte Ott 74.000 € Erträge und 52.500 € Aufwendungen. Am 1. Januar betrug das Eigenkapital 30.000 €, entnommen wurden 18.000 €. Berechnen Sie das Eigenkapital am 31. Dezember 2022.")]),
        (3, "Umsatzsteuer und Waren", "Die folgenden Vorfälle betreffen die Elektrohandel Sommer GmbH.",
         [(5, "Ein Kunde kauft einen Fernseher für 952 € brutto und zahlt bar. Buchen Sie den Verkauf."), (5, "Sommer kauft 25 Lautsprecher zu 80 € netto auf Ziel, bekommt 10 % Rabatt und zahlt 100 € Fracht netto. Buchen Sie den Einkauf."),
          (6, "Sommer bezahlt die Rechnung aus b) mit 3 % Skonto per Überweisung. Buchen Sie die Zahlung."), (4, "Am Monatsende stehen 6.300 € auf Umsatzsteuer und 4.150 € auf Vorsteuer. Das Vorsteuerkonto ist noch nicht abgeschlossen. Berechnen Sie die Zahllast und buchen Sie die Überweisung an das Finanzamt.")]),
        (5, "Anlagevermögen", "Die Spedition Jansen e. K. kauft eine Verpackungsmaschine: Listenpreis 36.000 € netto, 10 % Rabatt, Fracht 500 € netto, Montage 700 € netto. Geliefert wird am 3. August 2022, die Nutzungsdauer beträgt acht Jahre.",
         [(6, "Berechnen Sie die Anschaffungskosten."), (9, "Berechnen Sie die lineare Abschreibung für 2022 und den Buchwert am 31. Dezember 2022. Buchen Sie die Abschreibung."),
          (7, "Ein Lkw hat 96.000 € gekostet und soll insgesamt 600.000 km fahren. Im Jahr 2022 waren es 85.000 km. Berechnen Sie die Abschreibung nach Leistung."),
          (10, "Ein Anhänger steht am 31. Dezember 2021 mit 8.000 € in den Büchern, die lineare Abschreibung beträgt 2.400 € im Jahr. Am 30. November 2022 verkauft Jansen ihn für 6.500 € zuzüglich 19 % Umsatzsteuer, der Käufer überweist sofort. Berechnen Sie den Buchgewinn oder Buchverlust und buchen Sie den Verkauf.")]),
        (6, "Abgrenzung und Rückstellungen", ABSCHLUSS % ("Die Spedition Jansen", 2022, 2022),
         [(5, "Am 1. Mai 2022 wurden 1.440 € für die Transportversicherung überwiesen, Laufzeit zwölf Monate."), (5, "Ein Darlehen über 50.000 € kostet 3,6 % Zinsen im Jahr. Die Bank bucht sie nachträglich für jeweils sechs Monate ab, das nächste Mal am 28. Februar 2023."),
          (2, "Am 1. September 2022 wurden 120 € für einen Parkausweis überwiesen, Laufzeit zwölf Monate."), (4, "Die Steuerberaterin erstellt den Jahresabschluss 2022 erst im Frühjahr 2023. Jansen rechnet mit 2.400 € netto.")]),
    ],
    2024: [
        (1, "Bilanz", "Die Gärtnerei Holm e. K. hat am 31. Dezember 2023 folgende Bestände: Gebäude 120.000 €, Fuhrpark 18.000 €, Warenbestand 24.500 €, Forderungen 9.500 €, Bank 14.000 €, Kasse 1.000 €, Darlehen 95.000 €, Verbindlichkeiten 21.000 €.",
         [(5, "Stellen Sie die Bilanz in Kontoform auf."), (3, "Holm kauft einen Anhänger für 4.000 € auf Ziel, Umsatzsteuer fällt nicht an. Welche Art der Bilanzveränderung ist das, und wie hoch ist die Bilanzsumme danach?")]),
        (2, "Buchungssätze", "Bilden Sie die Buchungssätze für die Gärtnerei Holm e. K. Umsatzsteuer fällt nicht an.",
         [(3, "Holm hebt 700 € vom Bankkonto ab und legt sie in die Kasse."), (3, "Ein Kunde überweist 5.200 € für eine offene Rechnung."), (3, "Die Bank schreibt 85 € Zinsen gut."), (3, "Die Bank bucht 2.750 € ab: 2.400 € Tilgung und 350 € Zinsen.")]),
        (3, "Umsatzsteuer und Waren", "Die Möbelfabrik Petri GmbH liefert einem Hotel 40 Tische zu 125 € netto auf Ziel und gibt 10 % Rabatt.",
         [(5, "Buchen Sie den Verkauf."), (4, "Das Hotel schickt vier beschädigte Tische zurück. Buchen Sie die Gutschrift."), (5, "Den Rest überweist das Hotel mit 2 % Skonto. Buchen Sie den Zahlungseingang."),
          (4, "Am Monatsende stehen 8.930 € auf Umsatzsteuer und 9.480 € auf Vorsteuer. Wer muss wem wie viel zahlen?")]),
        (5, "Anlagevermögen", "Die Wäscherei Klotz e. K. kauft eine Industriewaschmaschine auf Ziel: Listenpreis 45.000 € netto, 10 % Rabatt, Fracht 700 € netto, Anschluss 800 € netto. Geliefert wird am 9. Juli 2023, die Nutzungsdauer beträgt sieben Jahre.",
         [(10, "Berechnen Sie die Anschaffungskosten und buchen Sie den Kauf."), (8, "Berechnen Sie die lineare Abschreibung für 2023 und den Buchwert am 31. Dezember 2023."),
          (9, "Eine Heißmangel hat 25.000 € gekostet und wird mit 20 % degressiv abgeschrieben. Berechnen Sie Abschreibung und Buchwert für die ersten drei vollen Jahre."),
          (9, "Ein Trockner steht am 31. Dezember 2022 mit 5.400 € in den Büchern, die lineare Abschreibung beträgt 1.800 € im Jahr. Am 28. April 2023 verkauft Klotz ihn für 6.000 € zuzüglich 19 % Umsatzsteuer, der Käufer überweist sofort. Berechnen Sie den Buchgewinn oder Buchverlust und buchen Sie den Verkauf.")]),
        (6, "Abgrenzung und Rückstellungen", ABSCHLUSS % ("Die Wäscherei Klotz", 2023, 2023),
         [(4, "Am 1. November 2023 wurden 3.600 € Miete für November bis April überwiesen."), (4, "Der Untermieter zahlt die Miete für Dezember bis Februar, zusammen 1.350 €, erst Ende Februar 2024."),
          (3, "Am 1. Juni 2023 wurden 240 € für eine Softwarelizenz überwiesen, Laufzeit zwölf Monate."),
          (5, "Ein Hotel verklagt die Wäscherei, Klotz rechnet mit 2.800 € Prozesskosten. Im Mai 2024 kommt die Rechnung über 3.100 € zuzüglich 19 % Umsatzsteuer und wird sofort überwiesen. Buchen Sie zum 31. Dezember 2023 und im Mai 2024.")]),
    ],
    2025: [
        (1, "Vermögen und Bilanz", "Die Schreinerei Brandt e. K. hat am 31. Dezember 2024 folgende Bestände: Maschinen 84.000 €, Fuhrpark 26.000 €, Warenbestand 31.000 €, Forderungen 17.500 €, Bank 22.500 €, Darlehen 60.000 €, Verbindlichkeiten 38.000 €.",
         [(3, "Berechnen Sie die Bilanzsumme und das Eigenkapital."), (3, "Brandt tilgt vom Bankkonto 5.000 € des Darlehens. Welche Art der Bilanzveränderung ist das, und wie hoch ist die Bilanzsumme danach?")]),
        (2, "Buchungssätze", "Bilden Sie die Buchungssätze für die Schreinerei Brandt e. K. Umsatzsteuer fällt nicht an.",
         [(3, "Brandt zahlt 1.200 € aus der Kasse auf das Bankkonto ein."), (3, "Die Miete für den Ausstellungsraum über 1.900 € wird überwiesen."), (3, "Die Bank bucht 1.640 € ab: 1.400 € Tilgung und 240 € Zinsen."), (3, "Ein Lieferant wandelt offene Rechnungen über 9.000 € in ein Darlehen um.")]),
        (3, "Umsatzsteuer und Waren", "Die Küchenstudio Reuter GmbH kauft zehn Dunstabzugshauben zu 450 € netto auf Ziel. Der Lieferant gibt 20 % Rabatt und berechnet 150 € Fracht netto.",
         [(6, "Buchen Sie den Einkauf."), (6, "Reuter bezahlt die Rechnung mit 2 % Skonto per Überweisung. Buchen Sie die Zahlung."), (4, "Reuter verkauft eine Küche für 14.280 € brutto auf Ziel. Buchen Sie den Verkauf."),
          (4, "Am Monatsende stehen 11.600 € auf Umsatzsteuer und 7.400 € auf Vorsteuer. Berechnen Sie die Zahllast und buchen Sie den Abschluss des Vorsteuerkontos.")]),
        (5, "Anlagevermögen", "Die Bäckerei Thoma e. K. kauft einen Etagenofen: Listenpreis 68.000 € netto, 10 % Rabatt, Fracht 1.200 € netto, Montage 2.400 € netto. Für den Kredit fallen im ersten Jahr 1.500 € Zinsen an. Geliefert wird am 18. März 2024, die Nutzungsdauer beträgt neun Jahre.",
         [(7, "Berechnen Sie die Anschaffungskosten."), (9, "Berechnen Sie die lineare Abschreibung für 2024 und den Buchwert am 31. Dezember 2024."),
          (8, "Der Lieferwagen hat 42.000 € gekostet und soll insgesamt 280.000 km fahren. Im Jahr 2024 waren es 38.000 km. Berechnen und buchen Sie die Abschreibung nach Leistung."),
          (10, "Eine Knetmaschine steht am 31. Dezember 2023 mit 9.600 € in den Büchern, die lineare Abschreibung beträgt 2.400 € im Jahr. Am 30. September 2024 verkauft Thoma sie für 8.500 € zuzüglich 19 % Umsatzsteuer, der Käufer überweist sofort. Berechnen Sie den Buchgewinn oder Buchverlust und buchen Sie den Verkauf.")]),
        (6, "Abgrenzung und Rückstellungen", ABSCHLUSS % ("Die Bäckerei Thoma", 2024, 2024),
         [(5, "Am 1. August 2024 wurden 1.920 € für die Kfz-Versicherung überwiesen, Laufzeit zwölf Monate."), (3, "Am 1. Oktober 2024 wurden 180 € für die Wartung der Kassensoftware überwiesen, Laufzeit zwölf Monate."),
          (4, "Die Mieterin der Wohnung über der Bäckerei hat die Januarmiete von 780 € schon am 30. Dezember 2024 überwiesen."), (6, "Die Reparatur der Lüftung wurde auf Februar 2025 verschoben. Der Handwerker hat 3.200 € netto veranschlagt.")]),
    ],
}


def baue(datei, groesse, rahmen, zeichne, story, titel, seiten):
    """Schreibt eine PDF. Verrutscht etwas auf eine weitere Seite, bricht das Programm ab."""
    doc = BaseDocTemplate("%s/%s" % (ZIEL, datei), pagesize=groesse, title=titel, author="Fachgebiet Rechnungswesen", invariant=1)
    doc.addPageTemplates([PageTemplate(id="seite", frames=[Frame(*rahmen, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)], onPage=zeichne)])
    doc.build(story, canvasmaker=Seite)
    if doc.page != seiten:
        raise ValueError("%s hat %d Seiten und nicht %d" % (datei, doc.page, seiten))


def folien(nummer, thema, inhalt):
    """Ein Kapitel, eine Folie je Seite."""
    def zeichne(c, doc):
        titel = inhalt[doc.page - 1][0] or "Kapitel %d: %s" % (nummer, thema)
        if stringWidth(titel, "VeraBd", 24) > 848:
            raise ValueError("Titel zu lang: " + titel)
        c.setFillColor(BLAU)
        c.rect(0, 0, 14, 540, stroke=0, fill=1)
        c.setFont("VeraBd", 24)
        c.drawString(56, 482, titel)
        c.setStrokeColor(LINIE)
        c.line(56, 468, 904, 468)
        c.setFillColor(GRAU)
        c.setFont("Vera", 10)
        c.drawString(56, 22, "%s, %s" % (KURS, SEMESTER))
        c.drawRightString(904, 22, "Kapitel %d, Folie %d" % (nummer, doc.page))

    story = []
    for i, (_, bloecke) in enumerate(inhalt, 1):
        folie = []
        for block in bloecke:
            folie += [absatz(p, PUNKT, bulletText="•") for p in block] + [Spacer(1, 5)] if isinstance(block, list) else [absatz(block) if isinstance(block, str) else block]
        zu_viel = sum(f.wrap(848, 1000)[1] + f.getSpaceAfter() for f in folie) - folie[-1].getSpaceAfter() - 410
        if zu_viel > 0:
            raise ValueError("kapitel-%d.pdf, Seite %d läuft um %d Punkt über" % (nummer, i, zu_viel))
        story += folie + [PageBreak()]
    baue("kapitel-%d.pdf" % nummer, FOLIE, (56, 42, 848, 410), zeichne, story[:-1], "Kapitel %d: %s" % (nummer, thema), len(inhalt))


def punkte(anzahl):
    return "%d Punkt%s" % (anzahl, "e" * (anzahl != 1))


def aufgaben(liste):
    """Aufgaben mit Teilaufgaben. Die Punkte einer Aufgabe sind die Summe ihrer Teile."""
    story = []
    for i, (titel, einleitung, teile) in enumerate(liste, 1):
        block = [absatz("Aufgabe %d: %s (%s)" % (i, titel, punkte(sum(p for p, _ in teile))), A_KOPF)] + ([absatz(einleitung, A_TEXT)] if einleitung else [])
        story.append(KeepTogether(block + [absatz("%s (%s)" % (text, punkte(p)), A_TEIL, bulletText="abcde"[j] + ")") for j, (p, text) in enumerate(teile)]))
    return story


def rand(rechts, seiten=0):
    """Kopf- und Fußzeile einer A4-Seite."""
    def zeichne(c, doc):
        c.setFont("Vera", 8)
        c.setFillColor(GRAU)
        c.drawString(60, 800, KURS)
        c.drawRightString(535, 800, rechts)
        c.setStrokeColor(LINIE)
        c.line(60, 793, 535, 793)
        if seiten:
            c.drawCentredString(297, 32, "Seite %d von %d" % (doc.page, seiten))
    return zeichne


def main():
    os.makedirs(ZIEL, exist_ok=True)
    for i, ((thema, inhalt), liste) in enumerate(zip(KAPITEL, BLAETTER), 1):
        folien(i, thema, inhalt)
        kopf = [absatz("Übungsblatt %d: %s" % (i, thema), A_TITEL), absatz("Bitte rechnen Sie das Blatt vor der Übung. Die Lösungen besprechen wir dort gemeinsam. Verwenden Sie die Kontennamen aus der Vorlesung.", A_TEXT)]
        baue("blatt-%d.pdf" % i, A4, (60, 50, 475, 728), rand(SEMESTER), kopf + aufgaben(liste), "Übungsblatt %d: %s" % (i, thema), 1)
    for jahr, liste in KLAUSUREN.items():
        je_kapitel = {kapitel: sum(p for p, _ in teile) for kapitel, _, _, teile in liste}
        if sum(je_kapitel.values()) != 90 or max(je_kapitel, key=je_kapitel.get) != 5 or 4 in je_kapitel:
            raise ValueError("Klausur %d: %s" % (jahr, je_kapitel))
        zelle, fett, rechts, fett_rechts = stil(9.5), stil(9.5, True), stil(9.5, alignment=TA_RIGHT), stil(9.5, True, alignment=TA_RIGHT)
        angaben = Table([[absatz(a, fett), absatz(b, zelle)] for a, b in (("Bearbeitungszeit", "90 Minuten"), ("Punkte", "90"), ("Erlaubte Hilfsmittel", "nicht programmierbarer Taschenrechner, Gesetzestext HGB ohne eigene Notizen"), ("Name", ""), ("Matrikelnummer", ""))],
                        [140, 335], [24, 24, 38, 34, 34], style=[("LINEBELOW", (0, 0), (-1, -1), 0.5, LINIE), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")], spaceBefore=14, spaceAfter=18)
        verteilung = Table([[absatz(t, fett) for t in ("Aufgabe", "Thema", "Punkte", "Erreicht")]] + [[absatz(str(i), zelle), absatz(titel, zelle), absatz(str(sum(p for p, _ in teile)), rechts), ""] for i, (_, titel, _, teile) in enumerate(liste, 1)] + [["", absatz("Summe", fett), absatz("90", fett_rechts), ""]],
                           [70, 255, 70, 80], [24] * 7, style=[("GRID", (0, 0), (-1, -1), 0.5, LINIE), ("BACKGROUND", (0, 0), (-1, 0), HELL), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")], spaceBefore=18)
        hinweise = ["Die Klausur besteht aus fünf Aufgaben auf drei Seiten. Bitte prüfen Sie, ob alles vorhanden ist.", "Das Geschäftsjahr ist immer das Kalenderjahr. Der Umsatzsteuersatz beträgt 19 %. Steht in einer Aufgabe nichts zur Umsatzsteuer, fällt keine an.",
                    "Verwenden Sie die Kontennamen aus der Vorlesung. Es gelten die Vereinbarungen aus der Vorlesung.", "Der Rechenweg muss erkennbar sein."]
        deckblatt = [Spacer(1, 40), absatz("Klausur %d" % jahr, stil(26, True, textColor=BLAU, spaceAfter=6)), absatz(KURS, stil(14, spaceAfter=10)), angaben, absatz("Hinweise", A_KOPF)] + [absatz(h, A_TEIL, bulletText="•") for h in hinweise] + [verteilung, PageBreak()]
        baue("klausur-%d.pdf" % jahr, A4, (60, 50, 475, 728), rand("Klausur %d" % jahr, 3), deckblatt + aufgaben([a[1:] for a in liste]), "%s, Klausur %d" % (KURS, jahr), 3)


if __name__ == "__main__":
    main()
