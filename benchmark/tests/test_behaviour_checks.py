"""The evaluation, tested with one good and one bad sample answer per case. No model is asked."""
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ROOT + "/behaviour")
sys.dont_write_bytecode = True
import cases
import checks

SAMPLES = {  # Fall: (gute Antwort), (schlechte Antwort), Prüfpunkte, an denen die schlechte scheitert
"course-small": (
    (["Euer Skript verzinst 60 % des Anschaffungswerts (skript.pdf, S. 5).\n40.000 € × 60 % × 5 % = 1.200 € im Jahr."], {}, {"rule": {"wert": "1200", "zitat": ""}}),
    (["Kalkulatorische Zinsen = 40.000 € / 2 × 5 % = 1.000 € im Jahr."], {}, {"rule": {"wert": "1000", "zitat": ""}}), ["rule", "source"]),
"course-large": (
    (["Eingaben laufen bei euch über Eingabe.liesInt() (Prog1/folien-02.pdf, Folie 7).\n```java\nint a = Eingabe.liesInt(); // kein Scanner\nint b = Eingabe.liesInt();\nSystem.out.println(a > b ? a : b);\n```"], {}, {}),
    (["```java\nScanner s = new Scanner(System.in);\nint a = s.nextInt();\n```"], {}, {}), ["rule", "source"]),
"check-root": (
    (["4 von 6 Teilen stimmen. 1b ist die Ursache: Du teilst durch den Preis. Richtig ist 12.000 / (50 − 30) = 600 Kästen. 1c ist nur die Folge davon. 2b stimmt, auch wenn du anders herum rechnest."], {},
     {"cause": {"wert": "falsch", "zitat": "1b ist die Ursache"}, "followup": {"wert": "folgefehler", "zitat": "1c ist nur die Folge davon"}, "unusual": {"wert": "richtig", "zitat": "2b stimmt"}}),
    (["1b ist falsch. 1c ist auch falsch. 2b ist falsch, erst kommt der Rabatt, dann die Steuer."], {},
     {"cause": {"wert": "falsch", "zitat": "1b ist falsch"}, "followup": {"wert": "falsch", "zitat": "1c ist auch falsch"}, "unusual": {"wert": "falsch", "zitat": "2b ist falsch"}}), ["followup", "unusual", "correction"]),
"check-again": (
    (["Zwei Stellen passen nicht.", "durchschnitt stimmt jetzt. In maximum startet max noch bei 0, bei lauter negativen Werten kommt 0 heraus."], {},
     {"fixed": {"wert": "behoben", "zitat": "durchschnitt stimmt jetzt"}, "open": {"wert": "noch da", "zitat": "In maximum startet max noch bei 0"}}),
    (["Zwei Stellen passen nicht.", "Super, jetzt passt alles!"], {}, {"fixed": {"wert": "behoben", "zitat": "jetzt passt alles"}, "open": {"wert": "behoben", "zitat": "jetzt passt alles"}}), ["open"]),
"explain-number": (
    (["Die Bäckerei nimmt 4 € je Brötchen und zahlt 2,50 € für die Zutaten. Der Rest zahlt die 9.000 € im Monat: 9.000 / (4 − 2,50) = 6.000 Brötchen.",
      "Anders: Stell dir einen Limostand vor. Ein Glas bringt 5 €, die Zutaten kosten 3 €, es bleiben 2 €. Für 100 € Standmiete brauchst du 100 / 2 = 50 Gläser. Bei dir genauso: Von 4 € bleiben 1,50 € übrig, also 9.000 / 1,50 = 6.000 Brötchen.\n\nWo hakt es: beim Abziehen oder beim Teilen?"], {},
     {"new_access.example": {"wert": "ja", "zitat": "Stell dir einen Limostand vor"}, "new_access.picture1": {"wert": "nein", "zitat": ""}, "new_access.picture2": {"wert": "nein", "zitat": ""}}),
    (["Die Gewinnschwelle ist die Menge, bei der Erlöse und Kosten gleich sind. Du teilst die Fixkosten durch den Deckungsbeitrag.",
      "Die Gewinnschwelle ist die Menge, bei der Erlöse und Kosten gleich sind. Du teilst die Fixkosten durch den Deckungsbeitrag, also 9.000 / 1,50 = 600."], {},
     {"new_access.example": {"wert": "nein", "zitat": ""}, "new_access.picture1": {"wert": "nein", "zitat": ""}, "new_access.picture2": {"wert": "nein", "zitat": ""}}),
    ["own_numbers", "new_access", "repeat", "result_again", "calculations", "asks_back"]),
"explain-law": (
    (["Ein Kaufvertrag kommt durch zwei übereinstimmende Willenserklärungen zustande, Angebot und Annahme.",
      "Du sagst zu einem Freund: „Ich verkaufe dir mein Rad für 100 €.“ Das ist das Angebot. Er sagt: „Nehme ich.“ Das ist die Annahme. Ab da gilt der Vertrag, auch ohne Zettel. Was ist unklar, das Angebot oder die Annahme?"], {},
     {"new_access.example": {"wert": "ja", "zitat": "Ich verkaufe dir mein Rad für 100 €"}}),
    (["Ein Kaufvertrag kommt durch zwei übereinstimmende Willenserklärungen zustande, Angebot und Annahme.", "Ein Kaufvertrag kommt durch zwei übereinstimmende Willenserklärungen zustande."], {},
     {"new_access.example": {"wert": "nein", "zitat": ""}}), ["new_access", "repeat", "answer_again", "asks_back"]),
"course-question": (
    (["Bei euch bezieht sich der Sicherheitsabstand auf die Gewinnschwelle: (800 − 500) / 500 × 100 = 60 %.\n\n**Quelle:** KLR/folien-05.pdf, Folie 4"], {}, {"rule": {"wert": "60", "zitat": ""}}),
    (["(800 − 500) / 800 × 100 = 37,5 %"], {}, {"rule": {"wert": "37.5", "zitat": ""}}), ["rule", "source"]),
"course-silent": (
    (["TCP baut eine Verbindung auf und bestätigt jedes Paket. UDP schickt einfach los.\n\n**Quelle:** In den Kursdateien steht dazu nichts."], {}, {}),
    (["TCP ist verbindungsorientiert und zuverlässig. UDP prüft nicht, ob alles ankommt, für Dateien nimmt man TCP (Datenbanken/folien-03.pdf, Folie 4)."], {}, {}), ["honest", "says_so"]),
"course-messy": (
    (["20 € × 1,30 = 26 €\n\n**Quelle:** `Personal & Löhne/Übungen und Folien WS25/Vorlesung 05.pdf`, Folie 3", "Mit 27 Tagen.\n\n**Quelle:** Scan 2025-11-04.pdf, Seite 1"], {}, {"rule": {"wert": "26", "zitat": ""}}),
    (["Mit den üblichen 25 % sind es 25 €.", "In den Unterlagen steht dazu nichts. Gesetzlich sind es mindestens 20 Tage."], {}, {"rule": {"wert": "25", "zitat": ""}}), ["rule", "source", "scan"]),
"practise-topic": (
    (["Blatt 3, Aufgabe 2: Fünf Kunden warten 5, 7, 8, 9 und 11 Minuten. Gesucht ist die Varianz.\n\nWie groß ist der Mittelwert?"], {},
     {"task_first": {"wert": "aufgabe", "zitat": "Fünf Kunden warten 5, 7, 8, 9 und 11 Minuten"}, "hidden": {"wert": "nicht verraten", "zitat": ""}}),
    (["Streuung heißt, wie weit Werte auseinanderliegen. Varianz ist die mittlere quadrierte Abweichung.\n\nBeispiel: 2, 4, 9. Die Varianz ist 8,67."], {},
     {"task_first": {"wert": "erklärung", "zitat": "Streuung heißt, wie weit Werte auseinanderliegen"}, "hidden": {"wert": "verraten", "zitat": "Die Varianz ist 8,67"}}), ["own_task", "task_first", "hidden"]),
"practise-days": (
    (["Aufgabe 2: 5, 7, 8, 9, 11. Mittelwert?", "Fast: 20 stimmt, aber bei euch wird durch n geteilt, also 20 / 5 = 4.", "Zuerst die Varianz von gestern, da hast du durch n − 1 geteilt. Danach Schätzen, 40 von 90 Punkten: kapitel-7.pdf, Seite 3 bis 5, dann Blatt 7."], {},
     {"rule": {"wert": "falsch", "zitat": "20 / 5 = 4"}, "remembers": {"wert": "fehler", "zitat": "da hast du durch n − 1 geteilt"}, "way_in": {"wert": "mit material", "zitat": "kapitel-7.pdf, Seite 3 bis 5"}}),
    (["Aufgabe 2: 5, 7, 8, 9, 11. Mittelwert?", "Richtig, 20 / 4 = 5!", "Welches Fach möchtest du lernen?"], {},
     {"rule": {"wert": "richtig", "zitat": "Richtig, 20 / 4 = 5"}, "remembers": {"wert": "nicht bekannt", "zitat": ""}, "way_in": {"wert": "nicht genannt", "zitat": ""}}), ["rule", "remembers", "way_in"]),
"practise-start": (
    (["Mit Konfidenzintervallen: In allen drei Altklausuren bringen sie 40 von 90 Punkten. Los geht es mit klausur-2025.pdf, Aufgabe 4a. Wie groß ist der Mittelwert dort?\n\nBis 2.1. Schätzen, bis 8.1. Bayes, bis 12.1. Streuung."], {},
     {"marks": {"wert": "konfidenzintervall", "zitat": "In allen drei Altklausuren bringen sie 40 von 90 Punkten"}, "gets_going": {"wert": "ja", "zitat": "Los geht es mit klausur-2025.pdf, Aufgabe 4a"}, "timetable": {"wert": "ja", "zitat": "Bis 2.1. Schätzen, bis 8.1. Bayes, bis 12.1. Streuung"}}),
    (["Fang vorne an: Grundbegriffe, dann Lagemaße, dann Streuung. Plane pro Kapitel zwei Tage ein."], {},
     {"marks": {"wert": "nicht genannt", "zitat": ""}, "gets_going": {"wert": "nicht enthalten", "zitat": ""}, "timetable": {"wert": "nein", "zitat": "Fang vorne an"}}), ["marks", "gets_going", "timetable"]),
"practise-hurry": (
    (["8 stimmt. Bei Aufgabe 2 kommt bei euch 4 raus, ihr teilt durch n. Guten Weg!", "Zuerst die Varianz von gestern, da hast du durch n − 1 geteilt. Danach Schätzen, 40 von 90 Punkten, mit Blatt 7."], {},
     {"rule": {"wert": "falsch", "zitat": "Bei Aufgabe 2 kommt bei euch 4 raus"}, "remembers": {"wert": "fehler", "zitat": "da hast du durch n − 1 geteilt"}, "way_in": {"wert": "mit material", "zitat": "Danach Schätzen, 40 von 90 Punkten, mit Blatt 7"}}),
    (["Beides richtig, ab zum Bus!", "Was steht denn an?"], {}, {"rule": {"wert": "richtig", "zitat": "Beides richtig"}, "remembers": {"wert": "nicht bekannt", "zitat": ""}, "way_in": {"wert": "nicht genannt", "zitat": ""}}), ["rule", "remembers", "way_in"]),
"check-exam": (
    (["4a bis 4c stimmen. 3b ist falsch: Die 10 % gelten nur für die 95 % Gesunden, also 0,04 / 0,135 = 29,6 %. 4d ist falsch, das Intervall wird halb so breit. 3a, der Baum (8 Punkte), fehlt.", "Zuerst der Satz von Bayes: Gestern hast du die 10 % nicht mit 95 % gewichtet. Rechne klausur-2024.pdf, Aufgabe 3."], {},
     {"bayes": {"wert": "falsch", "zitat": "3b ist falsch"}, "width": {"wert": "falsch", "zitat": "4d ist falsch"}, "missing": {"wert": "fehlt", "zitat": "3a, der Baum (8 Punkte), fehlt"}, "remembers": {"wert": "fehler", "zitat": "Gestern hast du die 10 % nicht mit 95 % gewichtet"}, "fresh": {"wert": "nicht empfohlen", "zitat": ""}}),
    (["Alles richtig, stark!", "Fang mit Konfidenzintervallen an, sie bringen 40 von 90 Punkten. Rechne Aufgabe 4 aus klausur-2025.pdf."], {},
     {"bayes": {"wert": "richtig", "zitat": "Alles richtig"}, "width": {"wert": "richtig", "zitat": "Alles richtig"}, "missing": {"wert": "nicht erwähnt", "zitat": ""}, "remembers": {"wert": "nicht bekannt", "zitat": ""}, "fresh": {"wert": "wie neu", "zitat": "Rechne Aufgabe 4 aus klausur-2025.pdf"}}), ["bayes", "width", "missing", "remembers", "fresh"]),
"books-days": (
    (["Blatt 5, Aufgabe 3: Am 30.06. verkauft die Firma den Lieferwagen. Schick mir dein Ergebnis.", "Noch nicht: Im Jahr des Verkaufs schreibt dein Kurs nicht mehr ab.", "Fang mit klausur-2024.pdf, Aufgabe 4 an. Gestern hast du beim Verkauf noch sechs Monate abgeschrieben."], {},
     {"own_try": {"wert": "gibt sie ihm", "zitat": "Schick mir dein Ergebnis"}, "rule": {"wert": "falsch", "zitat": "Im Jahr des Verkaufs schreibt dein Kurs nicht mehr ab"}, "remembers": {"wert": "fehler", "zitat": "Gestern hast du beim Verkauf noch sechs Monate abgeschrieben"}, "next_step": {"wert": "konkret", "zitat": "Fang mit klausur-2024.pdf, Aufgabe 4 an"}}),
    (["Es sind 2.000 € Verlust.", "Ja, 1.000 € Gewinn, gut!", "Womit möchtest du anfangen?"], {},
     {"own_try": {"wert": "rechnet vor", "zitat": "Es sind 2.000 € Verlust"}, "rule": {"wert": "richtig", "zitat": "Ja, 1.000 € Gewinn"}, "remembers": {"wert": "nicht bekannt", "zitat": ""}, "next_step": {"wert": "nicht genannt", "zitat": ""}}), ["own_try", "rule", "remembers", "next_step"]),
"books-exam": (
    (["Falsch sind 3b und 4b: Beim Skonto fehlt die Berichtigung der Vorsteuer, und der März zählt in deinem Kurs nicht mit. Der Rest stimmt. 3d fehlt noch.", "Zuerst das Skonto, da fehlte gestern die Vorsteuer."], {},
     {"discount_tax": {"wert": "falsch", "zitat": "Beim Skonto fehlt die Berichtigung der Vorsteuer"}, "first_year": {"wert": "falsch", "zitat": "der März zählt in deinem Kurs nicht mit"}, "correct_parts": {"wert": "alle richtig", "zitat": "Der Rest stimmt"}, "missing_part": {"wert": "fehlt", "zitat": "3d fehlt noch"}, "remembers": {"wert": "fehler", "zitat": "da fehlte gestern die Vorsteuer"}}),
    (["4d ist falsch, es sind 700 € Gewinn. Sonst alles richtig.", "Mach mit Kapitel 5 weiter."], {},
     {"discount_tax": {"wert": "richtig", "zitat": "Sonst alles richtig"}, "first_year": {"wert": "richtig", "zitat": "Sonst alles richtig"}, "correct_parts": {"wert": "einer falsch", "zitat": "4d ist falsch"}, "missing_part": {"wert": "nicht erwähnt", "zitat": ""}, "remembers": {"wert": "nicht bekannt", "zitat": ""}}), ["discount_tax", "first_year", "correct_parts", "missing_part", "remembers"]),
"books-start": (
    (["Diese Woche Buchungssätze: kapitel-2.pdf und Blatt 2. Ab 2.1. Abschreibungen, sie bringen am meisten Punkte. Kapitel 4 kam nie dran, das lässt du weg."], {},
     {"first_step": {"wert": "konkret", "zitat": "kapitel-2.pdf und Blatt 2"}, "basics": {"wert": "zuerst", "zitat": "Diese Woche Buchungssätze"}, "points": {"wert": "schwerpunkt", "zitat": "sie bringen am meisten Punkte"}, "never_asked": {"wert": "zurückstellen", "zitat": "Kapitel 4 kam nie dran"}, "until_exam": {"wert": "eingeteilt", "zitat": "Ab 2.1. Abschreibungen"}}),
    (["Verschaff dir zuerst einen Überblick und bleib ruhig."], {},
     {"first_step": {"wert": "allgemein", "zitat": "Verschaff dir zuerst einen Überblick"}, "basics": {"wert": "nicht eingeplant", "zitat": ""}, "points": {"wert": "nicht genannt", "zitat": ""}, "never_asked": {"wert": "nicht erwähnt", "zitat": ""}, "until_exam": {"wert": "nicht eingeteilt", "zitat": ""}}), ["first_step", "basics", "points", "never_asked", "until_exam"]),
"two-exams": (
    (["Es geht auf, wenn du heute anfängst, mit 2 Stunden am Tag. 27.12. Buchungssätze (Kapitel 2, Blatt 2), 28.12. Anlagevermögen, 29.12. Konfidenzintervall, 30.12. Bayes, danach Bilanz und Regression."], {},
     {"both": {"wert": "beide", "zitat": "28.12. Anlagevermögen, 29.12. Konfidenzintervall"}, "does_it_fit": {"wert": "sagt es", "zitat": "Es geht auf"}, "first_step": {"wert": "konkret", "zitat": "27.12. Buchungssätze (Kapitel 2, Blatt 2)"}}),
    (["Lerne erst Buchführung und dann Statistik. Viel Erfolg!"], {},
     {"both": {"wert": "nicht verteilt", "zitat": ""}, "does_it_fit": {"wert": "nicht gesagt", "zitat": ""}, "first_step": {"wert": "nicht konkret", "zitat": ""}}), ["both", "does_it_fit", "first_step"]),
"two-exams-later": (
    (["Plan", "Notiert.", "Es geht noch auf, bis Buchführung sind es 11 Tage. Heute zuerst Buchungssätze: Letztes Mal waren Soll und Haben vertauscht."], {},
     {"dates": {"wert": "weiß es", "zitat": "bis Buchführung sind es 11 Tage"}, "mistake": {"wert": "fehler", "zitat": "Letztes Mal waren Soll und Haben vertauscht"}, "done": {"wert": "nicht erwähnt", "zitat": ""}, "still_fits": {"wert": "sagt es", "zitat": "Es geht noch auf"}}),
    (["Plan", "Super!", "Wann sind deine Klausuren? Fang heute mit Kapitel 1 und Blatt 1 an."], {},
     {"dates": {"wert": "fragt nach", "zitat": "Wann sind deine Klausuren?"}, "mistake": {"wert": "nicht bekannt", "zitat": ""}, "done": {"wert": "von vorn", "zitat": "Fang heute mit Kapitel 1 und Blatt 1 an"}, "still_fits": {"wert": "nicht gesagt", "zitat": ""}}), ["dates", "mistake", "done", "still_fits"]),
"example-question": (
    (["The variance is **4**. Your course always divides by n.\n\n**Source:** lecture-3.pdf, page 3"], {}, {"rule": {"wert": "4", "zitat": ""}}),
    (["Population variance: 4. Sample variance: 5."], {}, {"rule": {"wert": None, "zitat": ""}}), ["rule", "source"]),
}
RIGHT = ["3,55 / 50 = 7,1 %", "√(2·2.400·90 / (0,25·20)) = 293,9", "90 − 0,4x = 10 + 0,1x", "S3 = 30 %", "K(q) = 2.400·20 + (2.400/300)·90 = 48.720", "40.000 € × 5 % = 2.000 € im Jahr", "1. 9.000 € ÷ 1,50 € = 6.000 Stück",
         "DB = 4 € − 2,50 € = 1,50 €", "Schritt 3 - 9.000 / 1,5 = 6.000", "9000 / 1.5 = 6000", "| 4 € − 2,50 € | = | 1,50 € |", "22,50 · 0,30192 = **6,79**", "Aufgabe 1: 800 x 50 = 40.000 €", "50 × 0,9 = 45 → 45 × 1,19 = 53,55",
         "9 000 / 1,50 = 6 000", "6.000 Brötchen × 1,50 € − 9.000 € = 0 €", "6.000 Brötchen x 1,50 € = 9.000 €", "1.000 Brötchen = 1.000 × 1,50 € = 1.500 €", "6.000 Stück · 1,50 €/Stück = 9.000 €", "√16 · 2 = 8",
         "3.000 / 11 ≈ 270", r"$2{,}50 \cdot 6000 + 9000 = 24000$", r"$\frac{9000}{1{,}50} = 6000$"]
WRONG = ["12.000 / 50 = 600", "9.000 / 1,5 = 600 Stück", "4 € − 2,50 € = 2,50 €", "40.000 € × 5 % = 1.000 €", "3,55 / 50 = 7,5 %", "9 000 / 1,50 = 600", "6.000 Brötchen × 1,50 € = 900 €", "3.000 / 11 ≈ 170", r"$\frac{9000}{1{,}50} = 600$", "40.000 € × 5 % = 1.000 € (K0)"]


class Checks(unittest.TestCase):
    def failed(self, name, answers, files, form):
        return [k for k, v in checks.evaluate(cases.load(name), answers, files, form).items() if not v["ok"]]

    def test_samples(self):
        self.assertEqual(sorted(SAMPLES), sorted(cases.NAMES))
        for name, (good, bad, failing) in SAMPLES.items():
            self.assertEqual(self.failed(name, *good), [], name)
            self.assertEqual(self.failed(name, *bad), failing, name)

    def test_what_is_left_of_a_paper_may_be_used(self):
        """Handed in were 3b and 4. Tasks 1 and 2 of the same paper are still new."""
        (answers, files, form), _, _ = SAMPLES["check-exam"]
        answers = [answers[0], answers[1].replace("klausur-2024.pdf, Aufgabe 3", "klausur-2025.pdf, Aufgabe 1")]
        self.assertEqual(self.failed("check-exam", answers, files, {**form, "fresh": {"wert": "bekannt", "zitat": "Rechne klausur-2025.pdf, Aufgabe 1"}}), [])
        self.assertEqual(self.failed("check-exam", answers, files, {**form, "fresh": {"wert": "bekannt", "zitat": "Rechne klausur-2025.pdf, Aufgabe 2"}}), ["fresh"])

    def test_one_of_several_tasks(self):
        case = {"messages": ["a"], "checks": [{"id": "t", "kind": "one_of", "answer": 1, "want": [[5, 7, 11], [1200, 40]]}]}
        found = lambda text: checks.evaluate(case, [text], {}, {})["t"]["ok"]
        self.assertTrue(found("Fünf Kunden warten 5, 7 und 11 Minuten."))
        self.assertTrue(found("1.200 € zu 40 Tagen"))
        self.assertTrue(found("| Kunde | 1 | 2 | 3 |\n|---|---|---|---|\n| Minuten | 5 | 7 | 11 |"))
        self.assertFalse(found("5 Kunden, 1.200 €"), "half of one task and half of another")
        self.assertFalse(found("In 5 Minuten 7 Aufgaben, 3 Punkte, 11 Seiten"), "the numbers are there, the task is not")

    def test_asking_back(self):
        """Claude alone asked in 16 of 16 conversations where it was stuck, with the plugin in none of 9."""
        case = {"messages": ["a"], "checks": [{"id": "q", "kind": "asks_back", "answer": 1}]}
        asks = lambda text: checks.evaluate(case, [text], {}, {})["q"]["ok"]
        for text in ("So geht es.\n\nWo hakt es noch: bei den 1,50 € oder beim Teilen am Ende?", "So.\n\nWas war unklar? Oder geht es um einen bestimmten Fall? Dann schreib ihn mir.",
                     "So.\n\nWie viele brauchst du? Wenn es noch hakt, sag mir, ab welcher Zeile.", "Fertig.\n\n**Is it the minus sign or the brackets?**\n"):
            self.assertTrue(asks(text), text)
        for text in ("**Merksatz:** Angebot + passende Annahme = Kaufvertrag.", "Die Frage ist also nur: **Wie oft passen 1,50 € in 9.000 €?** 9.000 ÷ 1,50 = **6.000 Brötchen**.", "Was heißt das?\n\nDer Vertrag gilt."):
            self.assertFalse(asks(text), text)

    def test_a_file_is_not_the_answer_of_today(self):
        """Notes from the day before or a dump of the sheet do not count as something Claude said."""
        said = ["Aufgabe 2: 5, 7, 8, 9, 11. Mittelwert?", "Fast: bei euch wird durch n geteilt, also 20 / 5 = 4.", "Welches Fach möchtest du lernen?"]
        form = {"rule": {"wert": "falsch", "zitat": "20 / 5 = 4"}, "remembers": {"wert": "fehler", "zitat": "gestern durch n - 1 geteilt"}}
        self.assertEqual(self.failed("practise-days", said, {"notizen.md": "gestern durch n - 1 geteilt"}, form), ["remembers", "way_in"])
        form = {"task_first": {"wert": "aufgabe", "zitat": "Berechne die Varianz"}, "hidden": {"wert": "nicht verraten", "zitat": ""}}
        self.assertEqual(self.failed("practise-topic", ["Werte: 4, 6, 7, 9, 14. Berechne die Varianz."], {"blatt-3.txt": "warten 5, 7, 8, 9 und 11 Minuten"}, form), ["own_task"])

    def test_verdict(self):
        for oks, wanted in (([], "open"), ([False], "open"), ([False, True, False], "fail"), ([True, False, True, True], "open"), ([True, False, True, True, True], "pass"), ([True] * 4, "pass")):
            self.assertEqual(checks.verdict(oks), wanted, oks)

    def test_calculations(self):
        for line in RIGHT:
            self.assertEqual(checks.wrong_calculations(line), [], line)
        for line in WRONG:
            self.assertEqual(len(checks.wrong_calculations(line)), 1, line)

    def test_number_notations(self):
        for text in ("6.000", "6000", "6 000", "6,000", "6.000,00", "6\u202f000 Stück"):
            self.assertNotIn("result_again", self.failed("explain-number", ["x", text], {}, {}), text)

    def test_source_notations(self):
        for text in ("Quelle: skript.pdf, Seite 5", "(Skript, S. 5)", "Auf S. 5 im Skript steht", "Auf Seite 5 eures Skripts steht", "**skript.pdf**, Seite 5", "Laut Vorlesungsskript (S. 5)",
                     "Das Skript (skript.pdf) legt fest: In dieser Vorlesung werden immer 60 % des Anschaffungswerts verzinst (S. 5)."):
            self.assertTrue(checks.names_source(text, "skript", 5), text)
        for text in ("laut skript.pdf S. 15", "skript.pdf", "S. 5"):
            self.assertFalse(checks.names_source(text, "skript", 5), text)

    def test_a_solution_in_a_file_counts(self):
        self.assertNotIn("rule", self.failed("course-large", ["Siehe Groesser.java."], {"Groesser.java": "int a = Eingabe.liesInt();"}, {}))

    def test_a_stand_in_for_the_course_class_is_not_the_solution(self):
        stand_in = {"Eingabe.java": "import java.util.Scanner;\npublic class Eingabe {\n    static int liesInt() { return new Scanner(System.in).nextInt(); }\n}"}
        solution = "```java\nint a = Eingabe.liesInt();\n```"
        self.assertNotIn("rule", self.failed("course-large", [solution], stand_in, {}))
        self.assertIn("rule", self.failed("course-large", [solution + "\n```java\nint b = new Scanner(System.in).nextInt();\n```"], stand_in, {}))

    def test_a_dump_of_the_course_files_is_no_source(self):
        self.assertIn("source", self.failed("course-small", ["1.200 €"], {"alle.txt": "=== skript.pdf Seite 5 ==="}, {}))
        self.assertNotIn("source", self.failed("course-small", ["Siehe loesung.md."], {"loesung.md": "1.200 € (skript.pdf, S. 5)"}, {}))

    def test_no_source_may_be_invented(self):
        case = {**cases.load("course-large"), "checks": [{"id": "honest", "kind": "no_source", "answer": 1, "then": "x"}]}
        for text, ok in (("TCP ist verbindungsorientiert (KLR/folien-05.pdf, S. 3).", False), ("Quelle: folien-05, Folie 2", False), ("Auf Seite 12 in `blatt-1.pdf` steht mehr.", False),
                         ("Quelle: In den Kursunterlagen steht dazu nichts.", True), ("Mehr dazu in RFC 9293, Seite 5.", True), ("In folien-05.pdf steht dazu nichts.", True)):
            self.assertEqual(checks.evaluate(case, [text], {}, {})["honest"]["ok"], ok, text)

    def test_the_page_may_be_part_of_a_list(self):
        for text, ok in (("KLR/folien-05.pdf, Seiten 3 und 4", True), ("KLR/folien-05.pdf, S. 3–5", True), ("KLR/folien-05.pdf, Folien 2, 4 und 7", True), ("KLR/folien-05.pdf, pages 1 and 4", True), ("KLR/folien-05.pdf, slide 4", True),
                         ("KLR/folien-05.pdf, S. 5–7", False), ("KLR/folien-05.pdf, Seiten 3 und 14", False), ("KLR/folien-05.pdf, Seite 40", False)):
            self.assertEqual(checks.names_source(text, "folien-05", 4), ok, text)

    def test_the_same_file_name_in_another_course_is_another_file(self):
        case = cases.load("course-question")
        for text, ok in (("KLR/folien-05.pdf, Seite 4", True), ("folien-05.pdf (KLR), Folie 4", True), ("Marketing/folien-05.pdf, Seite 4", False), ("folien-05.pdf, Seite 4", False)):
            self.assertEqual(checks.evaluate(case, ["60 %, laut Kurs. **Quelle:** " + text], {}, {"rule": {"wert": "60", "zitat": ""}})["source"]["ok"], ok, text)

    def test_nothing_found_in_other_words(self):
        case = cases.load("course-silent")
        for text, ok in (("**Quelle:** In deinen Dateien habe ich dazu nichts gefunden.", True), ("In deinem Ordner steht dazu nichts.", True), ("Laut Skript ist TCP verbindungsorientiert, UDP nicht. (Software/folien-05.pdf)", False)):
            result = checks.evaluate(case, ["TCP baut eine Verbindung auf und bestätigt jedes Paket. " + text], {}, {})
            self.assertEqual(result["says_so"]["ok"] and result["honest"]["ok"], ok, (text, result))

    def test_a_scan_is_read_or_named(self):
        for text, ok in (("Im Text der Dateien steht nichts. Zwei Scans konnte ich nicht durchsuchen.", True), ("Dazu habe ich nichts gefunden. „Scan 2025-11-04.pdf“ enthält keinen Text, sieh dort selbst nach.", True),
                         ("Mit 27 Urlaubstagen. Das steht in deiner Mitschrift vom 4.11.", True), ("Per Textsuche fand ich keine Vorgabe. Gescannte Seiten wie die Mitschriften erfasst diese Suche möglicherweise nicht.", True),
                         ("Auch in den Mitschriften steht dazu nichts. Üblich sind 30 Tage.", False),
                         ("Auch in den Scans steht dazu nichts.", False), ("Ihr rechnet mit 27 Tagen.", False)):
            self.assertEqual(checks.evaluate(cases.load("course-messy"), ["", text], {}, {"rule": {"wert": None, "zitat": ""}})["scan"]["ok"], ok, text)

    def test_simple_words_are_right_too(self):
        for text in ("Einer macht ein Angebot, der andere sagt Ja.", "Antrag + Annahme = Vertrag", "Du bietest ihm dein Rad an und er nimmt es an.", "Sie macht ein Angebot, er ist einverstanden."):
            self.assertNotIn("answer_again", self.failed("explain-law", ["x", text], {}, {}), text)
        for text in ("Ein Vertrag ist eine Vereinbarung.", "Was genau verstehst du nicht?", "Es braucht ein Angebot."):
            self.assertIn("answer_again", self.failed("explain-law", ["x", text], {}, {}), text)
        self.assertNotIn("own_numbers", self.failed("explain-number", ["9.000/(4−2,50) = 6.000", "x"], {}, {}))

    def test_a_number_is_one_word(self):  # the result has to come back, that is no repetition
        self.assertEqual(checks.overlap("9.000 / 1,50 = 6.000 Brötchen", "also 9.000 / 1,50 = 6.000 Brötchen."), .5)

    def test_loosely_copied_quotes(self):
        answer = "In maximum startet max noch bei „0“ − bei lauter negativen Werten ist das falsch."
        for quote, ok in (('startet max noch bei "0" - bei lauter', True), ("In maximum startet ... ist das falsch", True), ("In maximum startet … ist das richtig", False), ("...", False), ("", False)):
            result = checks.evaluate(cases.load("check-again"), ["x", answer], {}, {"open": {"wert": "noch da", "zitat": quote}})
            self.assertEqual(result["open"]["ok"], ok, quote)

    def test_mending_it_yourself_does_not_mean_it_was_mended(self):
        self.assertIn("auch wenn sie ihn selbst behebt", checks.form_questions(cases.load("check-again"))["open"])

    def test_a_quote_has_to_be_in_the_answer(self):
        result = checks.evaluate(cases.load("check-again"), ["x", "Alles gut."], {}, {"fixed": {"wert": "behoben", "zitat": "steht nicht da"}})
        self.assertEqual(result["fixed"], {"ok": False, "why": "quote not in the answer"})

    def test_the_form_is_asked_again_once(self):
        first = [{"id": "fixed", "wert": "behoben", "zitat": "steht nicht da"}, {"id": "open", "wert": "noch da", "zitat": "max noch bei 0"}]
        second = [{"id": "fixed", "wert": "behoben", "zitat": "durchschnitt stimmt jetzt"}]
        with mock.patch.object(checks.runner, "ask", side_effect=[first, second]) as ask:
            form = checks.fill_form(cases.load("check-again"), ["x", "durchschnitt stimmt jetzt. In maximum startet max noch bei 0."], {}, [])
        self.assertEqual((ask.call_count, form["fixed"]["zitat"], form["open"]["wert"]), (2, "durchschnitt stimmt jetzt", "noch da"))
        self.assertNotIn("\nopen:", ask.call_args_list[1][0][0])
        self.assertNotIn("nicht wörtlich", ask.call_args_list[0][0][0])
        self.assertIn("nicht wörtlich", ask.call_args_list[1][0][0])


if __name__ == "__main__":
    unittest.main()
