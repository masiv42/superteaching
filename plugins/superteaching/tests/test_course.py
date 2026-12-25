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
        with zipfile.ZipFile(os.path.join(self.t, name), "w") as z:
            for part, text in parts.items():
                z.writestr(part, text)

    def search(self, *args, cwd=None, code=0, **env):
        r = subprocess.run([sys.executable, SCRIPT, *args], cwd=cwd or self.t, capture_output=True, encoding="utf-8", env={**os.environ, **env}, timeout=60)
        self.assertNotIn("Traceback", r.stderr, r.stderr)
        self.assertEqual(bool(r.returncode), bool(code), r.stdout + r.stderr)
        return r.stdout + r.stderr

    def places(self, out):
        return re.findall(r"(?m)^=== (.*)$", out)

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
        for word, name in (("Überstunde", "a.md"), ("überstunden", "a.md"), ("Deckungsbeitrag", "b.md"), ("Gewinnanteile", "b.md"), ("definition", "c.md"), ("Zuschlag", "d.md"), ("break-even", "d.md"), ("Break even", "d.md")):
            self.assertEqual(self.places(self.search(word)), [name], word)

    def test_short_words_stand_alone(self):
        self.file("a.md", "Feedback nach der Übung"), self.file("b.md", "Der DB ist der Deckungsbeitrag.")
        self.assertEqual(self.places(self.search("db")), ["b.md"])

    def test_rare_words_count_more(self):
        for n in range(30):
            self.file("woche %02d.md" % n, "Kosten, Kosten und noch einmal Kosten")
        self.file("woche 40.md", "Rüstkosten sind Kosten vor dem ersten Stück")
        self.assertEqual(self.places(self.search("Kosten", "Rüstkosten"))[0], "woche 40.md")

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

    def test_long_text_is_cut_around_the_words(self):
        self.file("lang.md", "\n".join("Zeile %d ohne Belang" % n for n in range(4000)) + "\nDer Kapitalwert steht hier.\n" + "\n".join("Zeile %d" % n for n in range(4000)))
        out = self.search("Kapitalwert")
        self.assertIn("Der Kapitalwert steht hier.", out)
        self.assertLess(len(out), 3000)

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

    # does not claim more than it searched

    def test_nothing_found(self):
        self.file("a.md", "Kosten"), self.file("b.md", "Erlöse")
        out = self.search("Transportprotokoll", "Netzwerk")
        self.assertRegex(out, r"Nothing.*2 files")
        self.assertEqual(self.places(out), [])

    def test_no_course_files(self):
        self.assertIn("No course files", self.search("Kosten"))
        self.file("README.md", "Kosten"), self.file("docs/usage.md", "Kosten"), self.file("src/app.py", "Kosten = 1"), self.file("node_modules/x/a.pdf", "Kosten"), self.file(".git/config", "")
        self.assertIn("No course files", self.search("Kosten"))
        self.assertIn("No course files", self.search("Kosten", cwd=self.t + "/docs"))

    def test_notes_in_a_repository_count_beside_real_documents(self):
        self.file(".git/config", ""), self.file("notizen.md", "Kosten")
        self.pack("Folien.pptx", {"ppt/slides/slide1.xml": "<p:sld %s/>" % P})
        self.assertEqual(self.places(self.search("Kosten")), ["notizen.md"])

    def test_never_above_the_working_folder(self):
        self.file("privat/steuer.md", "Kosten 2024"), self.file("kurs/a.md", "Kosten"), self.file("kurs/.versteckt/b.md", "Kosten")
        os.symlink(self.t + "/privat", self.t + "/kurs/link"), os.symlink(self.t + "/privat/steuer.md", self.t + "/kurs/steuer.md")
        self.assertEqual(self.places(self.search("Kosten", cwd=self.t + "/kurs")), ["a.md"])
        for folder in ("..", "../privat", "link", self.t + "/privat"):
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

    def test_without_poppler(self):
        shutil.copy(os.path.join(CASES, "_library/KLR/folien-05.pdf"), self.t), self.file("a.md", "Kosten")
        out = self.search("Kosten", PATH="")
        self.assertEqual(self.places(out), ["a.md"])
        self.assertRegex(out, r"(?s)poppler.*folien-05\.pdf.*Read")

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
