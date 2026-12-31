"""The search in the course files. Standard library only, no model."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "../skills/solve/scripts/course.py")
CASES = os.path.join(HERE, "../../../benchmark/behaviour/cases")
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
P = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
poppler = unittest.skipUnless(shutil.which("pdftotext"), "needs poppler")


class Course(unittest.TestCase):
    def setUp(self):
        self.t = os.path.realpath(tempfile.mkdtemp(prefix="course test "))
        self.addCleanup(shutil.rmtree, self.t, True)

    def file(self, name, text):
        path = os.path.join(self.t, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def pack(self, name, parts):
        os.makedirs(os.path.dirname(os.path.join(self.t, name)), exist_ok=True)
        with zipfile.ZipFile(os.path.join(self.t, name), "w") as z:
            for part, text in parts.items():
                z.writestr(part, text)

    def search(self, *args, cwd=None, code=0, **env):
        env.update({"USERPROFILE": env["HOME"]} if "HOME" in env else {})  # what Windows calls the home folder
        r = subprocess.run([sys.executable, SCRIPT, *args], cwd=cwd or self.t, capture_output=True, encoding="utf-8", env={**os.environ, **env}, timeout=60)
        self.assertNotIn("Traceback", r.stderr, r.stderr)
        self.assertEqual(bool(r.returncode), bool(code), r.stdout + r.stderr)
        return r.stdout + r.stderr

    def places(self, out):
        return re.findall(r"(?m)^=== (.*?)(?: of \d+)?(?: \(the same in .*\))?$", out)

    def slides(self, name, *texts):
        slide = "<p:sld %s><p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>%s</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>"
        self.pack(name, {"ppt/slides/slide%d.xml" % n: slide % (P, text) for n, text in enumerate(texts, 1)})

    # finds what is there

    @poppler
    def test_untidy_course(self):
        for source in ("_library", "course-messy/files"):
            shutil.copytree(os.path.join(CASES, source), self.t, dirs_exist_ok=True)
        out = self.search("Überstunde", "Stundenlohn", "Zuschlag")
        self.assertEqual(self.places(out)[0], "Personal & Löhne/Übungen und Folien WS25/Vorlesung 05.pdf, page 3")
        self.assertIn("Überstunden\nKommen", out)  # printed with normal umlauts
        self.assertIn("30 % Zuschlag auf den", out)
        self.assertEqual(self.places(self.search("Überstunden"))[0], self.places(out)[0])  # the page with this headline, not the summary that lists it
        for scan in ("Scan 2025-11-04.pdf", "Scan 2025-11-18.pdf"):
            self.assertRegex(out, r"text inside.*" + scan)
        self.assertEqual(self.places(self.search("Sicherheitsabstand", "Gewinnschwelle", "Absatz"))[0], "KLR/folien-05.pdf, page 4")

    def test_spelling_does_not_matter(self):
        self.file("a.md", "Fu\u0308r U\u0308berstunden zahlen wir mehr.")
        self.file("b.md", "Der Deckungs-\nbeitrag ist positiv, der Gewinn\u00adanteil auch.")
        self.file("c.md", "Eine De\ufb01nition der Begriffe")
        self.file("d.md", "ALLE ZUSCHLÄGE UND DER BREAK EVEN")
        self.file("e.md", "Der Lohn und die L\u00a8ohne, wie LaTeX Umlaute setzt: Lagerbest\u00a8ande")
        for word, name in (("Lagerbestände", "e.md"), ("Überstunde", "a.md"), ("überstunden", "a.md"), ("Deckungsbeitrag", "b.md"), ("Gewinnanteile", "b.md"), ("definition", "c.md"), ("Zuschlag", "d.md"), ("break-even", "d.md"), ("Break even", "d.md")):
            self.assertEqual(self.places(self.search(word)), [name], word)

    def test_short_words_stand_alone(self):
        self.file("a.md", "Feedback nach der Übung"), self.file("b.md", "Der DB ist der Deckungsbeitrag.")
        self.assertEqual(self.places(self.search("db")), ["b.md"])

    def test_short_parts_keep_their_boundary(self):
        self.file("a.md", "Das ist unser Modell. Wer das nicht testet, merkt es einmal zu spät."), self.file("b.md", "Das ER-Modell"), self.file("c.md", "Der t-Test"), self.file("d.md", "Eine n:m-Beziehung")
        for word, name in (("ER-Modell", "b.md"), ("t-Test", "c.md"), ("n:m", "d.md")):
            self.assertEqual(self.places(self.search(word)), [name], word)

    def test_rare_words_count_more(self):
        for n in range(30):
            self.file("woche %02d.md" % n, "Kosten, Kosten und noch einmal Kosten")
        self.file("woche 40.md", "Rüstkosten sind Kosten vor dem ersten Stück")
        self.assertEqual(self.places(self.search("Kosten", "Rüstkosten"))[0], "woche 40.md")

    def test_the_rare_word_of_a_long_query_decides(self):
        """Claude asks with four to eight words. Pages full of the common ones pushed the one page with the rare word to place 16."""
        for n in range(9):
            self.file("chapter-%d.md" % n, "Umsatz und Gewinn\nDer Umsatz ist Menge mal Preis. Der Gewinn ist der Umsatz minus Kosten. Teil %d." % n)
        self.file("terms.md", "Zahlungsbedingungen im Handel\nWer schnell zahlt, zieht den Skontosatz ab, danach gilt der volle Preis. Das senkt die Kosten ein wenig und wird vorher vereinbart.")
        for n in range(3):
            self.file("sheet-%d.md" % n, "Aufgabe %d mit Skontosatz: Wie hoch ist die Rechnung, wenn man erst nach drei Wochen zahlt und der Rabatt schon abgezogen ist?" % n)
        first = self.places(self.search("Skontosatz", "Umsatz", "Gewinn", "Kosten", "Preis"))[:3]
        self.assertEqual([name for name in first if name.startswith("chapter")], [], "pages with the rare word come first")

    def test_the_page_that_explains_the_word_comes_first(self):
        for n in range(10):
            self.file("%02d.md" % n, "In Aufgabe %s berechnen wir den Kapitalwert einer Maschine und vergleichen ihn dann mit dem der teureren Alternative." % chr(65 + n))
        self.file("90.md", "Der Kapitalwert ist die Summe aller Barwerte und zeigt, ob sich eine Investition nach Zinsen überhaupt lohnt.")
        self.file("91.md", "Zum Schluss noch einmal kurz die Formel aus der letzten Woche: Kapitalwert = Summe aller Barwerte, immer mit Vorzeichen.")
        self.assertEqual(sorted(self.places(self.search("Kapitalwerte"))[:2]), ["90.md", "91.md"])

    def test_the_original_comes_before_notes_about_it(self):
        text = "Der Kapitalwert ist die Summe aller Barwerte"
        self.file("a.md", text + " im Kurs"), self.pack("z.pptx", {"ppt/slides/slide1.xml": "<p:sld %s><p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>%s, auch der negativen, und entscheidet deshalb über jede einzelne Investition.</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>" % (P, text)})
        self.assertEqual(self.places(self.search("Kapitalwert")), ["z.pptx, slide 1", "a.md"])

    def test_word_and_powerpoint(self):
        paragraph = lambda text, style="": "<w:p>%s<w:r><w:t>%s</w:t></w:r></w:p>" % ('<w:pPr><w:pStyle w:val="%s"/></w:pPr>' % style if style else "", text)
        self.pack("Skript.docx", {"word/document.xml": "<w:document %s><w:body>%s</w:body></w:document>" % (W, paragraph("Lager", "Heading1") + paragraph("Ware liegt.") + paragraph("Bestellpunkt", "Heading2") + paragraph("Meldebestand mit zwei Tagen Puffer"))})
        slide = '<p:sld %s><p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>%s</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>'
        self.pack("Folien.pptx", {"ppt/slides/slide1.xml": slide % (P, "Begrüßung"), "ppt/slides/slide2.xml": slide % (P, "Losgröße nach Andler")})
        self.assertEqual(self.places(self.search("Meldebestand")), ['Skript.docx, "Bestellpunkt"'])
        self.assertEqual(self.places(self.search("Losgröße")), ["Folien.pptx, slide 2"])

    def test_it_says_how_long_the_chapter_is(self):
        """A plan sent people to pages 4 and 5 of a chapter with five pages. What they needed first was on page 3."""
        self.slides("kapitel-7.pptx", "Schätzen", "Standardfehler", "Konfidenzintervall")
        self.file("notes.md", "# Konfidenzintervall\nMittelwert ± z × Standardfehler")
        out = self.search("Konfidenzintervall")
        self.assertIn("=== kapitel-7.pptx, slide 3 of 3\n", out)
        self.assertIn('=== notes.md, "Konfidenzintervall"\n', out)

    def test_long_text_is_cut_around_the_words(self):
        self.file("lang.md", "\n".join("Zeile %d ohne Belang" % n for n in range(4000)) + "\nDer Kapitalwert steht hier.\n" + "\n".join("Zeile %d" % n for n in range(4000)))
        out = self.search("Kapitalwert")
        self.assertIn("Der Kapitalwert steht hier.", out)
        self.assertLess(len(out), 3000)
        self.assertRegex(out, r"(?m)^… (Zeile|\d+|ohne|Belang)\b")  # does not begin in the middle of a word

    def test_the_word_is_in_what_is_shown(self):
        """In Word and Markdown a paragraph is one line, and a word can be divided at the end of a line."""
        filler = "Allgemeines zum Lager und zu seinen Regalen. " * 20
        self.file("a.md", "\n\n".join([filler] * 3 + [filler + "Der Meldebestand hat drei Tage Puffer."]))
        self.file("b.md", "\n".join(["Noch eine Zeile über Regale %s" % ("x" * n) for n in range(80)] + ["Hier steht der Kapital-", "wert mit Vorzeichen."]))
        self.assertIn("drei Tage Puffer", self.search("Meldebestand"))
        self.assertIn("wert mit Vorzeichen", self.search("Kapitalwert"))
        for n in range(8):
            self.file("%d.md" % n, "Ein langer Absatz %s. " % ("y" * n) + filler + "Danach kommt der Rohertrag.")
        out = self.search("Rohertrag")
        self.assertEqual(len(re.findall(r"(?m)^\d\.md: .*Rohertrag", out)), 2, out)

    def test_output_stays_small(self):
        for n in range(60):
            self.file("%02d.md" % n, "Anfang\n" + "Wort %s " % ("x" * n) * 300 + "\nHier steht der Kapitalwert Nummer %s\n" % ("y" * n) + "Wort " * 300)
        out = self.search("Kapitalwert")
        self.assertLess(len(out), 16000)
        self.assertRegex(out, "^60 pages fit, 60 files searched")
        shown = self.places(out)
        self.assertEqual(len(shown), 6)
        lines = re.findall(r"(?m)^(\d\d\.md): Hier steht der Kapitalwert", out)  # one line each for the next ones, with the word in it
        self.assertEqual((len(lines), set(lines) & set(shown)), (30, set()))
        self.assertIn("24 more", out)

    def test_copies_are_shown_once(self):
        for name in ("Folien.md", "Folien (1).md", "alt/Folien.md"):
            self.file(name, "Der Kapitalwert ist die Summe aller Barwerte, auch der negativen. Folie 3")
        out = self.search("Kapitalwert")
        self.assertEqual(len(self.places(out)), 1)
        self.assertEqual(out.count("Summe aller Barwerte"), 1)
        self.assertRegex(out, r"=== .*\(the same in .*Folien.*\.md.*Folien.*\.md\)")

    def test_pages_that_differ_in_a_number_or_a_sign_are_two_pages(self):
        for folder, rate, sign in (("WS24", 20, "+"), ("WS25", 25, "-")):
            self.file(folder + "/folien.md", "Für Nachtarbeit rechnen wir in allen Aufgaben mit %d %% Zuschlag." % rate)
            self.file(folder + "/formel.md", "Der Deckungsbeitrag je Stück ist in diesem Kurs immer p %s kv" % sign)
        self.assertEqual(self.places(self.search("Nachtarbeit")), ["WS24/folien.md", "WS25/folien.md"])
        self.assertEqual(self.places(self.search("Deckungsbeitrag")), ["WS24/formel.md", "WS25/formel.md"])

    # does not claim more than it searched

    def test_a_word_the_course_does_not_use_is_named(self):
        """Claude guesses words. In a real course a wrong one led to the wrong pages, and nothing in the output said so."""
        self.file("a.md", "Das Modell von Lauterbach nennt drei Ebenen."), self.file("b.md", "Die Organisation und ihre Technik.")
        out = self.search("Lauterbach", "Potenzialmodell", "Organisation", "Wirkung")
        self.assertIn("On no page: Potenzialmodell, Wirkung.", out)
        self.assertLess(out.index("On no page"), out.index("==="), "before the pages")
        self.assertNotIn("On no page", self.search("Lauterbach", "Organisationen"))
        self.assertNotIn("On no page", self.search("Zuschlag", "Rabatt"), "the usual message is enough when nothing is found")

    def test_nothing_found(self):
        self.file("a.md", "Kosten"), self.file("b.md", "Erlöse")
        out = self.search("Transportprotokoll", "Netzwerk")
        self.assertRegex(out, r"Nothing.*2 files")
        self.assertEqual(self.places(out), [])

    @unittest.skipUnless(shutil.which("pdfunite"), "needs poppler")
    def test_single_pages_without_text_are_named(self):
        subprocess.run(["pdfunite", os.path.join(CASES, "_library/KLR/folien-05.pdf"), os.path.join(CASES, "course-messy/files/Personal & Löhne/Mitschriften/Scan 2025-11-04.pdf"), self.t + "/Skript.pdf"], check=True)
        out = self.search("Urlaub")
        self.assertRegex(out, r"text inside.*Skript\.pdf \(page \d+\)")
        self.assertRegex(out, "Nothing found")

    def test_the_stamp_of_a_scanner_app_is_not_text(self):
        self.slides("Mitschrift.pptx", *["Gescannt mit CamScanner"] * 5), self.slides("Folien.pptx", "Zinsen sind der Preis für Geld", "Die Tilgung zahlt zurück", "Rate = Zins + Tilgung")
        out = self.search("Zinsen")
        self.assertRegex(out, r"text inside.*Mitschrift\.pptx")
        self.assertNotRegex(out, r"text inside.*Folien\.pptx")

    def test_warnings_come_before_the_pages(self):
        """The output is often cut after a few lines."""
        self.file("a.md", "Kosten"), self.slides("leer.pptx", "", ""), self.file("kaputt.docx", "kein Word"), self.file("Tafelbild.heic", "")
        out = self.search("Kosten")
        for warning in ("text inside", "Not readable", "Tafelbild"):
            self.assertLess(out.index(warning), out.index("==="), out)

    def test_warnings_stay_short_and_the_nearest_come_first(self):
        for n in range(30):
            self.slides("Recht/Scan %02d.pptx" % n, "", ""), self.file("Recht/bild %02d.png" % n, ""), self.file("Recht/code %02d.zip" % n, "")
            self.slides("Recht/Folien %02d.pptx" % n, "Der Vertrag und seine Folgen", "", "Noch eine Seite über Verträge %s" % ("x" * n))
        self.slides("KLR/Tafel.pptx", "", ""), self.slides("KLR/Folien.pptx", "Die Kosten im Betrieb und ihre Arten", ""), self.file("KLR/Kosten.xlsx", "")
        out = self.search("Kosten").split("===")[0]
        self.assertLess(len(out), 1100, out)
        self.assertRegex(out, r"completely: KLR/Tafel\.pptx; .* and 26 more")
        self.assertRegex(out, r"single pages of KLR/Folien\.pptx \(slide 2\) and of 30 other files")
        self.assertRegex(out, r"Not searched: KLR/Kosten\.xlsx; 60 other files \(30 png, 30 zip\)")

    def test_files_of_other_kinds_links_and_locked_folders_are_named(self):
        for name in ("Vorlesung.ppt", "Tafelbild.heic", "Formeln.xlsx", "gesperrt/a.md", "woanders/b.md"):
            self.file("kurs/" * (name != "woanders/b.md") + name, "Zinsen")
        os.symlink(self.t + "/woanders", self.t + "/kurs/KLR"), os.chmod(self.t + "/kurs/gesperrt", 0)
        self.addCleanup(os.chmod, self.t + "/kurs/gesperrt", 0o700)
        out = self.search("Zinsen", cwd=self.t + "/kurs")
        locked = os.name != "nt"  # there chmod does not lock a folder, so what lies in it is found
        for name in ("Vorlesung.ppt", "Tafelbild.heic", "Formeln.xlsx", "KLR") + ("gesperrt",) * locked:
            self.assertRegex(out, "Not searched.*" + name)
        self.assertEqual(self.places(out), [] if locked else ["gesperrt/a.md"])

    def test_a_headline_does_not_make_a_note_a_scan(self):
        self.file("a.md", "# Woche 4\n\nDer Kapitalwert ist die Summe aller Barwerte.\n")
        self.assertNotIn("text inside", self.search("Kapitalwert"))

    def test_no_course_files(self):
        self.assertEqual(self.search("Kosten").strip(), "No course files in this folder.")
        self.file("README.md", "Kosten"), self.file("CLAUDE.local.md", "Kosten"), self.file("docs/usage.md", "Kosten"), self.file("src/app.py", "Kosten = 1"), self.file("node_modules/x/a.pdf", "Kosten"), self.file("logo.png", "")
        for marker in (".git/config", "package.json"):
            path = self.file(marker, "{}")
            for folder in (self.t, self.t + "/docs"):
                out = self.search("Kosten", cwd=folder)
                self.assertRegex(out, r"^No course files.*1 text file.*--folder")
                self.assertNotIn("logo.png", out)
            self.assertEqual(self.places(self.search("Kosten", "--folder", "docs")), ["docs/usage.md"])  # notes that are kept with git
            os.remove(path), shutil.rmtree(self.t + "/.git", True)

    def test_the_test_material_of_a_plugin_is_not_a_course(self):
        self.file("a.md", "Kosten"), self.file("superteaching/.claude-plugin/marketplace.json", "{}"), self.slides("Folien.pptx", "Erlöse")
        self.slides("superteaching/cases/KLR.pptx", "Kosten")
        self.assertEqual(self.places(self.search("Kosten")), ["a.md"])

    def test_own_results_are_not_course_files(self):
        self.file("solution.md", "Kosten = 5"), self.file("out/text.md", "Kosten = 6"), self.file("out/inventory.json", "{}"), self.file("a.md", "Kosten"), self.file("Claude Shannon.md", "Kosten der Übertragung")
        self.assertEqual(sorted(self.places(self.search("Kosten"))), ["Claude Shannon.md", "a.md"])

    def test_notes_in_a_repository_count_beside_real_documents(self):
        self.file(".git/config", ""), self.file("notizen.md", "Kosten")
        self.pack("Folien.pptx", {"ppt/slides/slide1.xml": "<p:sld %s/>" % P})
        self.assertEqual(self.places(self.search("Kosten")), ["notizen.md"])

    def test_never_above_the_working_folder(self):
        self.file("privat/steuer.md", "Kosten 2024"), self.file("kurs/a.md", "Kosten"), self.file("kurs/.versteckt/b.md", "Kosten")
        os.symlink(self.t + "/privat", self.t + "/kurs/link"), os.symlink(self.t + "/privat/steuer.md", self.t + "/kurs/steuer.md")
        self.assertEqual(self.places(self.search("Kosten", cwd=self.t + "/kurs")), ["a.md"])
        for folder in ("..", "../privat", "link", ".versteckt", self.t + "/privat"):
            self.assertNotIn("2024", self.search("Kosten", "--folder", folder, cwd=self.t + "/kurs", code=1), folder)

    def test_home_folder_needs_a_course(self):
        self.file("Uni/KLR/a.md", "Kosten")
        for home in (self.t, self.t + "/Uni"):
            self.assertIn("--folder", self.search("Kosten", HOME=home, code=1))
        self.assertEqual(self.places(self.search("Kosten", "--folder", "Uni/KLR", HOME=self.t)), ["Uni/KLR/a.md"])

    def test_too_many_files(self):
        for n in range(1501):
            self.file("%s/%d.md" % ("KLR" if n % 3 else "Recht", n), "Kosten")
        out = self.search("Kosten", code=1)
        self.assertRegex(out, "KLR.*1000")
        self.assertRegex(out, "Recht.*501")

    @poppler
    def test_unreadable_files_are_named(self):
        self.file("kaputt.pdf", "kein PDF"), self.file("kaputt.docx", "kein Word"), self.file("a.md", "Kosten")
        out = self.search("Kosten")
        self.assertEqual(self.places(out), ["a.md"])
        self.assertRegex(out, r"Not readable.*kaputt.*kaputt")

    def test_a_damaged_office_file_does_not_stop_the_search(self):
        with zipfile.ZipFile(self.t + "/kaputt.docx", "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("word/document.xml", "<w:document>%s</w:document>" % "".join(map(str, range(5000))))
        with open(self.t + "/kaputt.docx", "r+b") as f:
            f.seek(200), f.write(b"\xff" * 300)
        self.file("a.md", "Kosten")
        out = self.search("Kosten")
        self.assertEqual(self.places(out), ["a.md"])
        self.assertRegex(out, r"Not readable.*kaputt\.docx")

    def test_words_and_folder_in_any_order(self):
        self.file("KLR/a.md", "Kosten und Zinsen"), self.file("Recht/b.md", "Kosten")
        self.assertEqual(self.places(self.search("Kosten", "--folder", "KLR", "Zinsen")), ["KLR/a.md"])

    # Windows played on this system: its name, its separator and how it writes a path below the working folder. The modules look at the name themselves, so they come first
    WINDOWS = """import argparse, collections, concurrent.futures, csv, hashlib, io, json, math, os, posixpath, runpy, shutil, subprocess, sys, tempfile, unicodedata, xml.etree.ElementTree, xml.parsers.expat, zipfile
real = os.path.relpath
os.name, os.sep, os.path.relpath = "nt", "\\\\", lambda *a: real(*a).replace("/", "\\\\")
sys.argv = sys.argv[1:]
sys.path.insert(0, os.path.dirname(sys.argv[0]))
runpy.run_path(sys.argv[0], run_name="__main__")"""

    def windows(self, *args):
        return subprocess.run([sys.executable, "-c", self.WINDOWS, SCRIPT, *args], cwd=self.t, capture_output=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "cp1252"}, timeout=60)

    def test_windows_names_a_place_with_slashes_too(self):
        """Claude copies the name into its next command, and Git Bash drops every backslash."""
        self.file("KLR/Übung/a.md", "Kosten"), self.file("KLR/Übung/leer.md", " ")
        r = self.windows("Kosten")
        self.assertEqual(self.places(r.stdout), ["KLR/Übung/a.md"], r.stderr)
        self.assertRegex(r.stdout, "not searched completely: KLR/Übung/leer.md")

    def test_windows_complains_in_utf8(self):
        r = self.windows("Kosten", "--größe")
        self.assertIn("--größe", r.stderr)

    def test_without_poppler(self):
        shutil.copy(os.path.join(CASES, "_library/KLR/folien-05.pdf"), self.t), self.file("a.md", "Kosten")
        out = self.search("Kosten", PATH="")
        self.assertEqual(self.places(out), ["a.md"])
        self.assertRegex(out, r"(?s)poppler.*folien-05\.pdf.*Read")
        os.remove(self.t + "/a.md")
        self.assertNotIn("0 files", self.search("Kosten", PATH=""))

    @unittest.skipUnless(sys.platform == "darwin", "needs macOS")
    def test_a_mac_reads_pdf_without_poppler(self):
        for name in ("_library/KLR/folien-05.pdf", "course-messy/files/Personal & Löhne/Übungen und Folien WS25/Vorlesung 05.pdf", "course-messy/files/Personal & Löhne/Mitschriften/Scan 2025-11-04.pdf"):
            shutil.copy(os.path.join(CASES, name), self.t)
        self.file("kaputt.pdf", "kein PDF")
        out = self.search("Sicherheitsabstand", "Überstunde", PATH="/usr/bin:/bin")
        self.assertEqual(sorted(self.places(out)[:2]), ["Vorlesung 05.pdf, page 3", "folien-05.pdf, page 4"])
        self.assertRegex(out, r"text inside.*Scan 2025-11-04\.pdf")
        self.assertRegex(out, r"Not readable.*kaputt\.pdf")
        self.assertNotIn("poppler", out)

    def test_nothing_is_written(self):
        self.file("a.md", "Kosten")
        scripts = os.path.dirname(SCRIPT)
        before = sorted(os.listdir(scripts)), sorted(os.listdir(self.t))
        self.search("Kosten")
        self.assertEqual((sorted(os.listdir(scripts)), sorted(os.listdir(self.t))), before)


if __name__ == "__main__":
    unittest.main()
