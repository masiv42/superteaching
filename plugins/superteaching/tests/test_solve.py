"""Intake of all file types and the completeness check. Standard library only, no model."""
import importlib.util
import io
import json
import ntpath
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
import unittest.mock
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "../skills/solve/scripts")
EXAMS = os.path.join(HERE, "../../../benchmark/exams")
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'
P = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
S = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

SHEET = """Klausur, 30 Punkte
Aufgabe 1: Zinsen                                   12 Punkte
Gegeben ist ein Darlehen.
a) Berechnen Sie die Rate. (5 P)
b) Erklären Sie Abbildung 7. (7 P)
Aufgabe 2 (18 Punkte)
a) Nennen Sie zwei Gründe. (8 P)
b) Nutzen Sie Anlage 2. (4 P)
Korrektur zu Aufg. 1: Zinssatz 3,9 % statt 3,6 %
"""


def pack(path, parts):
    with zipfile.ZipFile(path, "w") as z:
        for name, text in parts.items():
            z.writestr(name, text)


class Base(unittest.TestCase):
    def setUp(self):
        self.t = os.path.realpath(tempfile.mkdtemp(prefix="solve test "))
        self.addCleanup(shutil.rmtree, self.t, True)

    def file(self, name, text):
        with open(os.path.join(self.t, name), "w", encoding="utf-8") as f:
            f.write(text)
        return os.path.join(self.t, name)

    def run_script(self, name, *args, path=None):
        env = {**os.environ, **({"PATH": path} if path is not None else {})}
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, name), *args], capture_output=True, encoding="utf-8", env=env, timeout=170)
        self.assertNotIn("Traceback", r.stderr, r.stderr)
        return r.returncode, r.stdout + r.stderr

    def intake(self, *files, path=None):
        folder = tempfile.mkdtemp(dir=self.t, prefix="out")
        code, out = self.run_script("intake.py", *files, "--out", folder, path=path)
        self.assertEqual(code, 0, out)
        with open(folder + "/text.md", encoding="utf-8") as f, open(folder + "/inventory.json", encoding="utf-8") as g:
            return out, f.read(), json.load(g)


class Intake(Base):
    def test_parts_points_and_gaps(self):
        out, _, inv = self.intake(self.file("sheet.txt", SHEET))
        self.assertEqual([(p["id"], p["points"]) for p in inv["parts"]], [("1a", 5), ("1b", 7), ("2a", 8), ("2b", 4)])
        self.assertIn("task 2: parts add up to 12, the sheet says 18", out)
        self.assertNotIn("task 1: parts", out)
        for missing in ("Abbildung 7", "Anlage 2"):
            self.assertIn(missing, out)
        self.assertIn("3,9 % statt 3,6 %", out)

    def test_other_numbering_styles(self):
        for text, ids in (("Exercise 1 [10 marks]\n(a) Solve. [4 marks]\n(b) Prove it. [6 marks]\n", ["1a", "1b"]), ("1. Was ist ein Kernel?\n2. Was ist RAM?\n3. Was ist ROM?\n", ["1", "2", "3"]),
                          ("Aufgabe 3\n3.1 Definieren Sie BIP.\n3.2 Nennen Sie zwei Beispiele.\n", ["3.1", "3.2"]), ("Aufgabe 1: Berechnen Sie 3 + 4.\nAufgabe 2: Beweisen Sie den Satz.\n", ["1", "2"]), ("Was ist der Median von 1, 2, 9?", [])):
            self.assertEqual([p["id"] for p in self.intake(self.file("x.txt", text))[2]["parts"]], ids, text)

    def test_misread_letters_and_false_alarms(self):
        out, _, inv = self.intake(self.file("x.txt", "Aufgabe 1 (9 Punkte)\na) Anlage C kostet 80. (3 ₽)\nb) Finden Sie alle Fehler. Nennen Sie Ursache und Korrektur. (2 P)\ne) F dauert 9 statt 3 Tage. Was folgt?\nd) Und nun? {4 P)\n"))
        self.assertEqual([(p["id"], p["points"]) for p in inv["parts"]], [("1a", 3), ("1b", 2), ("1c", None), ("1d", 4)])
        self.assertNotIn("POSSIBLE CORRECTION", out)
        self.assertNotIn("NOT FOUND", out)
        self.assertIn("points not readable: 1c", out)

    def test_part_continues_on_next_page_only_once(self):
        a, b = self.file("p1.txt", "Aufgabe 1 (6 Punkte)\na) Rechnen Sie. (2 P)\nb) Begründen Sie, ob\n"), self.file("p2.txt", "der Wert stimmt. (4 P)\nc) Zeichnen Sie.\nAufgabe 2\na) x\n")
        self.assertEqual([p["id"] for p in self.intake(a, b)[2]["parts"]], ["1a", "1b", "1c", "2a"])

    def test_second_sheet_with_the_same_numbers_is_pointed_out(self):
        one = self.file("sheet1.txt", "Aufgabe 1 (10 Punkte)\na) x (4 P)\nb) y (6 P)\n")
        for text in ("Aufgabe 1 (12 Punkte)\na) x (5 P)\nb) y (7 P)\n", "Aufgabe 1\nEin Text dazu.\na) x\n", "Aufgabe 1: Beweisen Sie den Satz.\n", "Aufgabe 1\nBeweisen Sie den Satz.\nAufgabe 2\nErklären Sie Skonto.\n", "Aufgabe 1 Zinsen\nBerechnen Sie die Rate.\n", "Aufgabe 1 Zinsen\n1.1 Definieren Sie BIP.\n"):
            out, _, inv = self.intake(one, self.file("sheet2.txt", text))
            self.assertIn("task 1 starts again in sheet2.txt", out, text)
            self.assertEqual(inv["repeated"], [{"task": "1", "file": "sheet2.txt"}], text)

    def test_second_sheet_with_plain_numbers_is_pointed_out(self):
        out = self.intake(self.file("sheet1.txt", "1. Was ist ein Kernel?\n2. Was ist RAM?\n"), self.file("sheet2.txt", "1. Was ist Skonto?\n2. Was ist Rabatt?\n"))[0]
        self.assertIn("task 1 starts again in sheet2.txt", out)

    def test_sheets_with_the_same_file_name_are_told_apart(self):
        os.mkdir(self.t + "/other")
        out = self.intake(self.file("sheet.txt", "Aufgabe 1\na) x\n"), self.file("other/sheet.txt", "Aufgabe 1\na) y\n"))[0]
        self.assertIn("task 1 starts again in sheet.txt", out)

    def test_remarks_on_another_page_are_not_a_second_sheet(self):
        one = self.file("p1.txt", "Aufgabe 1 (10 Punkte)\na) x (4 P)\n")
        for text in ("b) Nutzen Sie das Ergebnis aus\nAufgabe 1 und runden Sie. (6 P)\n", "Aufgabe 1 (Fortsetzung)\nb) y (6 P)\n", "b) y (6 P)\nAufg. 1: in A4 steht 130, nicht 100\nAufgabe 2\na) z\n",
                     "b) y (6 P)\nAufgabe 2\nNehmen Sie das Ergebnis aus\nAufgabe 1 als Startwert.\na) z\n"):
            out, _, inv = self.intake(one, self.file("p2.txt", text))
            self.assertNotIn("starts again", out, text)
            self.assertEqual(inv["repeated"], [], text)

    def test_word(self):
        doc = '<w:document %s><w:body><w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Aufgabe 1</w:t></w:r></w:p><w:p><w:r><w:t xml:space="preserve">a) Wert </w:t></w:r><w:ins><w:r><w:t>neu 7</w:t></w:r></w:ins><w:del><w:r><w:delText>alt 5</w:delText></w:r></w:del></w:p><m:oMath><m:r><m:t>x+1</m:t></m:r></m:oMath><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Jahr</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>Wert</w:t></w:r></w:p></w:tc></w:tr><w:tr><w:tc><w:p><w:r><w:t>1</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>40</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>' % W
        note = '<w:%s ' + W + '><w:%s w:id="3"><w:p><w:r><w:t>%s</w:t></w:r></w:p></w:%s></w:%s>'
        pack(self.t + "/a.docx", {"word/document.xml": doc, "word/comments.xml": note % ("comments", "comment", "Rechnen Sie mit 9", "comment", "comments"), "word/footnotes.xml": note % ("footnotes", "footnote", "ohne Steuern", "footnote", "footnotes"), "word/media/image1.png": "x"})
        out, text, inv = self.intake(self.t + "/a.docx")
        for wanted in ("a) Wert neu 7", "| Jahr | Wert |", "| 1 | 40 |", "x+1", "Rechnen Sie mit 9", "ohne Steuern", "alt 5"):
            self.assertIn(wanted, text)
        self.assertRegex(text, r"deleted.*alt 5")
        self.assertIn("image1.png", out)
        self.assertEqual([p["id"] for p in inv["parts"]], ["1a"])

    def test_powerpoint(self):
        slide = '<p:sld %s %s><p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>%s</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>'
        rel = '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="%s/notesSlide" Target="../notesSlides/notesSlide1.xml"/><Relationship Id="rId2" Type="%s/image" Target="../media/image1.png"/></Relationships>' % (REL, REL)
        pack(self.t + "/a.pptx", {"ppt/slides/slide10.xml": slide % (P, "", "Zehnte"), "ppt/slides/slide2.xml": slide % (P, 'show="0"', "Zweite"), "ppt/slides/_rels/slide2.xml.rels": rel, "ppt/notesSlides/notesSlide1.xml": (slide % (P, "", "Zins ist 4 %")).replace("p:sld ", "p:notes ").replace("/p:sld>", "/p:notes>"), "ppt/media/image1.png": "x"})
        out, text, _ = self.intake(self.t + "/a.pptx")
        self.assertLess(text.index("Zweite"), text.index("Zehnte"))
        self.assertIn("Zins ist 4 %", text)
        self.assertRegex(text, "slide 2.*hidden")
        self.assertIn("slide 2", out)  # the picture is listed with its slide

    def test_formulas_keep_their_structure(self):
        """Without fractions and brackets (AW + RW) / 2 becomes AW + RW2, a different rule."""
        t = lambda text: "<m:r><m:t>%s</m:t></m:r>" % text
        part = lambda name, inside: "<m:%s>%s</m:%s>" % (name, inside, name)
        brackets = lambda inside: part("d", part("dPr", "") + part("e", inside))
        power = lambda base, top: part("sSup", part("e", base) + part("sup", top))
        interest = t("Z=") + part("f", part("fPr", "") + part("num", t("AW+RW")) + part("den", t("2"))) + t("·i")
        value = t("K=") + part("nary", '<m:naryPr><m:chr m:val="∑"/></m:naryPr>' + part("sub", t("t=1")) + part("sup", t("n")) + part("e", part("f", part("num", part("sSub", part("e", t("C")) + part("sub", t("t")))) + part("den", power(brackets(t("1+i")), t("t"))))))
        root = part("rad", part("deg", "") + part("e", t("x+1"))) + part("func", part("fName", t("ln")) + part("e", brackets(t("y")))) + part("bar", part("e", t("z")))
        pack(self.t + "/a.docx", {"word/document.xml": '<w:document %s><w:body>%s</w:body></w:document>' % (W, "".join("<w:p><m:oMath>%s</m:oMath></w:p>" % f for f in (interest, value, root)))})
        slide = '<p:sld %s xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"><p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>Zinsen: </a:t></a:r><m:oMathPara><m:oMath>%s</m:oMath></m:oMathPara></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>' % (P, interest)
        pack(self.t + "/b.pptx", {"ppt/slides/slide1.xml": slide})
        text = self.intake(self.t + "/a.docx", self.t + "/b.pptx")[1]
        for wanted in ("Z=(AW+RW)/2·i", "K=∑_(t=1)^n C_t/((1+i)^t)", "√(x+1)ln(y)z\u0304", "Zinsen: Z=(AW+RW)/2·i"):
            self.assertIn(wanted, text)

    def test_deeply_nested_formulas_take_no_time(self):
        """Reading a part more than once doubles the work with every level."""
        for name in ("func", "sSup", "f", "rad", "nary", "d", "acc", "limLow"):
            inside, body = {"f": "num", "limLow": "lim"}.get(name, "e"), "<m:r><m:t>x</m:t></m:r>"
            for _ in range(60):
                body = "<m:%s><m:%s>%s</m:%s></m:%s>" % (name, inside, body, inside, name)
            pack(self.t + "/a.docx", {"word/document.xml": "<w:document %s><w:body><w:p><m:oMath>%s</m:oMath></w:p></w:body></w:document>" % (W, body)})
            r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "intake.py"), self.t + "/a.docx", "--out", self.t + "/" + name], capture_output=True, encoding="utf-8", timeout=15)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_excel(self):
        rows = '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row><row r="2" hidden="1"><c r="A2" t="inlineStr"><is><t>12,50</t></is></c><c r="B2"><f>A2*2</f><v>25</v></c></row><row r="3"><c r="B3" t="e"><v>#DIV/0!</v></c></row>'
        pack(self.t + "/a.xlsx", {"xl/workbook.xml": '<workbook %s><sheets><sheet name="Daten" sheetId="1" r:id="rId1"/><sheet name="Geheim" sheetId="2" state="hidden" r:id="rId2"/></sheets></workbook>' % S,
                                  "xl/_rels/workbook.xml.rels": '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="%s/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="%s/worksheet" Target="/xl/worksheets/sheet2.xml"/></Relationships>' % (REL, REL),
                                  "xl/sharedStrings.xml": "<sst %s><si><t>Preis</t></si><si><r><t>Sum</t></r><r><t>me</t></r></si></sst>" % S, "xl/worksheets/sheet1.xml": "<worksheet %s><sheetData>%s</sheetData></worksheet>" % (S, rows), "xl/worksheets/sheet2.xml": "<worksheet %s><sheetData><row r='1'><c r='A1'><v>4711</v></c></row></sheetData></worksheet>" % S})
        out, text, _ = self.intake(self.t + "/a.xlsx")
        for wanted in ("Preis", "Summe", "=A2*2", "4711"):
            self.assertIn(wanted, text)
        for warning in ("Geheim", "hidden", "A2", "#DIV/0!"):  # hidden sheet and row, number stored as text, error value
            self.assertIn(warning, out)

    def test_windows_finds_sheets_and_slides_too(self):
        """Paths inside an Office file always have slashes. Windows turned them round, and the sheet was missing without a word."""
        self.test_excel(), self.test_powerpoint()  # leave a.xlsx and a.pptx
        spec = importlib.util.spec_from_file_location("intake_on_windows", SCRIPTS + "/intake.py")
        intake = importlib.util.module_from_spec(spec)
        with unittest.mock.patch.object(sys, "path", [SCRIPTS] + sys.path):
            spec.loader.exec_module(intake)
        intake.os = types.SimpleNamespace(**{**vars(os), "path": types.SimpleNamespace(**{**vars(os.path), "normpath": ntpath.normpath})})  # only what this program sees, posixpath stays whole
        for name, part, wanted in (("a.xlsx", "xl/workbook.xml", ("worksheet", "xl/worksheets/sheet1.xml")), ("a.pptx", "ppt/slides/slide2.xml", ("notesSlide", "ppt/notesSlides/notesSlide1.xml"))):
            self.assertEqual(intake.Package(self.t + "/" + name).links(part)["rId1"], wanted)

    def test_windows_names_the_folder_with_slashes_too(self):
        """Claude copies the command with this folder, and Git Bash drops every backslash."""
        spec = importlib.util.spec_from_file_location("intake_on_windows", SCRIPTS + "/intake.py")
        intake = importlib.util.module_from_spec(spec)
        with unittest.mock.patch.object(sys, "path", [SCRIPTS] + sys.path):
            spec.loader.exec_module(intake)
        os.makedirs(self.t + "/new")
        if os.name != "nt":  # its separator is played here
            intake.os = types.SimpleNamespace(**{**vars(os), "sep": "\\"})
        said = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        with unittest.mock.patch.object(sys, "argv", ["intake.py", self.file("sheet.txt", SHEET)]), unittest.mock.patch.object(sys, "stdout", said), \
                unittest.mock.patch.object(tempfile, "mkdtemp", lambda **_: self.t + "\\new"):
            self.assertEqual(intake.main(), 0)
            said.flush()
        out = said.buffer.getvalue().decode("utf-8")
        self.assertIn("check.py %s/new/inventory.json --parts" % self.t.replace(os.sep, "/"), out)
        self.assertTrue(os.path.isfile(self.t + "/new/inventory.json"))

    def test_csv(self):
        with open(self.t + "/a.csv", "wb") as f:
            f.write("Ort;Betrag\nKöln;1.234,50\nUlm;7,00\n".encode("cp1252"))
        out, text, _ = self.intake(self.t + "/a.csv")
        self.assertIn("Köln", text)
        self.assertIn("2 data rows", out)
        self.assertIn("';'", out)

    def test_folder_with_unknown_and_broken_files(self):
        self.file("Seite 2.txt", "Aufgabe 2\na) x\n"), self.file("Seite 10.txt", "Aufgabe 10\na) x\n"), self.file("x.bin", "?"), self.file("kaputt.docx", "kein zip")
        out, text, inv = self.intake(self.t)
        self.assertEqual([p["id"] for p in inv["parts"]], ["2a", "10a"])
        self.assertIn("x.bin", out)
        self.assertRegex(out, "NOT READ.*kaputt.docx")

    def test_missing_file_is_one_line(self):
        code, out = self.run_script("intake.py", self.t + "/fehlt.pdf", "--out", self.t + "/out")
        self.assertEqual((code, len(out.strip().splitlines())), (2, 1))

    def test_huge_zip_entry_is_refused(self):
        with zipfile.ZipFile(self.t + "/a.docx", "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("word/document.xml", "<x>" + " " * 120_000_000 + "</x>")
        self.assertRegex(self.intake(self.t + "/a.docx")[0], "NOT READ.*a.docx")

    def test_xml_entities_are_refused_in_any_encoding(self):
        xml = '<?xml version="1.0" encoding="%s"?><!DOCTYPE x [<!ENTITY a "AAAA"><!ENTITY b "&a;&a;&a;">]><x>&b;</x>'
        for encoding in ("UTF-8", "UTF-16"):
            pack(self.t + "/a.docx", {"word/document.xml": (xml % encoding).encode(encoding)})
            self.assertRegex(self.intake(self.t + "/a.docx")[0], "NOT READ.*a.docx.*document type", encoding)

    def test_total_size_of_a_package_is_limited(self):
        with zipfile.ZipFile(self.t + "/a.docx", "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("word/document.xml", "<w:document %s/>" % W)
            for i in range(60):
                z.writestr("word/media/image%d.png" % i, b"\0" * 5_000_000)
        out, _, inv = self.intake(self.t + "/a.docx")
        self.assertLessEqual(len(inv["images"]), 40)
        self.assertLess(sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(self.t) for f in fs if r != self.t), 210_000_000)
        self.assertIn("more pictures", out)

    def test_long_cells_are_cut(self):
        pack(self.t + "/a.xlsx", {"xl/workbook.xml": '<workbook %s><sheets><sheet name="D" sheetId="1" r:id="rId1"/></sheets></workbook>' % S, "xl/_rels/workbook.xml.rels": '<Relationships><Relationship Id="rId1" Type="%s/worksheet" Target="worksheets/sheet1.xml"/></Relationships>' % REL,
                                  "xl/worksheets/sheet1.xml": "<worksheet %s><sheetData>%s</sheetData></worksheet>" % (S, "".join('<row r="%d"><c r="A%d" t="inlineStr"><is><t>%s</t></is></c></row>' % (i, i, "x" * 30000) for i in range(1, 100)))})
        self.assertLess(len(self.intake(self.t + "/a.xlsx")[1]), 400_000)

    def test_long_cell_references_are_cut(self):
        pack(self.t + "/a.xlsx", {"xl/workbook.xml": '<workbook %s><sheets><sheet name="D" sheetId="1" r:id="rId1"/></sheets></workbook>' % S, "xl/_rels/workbook.xml.rels": '<Relationships><Relationship Id="rId1" Type="%s/worksheet" Target="worksheets/sheet1.xml"/></Relationships>' % REL,
                                  "xl/worksheets/sheet1.xml": "<worksheet %s><sheetData><row r='1'>%s</row></sheetData></worksheet>" % (S, ('<c r="%s"><v>1</v></c>' % ("A" * 20000)) * 500 + '<c r="B1" t="e"><v>%s</v></c>' % ("#" * 900_000))})
        out, text, _ = self.intake(self.t + "/a.xlsx")
        self.assertLess(len(text) + len(out), 50_000)

    def test_shared_long_text_does_not_fill_the_memory(self):
        cells = "".join('<c r="A1" t="s"><v>0</v></c>' for _ in range(200_000))  # 200,000 times the same 5 MB text
        pack(self.t + "/a.xlsx", {"xl/workbook.xml": '<workbook %s><sheets><sheet name="D" sheetId="1" r:id="rId1"/></sheets></workbook>' % S, "xl/_rels/workbook.xml.rels": '<Relationships><Relationship Id="rId1" Type="%s/worksheet" Target="worksheets/sheet1.xml"/></Relationships>' % REL,
                                  "xl/sharedStrings.xml": "<sst %s><si><t>%s</t></si></sst>" % (S, "x" * 5_000_000), "xl/worksheets/sheet1.xml": "<worksheet %s><sheetData><row r='1'>%s</row></sheetData></worksheet>" % (S, cells)})
        code = "import runpy, sys; sys.argv = sys.argv[1:]\ntry: runpy.run_path(sys.argv[0], run_name='__main__')\nexcept SystemExit: pass\nif sys.platform == 'win32': print('PEAK 0')  # nobody measures it there, but it has to get through\nelse:\n import resource\n print('PEAK', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // (1 if sys.platform != 'darwin' else 1024))"
        r = subprocess.run([sys.executable, "-c", code, SCRIPTS + "/intake.py", self.t + "/a.xlsx", "--out", self.t + "/o"], capture_output=True, encoding="utf-8", timeout=60)
        self.assertLess(int(r.stdout.split("PEAK")[1]), 600_000, "KB")

    def test_old_formats_are_checked_and_load_nothing(self):
        self.file("a.doc", "<html><img src='http://127.0.0.1:9/x'>Aufgabe</html>"), self.file("b.rtf", "{\\rtf1 Aufgabe 1: Rechnen\\par}")
        out, text, _ = self.intake(self.t + "/a.doc", self.t + "/b.rtf")
        self.assertRegex(out, "NOT READ.*a.doc")
        with open(SCRIPTS + "/intake.py", encoding="utf-8") as f:
            self.assertIn('"-noload"', f.read())

    def test_output_folder_must_be_new_and_harmless(self):
        sheet = self.file("a.txt", SHEET)
        os.makedirs(self.t + "/full"), os.makedirs(self.t + "/.claude/x"), os.symlink(self.t + "/.claude/x", self.t + "/link")
        with open(self.t + "/full/text.md", "w") as f:
            f.write("important")
        for target in ("/full", "/.claude/new", "/link", "/link/new"):
            code, out = self.run_script("intake.py", sheet, "--out", self.t + target)
            self.assertEqual((code, len(out.strip().splitlines())), (2, 1), target)
        self.assertEqual(self.run_script("intake.py", sheet, "--out", os.path.expanduser("~/solve-test-outside"))[0], 2)
        self.assertFalse(os.path.exists(os.path.expanduser("~/solve-test-outside")))
        with open(self.t + "/full/text.md") as f:
            self.assertEqual(f.read(), "important")

    def test_hidden_configuration_is_not_read(self):
        os.makedirs(self.t + "/.secret")
        with open(self.t + "/.secret/key.json", "w") as f:
            f.write("{}")
        self.assertEqual(self.run_script("intake.py", self.t + "/.secret/key.json", "--out", self.t + "/o")[0], 2)
        os.makedirs(self.t + "/sheets"), os.makedirs(self.t + "/other")
        with open(self.t + "/other/private.txt", "w") as f:
            f.write("not for you")
        os.symlink(self.t + "/.secret/key.json", self.t + "/sheets/a.json"), os.symlink(self.t + "/other/private.txt", self.t + "/sheets/b.txt")
        with open(self.t + "/sheets/c.txt", "w") as f:
            f.write("Aufgabe 1")
        out, text, inv = self.intake(self.t + "/sheets")
        self.assertEqual(inv["files"], ["c.txt"])
        self.assertNotIn("not for you", text)
        self.assertRegex(out, "NOT READ.*b.txt.*link")
        os.makedirs(self.t + "/sheets/.hidden")
        with open(self.t + "/sheets/.hidden/d.txt", "w") as f:
            f.write("not for you")
        os.symlink(self.t + "/sheets/.hidden/d.txt", self.t + "/sheets/d.txt")
        self.assertNotIn("not for you", self.intake(self.t + "/sheets")[1])
        code, out = self.run_script("intake.py", self.t + "/sheets/b.txt", "--out", self.t + "/p")
        self.assertEqual((code, "link" in out), (2, True))

    @unittest.skipUnless(shutil.which("pdftoppm"), "needs poppler")
    def test_scanned_pdf_gets_page_images(self):
        out, _, inv = self.intake(EXAMS + "/k5/scan0001.pdf")
        self.assertEqual(len([i for i in inv["images"] if "page" in i]), 2)
        self.assertTrue(all(os.path.isfile(i) for i in inv["images"]))

    def test_without_any_helper_programs(self):
        out, _, inv = self.intake(EXAMS + "/k4/IMG-20250217-WA0011.jpg", EXAMS + "/k5/scan0001.pdf", path="")
        self.assertEqual([os.path.basename(i) for i in inv["images"]], ["IMG-20250217-WA0011.jpg"])
        self.assertIn("Read tool", out)

    @unittest.skipUnless(sys.platform == "darwin" and shutil.which("swiftc") and shutil.which("pdftoppm"), "needs macOS and poppler")
    def test_every_part_of_all_eight_exams_is_found(self):
        import concurrent.futures
        def one(k):
            with open("%s/../reference/k%d.json" % (EXAMS, k), encoding="utf-8") as f:
                wanted = [t["marke"] for t in json.load(f)["teile"]]
            folder = "%s/k%d" % (self.t, k)
            subprocess.run([sys.executable, SCRIPTS + "/intake.py", "%s/k%d" % (EXAMS, k), "--out", folder], check=True, capture_output=True, timeout=170)
            with open(folder + "/inventory.json", encoding="utf-8") as f:
                return wanted, [p["id"] for p in json.load(f)["parts"]]
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            for k, (wanted, found) in enumerate(pool.map(one, range(1, 9)), 1):
                with self.subTest(exam=k):
                    self.assertEqual(found, wanted) if k == 3 else self.read_by_apple(found, wanted)  # k3 has real text

    def read_by_apple(self, found, wanted):
        """Photos and scans. Not every macOS reads the same: 27, where this was built, finds every part, 26 on GitHub loses a) to c) of one task
        and an e) in another exam. No task may be missing. The list is a draft anyway, the skill tells Claude to look at every image itself."""
        if platform.mac_ver()[0].split(".")[0] == "27":
            return self.assertEqual(found, wanted)
        self.assertEqual({p[0] for p in found}, {p[0] for p in wanted})
        self.assertLessEqual(len(set(wanted) - set(found)), 3, found)

    @unittest.skipUnless(sys.platform == "darwin" and shutil.which("swiftc"), "needs macOS with the command line tools")
    def test_photo_is_straightened_and_read(self):
        out, text, inv = self.intake(*(EXAMS + "/k4/IMG-20250217-WA00%d.jpg" % i for i in (11, 12, 13)))
        self.read_by_apple([p["id"] for p in inv["parts"]], ["1a", "1b", "1c", "2a", "2b", "2c", "3a", "3b", "3c", "4a", "4b"])
        self.assertIn("LOOK AT every one of these images", out)
        self.assertIn("Restwert von C", out)  # the handwritten correction is pointed out
        self.assertEqual(len(inv["images"]), 3)


class Windows(Base):
    """Windows prints and reads in its own code page unless told otherwise. These tests pretend to be there."""

    def run_script(self, name, *args, path=None):
        env = {**{k: v for k, v in os.environ.items() if k != "PYTHONUTF8"}, "PYTHONIOENCODING": "cp1252", "LC_ALL": "de_DE.ISO8859-1", **({"PATH": path} if path is not None else {})}
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, name), *args], capture_output=True, env=env, timeout=170)
        out = (r.stdout + r.stderr).decode("utf-8", "replace")
        self.assertNotIn("Traceback", out, out[-500:])
        self.assertNotIn("\ufffd", out, "not written in UTF-8")
        return r.returncode, out

    def test_signs_of_a_maths_sheet_do_not_stop_it(self):
        out, text, _ = self.intake(self.file("Blatt √2.txt", "Aufgabe 1\nZeige √16 ≥ 4.\n"), self.file("Größe ≥3.pdf", "damaged"))
        self.assertIn("√16 ≥ 4", text)
        self.assertIn("Größe ≥3.pdf", out)
        self.assertIn("≥", self.run_script("intake.py", self.t + "/≥.txt")[1])

    def test_a_check_may_contain_signs(self):
        inventory, solution = self.file("inventory.json", '{"parts": [{"id": "1", "points": null, "where": ""}]}'), self.file("solution.md", "## Aufgabe 1\n√16 = 4\n")
        claims = self.file("claims.json", json.dumps([{"part": "1", "value": "≥ 5", "expr": "2+2"}]))
        self.assertIn("≥ 5", self.run_script("check.py", inventory, solution, "--claims", claims)[1])

    @unittest.skipIf(os.name == "nt", "the helpers here are shell scripts")
    def test_the_pdftotext_of_git_for_windows_is_asked_for_utf8(self):
        """It comes from another project than poppler and writes Latin-1 by itself."""
        for name, does in (("pdfinfo", "echo 'Pages: 1'"), ("pdftoppm", "exit 0"), ("pdfimages", "exit 0"),
                           ("pdftotext", """case "$*" in *UTF-8*) printf 'Aufgabe 1\\nGr\\303\\266\\303\\237e\\n\\f';; *) printf 'Aufgabe 1\\nGr\\366\\337e\\n\\f';; esac""")):
            os.chmod(self.file(name, "#!/bin/sh\n%s\n" % does), 0o755)
        self.assertIn("Größe", self.intake(self.file("a.pdf", "%PDF"), path=self.t + ":/usr/bin:/bin")[1])


class Commands(unittest.TestCase):
    """What the skills tell Claude to run has to exist and to be allowed, also where it belongs to the other skill."""

    def skill(self, name):
        with open("%s/../skills/%s/SKILL.md" % (HERE, name), encoding="utf-8") as f:
            head, text = f.read().split("\n---", 1)
        return head, text, re.findall(r"Bash\(python3 \$\{CLAUDE_SKILL_DIR\}/(\S+?\.py)(?: (\w+))? \*\)", head)

    def test_every_allowed_command_exists(self):
        for name in ("solve", "teach"):
            head, text, found = self.skill(name)
            self.assertEqual(len(found), head.count("Bash("), name)
            for script, command in found:
                r = subprocess.run([sys.executable, "%s/../skills/%s/%s" % (HERE, name, script), *([command] if command else []), "--help"], capture_output=True, encoding="utf-8")
                self.assertEqual(r.returncode, 0, (name, script, command, r.stderr))
                self.assertIn("`python3 ${CLAUDE_SKILL_DIR}/%s`" % script, text)  # written in another way it would not be allowed

    def test_a_checked_solution_goes_into_the_memory(self):
        """A reader had two mistakes found in a past paper. The next day both topics counted as new."""
        _, text, found = self.skill("solve")
        self.assertIn(("../teach/scripts/progress.py", "checked"), found)
        command = re.search(r"`MEMORY (checked .+?)`", text)[1]
        self.assertNotIn('"', command)  # in double quotes the shell runs what stands in backticks
        with tempfile.TemporaryDirectory() as t:
            r = subprocess.run([sys.executable, HERE + "/../skills/teach/scripts/progress.py", *shlex.split(command)], capture_output=True, encoding="utf-8", env={**os.environ, "STUDY_PROGRESS": t + "/study-progress.json", "STUDY_TODAY": "2026-12-26"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout, "wrong, back on 2026-12-27")


class Copies(unittest.TestCase):
    def test_german_system_ships_the_same_scripts(self):
        for name in ("intake.py", "check.py", "vision.swift"):
            with open(os.path.join(SCRIPTS, name), "rb") as f, open(os.path.join(HERE, "../../../claude/skills/aufgaben-loesen/scripts", name), "rb") as g:
                self.assertEqual(f.read(), g.read(), name)


class Check(Base):
    def test_a_second_sheet_is_never_reported_as_complete(self):
        self.intake(self.file("sheet1.txt", "Aufgabe 1\na) x\nb) y\n"), self.file("sheet2.txt", "Aufgabe 1\na) v\nb) w\n"))
        inventory = next(os.path.join(self.t, n, "inventory.json") for n in os.listdir(self.t) if n.startswith("out"))
        solution = self.file("solution.md", "## 1a\nErgebnis 5\n## 1b\nErgebnis 56\n")
        code, out = self.run_script("check.py", inventory, solution)
        self.assertEqual(code, 1, out)
        self.assertIn("task 1 starts again in sheet2.txt", out)
        self.assertIn("NOT FINISHED", out)
        code, out = self.run_script("check.py", inventory, solution, "--parts", "1a", "1b")  # looked at it, one sheet after all
        self.assertEqual((code, out.splitlines()[-1]), (0, "COMPLETE"), out)

    def setUp(self):
        super().setUp()
        self.inv = self.file("inventory.json", json.dumps({"parts": [{"id": "1a", "points": 5}, {"id": "1b", "points": 7}, {"id": "2.1", "points": None}], "points_total": 12}))

    def check(self, solution, *more):
        return self.run_script("check.py", self.inv, self.file("solution.md", solution), *more)

    def test_complete(self):
        for text in ("## 1a\nRate 1.763,25 €\n## 1b\nweil\n## 2.1\nBIP", "# Aufgabe 1\n**a)** Rate 5\n\nb) weil\n# Aufgabe 2\n### 2.1 BIP\nText", "## Aufgabe 1 a)\n5\n## Aufgabe 1b: Titel\nweil\n2.1: ja", "| Teil | Ergebnis |\n|---|---|\n| 1a | 5 |\n| 1b | weil |\n| 2.1 | ja |"):
            code, out = self.check(text)
            self.assertEqual(code, 0, out)
            self.assertIn("3 of 3", out)

    def test_missing_empty_and_placeholder(self):
        code, out = self.check("## 1a\nTODO\n## 1b\n\n## 3\nmehr")
        self.assertEqual(code, 1)
        self.assertRegex(out, "1a.*placeholder")
        self.assertRegex(out, "1b.*empty")
        self.assertRegex(out, "2.1.*missing")

    def test_open_part_needs_a_reason(self):
        self.assertEqual(self.check("## 1a\n5\n## 1b\nOPEN: Anlage 2 fehlt, Rechenweg: …\n## 2.1\nja")[0], 0)
        self.assertIn("1b", self.check("## 1a\n5\n## 1b\nOPEN: Anlage 2 fehlt\n## 2.1\nja")[1])
        self.assertEqual(self.check("## 1a\n5\n## 1b\nOPEN:\n## 2.1\nja")[0], 1)

    def test_numbers_are_recalculated_and_must_be_in_the_text(self):
        ok = "## 1a\nRate 1.763,25 €\n## 1b\n12 %\n## 2.1\nja"
        claim = lambda **c: json.dumps([{"part": "1a", **c}])
        rate = "240000*(0.039/12)/(1-(1+0.039/12)**-180)"
        for claims, code, word in ((claim(value="1763.25", expr=rate), 0, "1 number"), (claim(value="1763,25", expr=rate), 0, "1 number"), (claim(value="1763.35", expr=rate), 1, "1763.24"), (claim(value="99", expr="100-1"), 1, "not stated"),
                                   (claim(value="1763.25", expr="__import__('os').system('true')"), 1, "not allowed"), (claim(value="1763.25", expr="9**9**9**9"), 1, "not allowed"), (claim(value="1763.25", expr="1/0"), 1, "1a")):
            got, out = self.check(ok, "--claims", self.file("claims.json", claims))
            self.assertEqual(got, code, out)
            self.assertIn(word, out)

    def test_correction_must_be_used(self):
        self.assertEqual(self.run_script("check.py", self.inv, "--correction", "1a", "3,9")[0], 0)
        code, out = self.check("## 1a\nmit 3,6 %: 5\n## 1b\n3,9\n## 2.1\nja")
        self.assertEqual(code, 1)
        self.assertRegex(out, "1a.*3,9")
        self.assertEqual(self.check("## 1a\nmit i = 0.039 (3.9 %): 5\n## 1b\nx\n## 2.1\nja")[0], 0)

    def test_parts_can_be_corrected(self):
        code, out = self.run_script("check.py", self.inv, "--parts", "1a=5", "1b=7", "2=3")
        self.assertEqual(code, 0)
        self.assertEqual(self.check("## 1a\n5\n## 1b\nx\n## 2\nja")[0], 0)

    def test_only_an_inventory_can_be_changed(self):
        for name, text in (("package.json", '{"parts": []}'), ("inventory.json", '{"name": "x"}')):
            path = self.file(name, text)
            self.assertEqual(self.run_script("check.py", path, "--parts", "1a=5")[0], 2, name)
            with open(path) as f:
                self.assertEqual(f.read(), text)

    def test_empty_inventory_is_not_success(self):
        self.inv = self.file("inventory.json", json.dumps({"parts": []}))
        code, out = self.check("## 1a\n5")
        self.assertEqual(code, 1)
        self.assertIn("--parts", out)


if __name__ == "__main__":
    unittest.main()
