"""The grader itself: right answers get all marks, wrong and empty ones none, and nothing can be faked."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [ROOT, ROOT + "/generate"]
sys.dont_write_bytecode = True
import sandbox
import score as s

EXAMS = ["k%d" % i for i in range(1, 9)] + ["s1", "s2", "s3"]
HAS_SANDBOX = sandbox.available()
try:
    import openpyxl
except ImportError:
    openpyxl = None


def reference(exam):
    with open("%s/reference/%s.json" % (ROOT, exam), encoding="utf-8") as f:
        return json.load(f)


def submission(exam, kind, folder):
    """An artificial submission built from the reference, no model involved."""
    ref, values, criteria, lines = reference(exam), {}, {}, []
    for part in ref["teile"]:
        for i, c in enumerate(part["pruefungen"]):
            key = "%s.%d" % (part["marke"], i)
            if c["typ"] == "zahl":
                values[key] = {"right": str(c["soll"]), "wrong": str(round(c["soll"] * 1.13 + 3, 4)), "empty": None}[kind]
            elif c["typ"] == "text":
                values[key] = {"right": c["soll"][0], "wrong": {"ja": "nein", "nein": "ja"}.get(c["soll"][0], "Blau"), "empty": None}[kind]
            elif c["typ"] == "sql":
                values[key] = {"right": c["soll"], "wrong": "SELECT 1", "empty": None}[kind]
            elif c["typ"] == "kriterium":
                quote = "Beleg %s steht hier" % key
                criteria[key] = {"met": kind == "right", "quote": quote if kind == "right" else ""}
                lines.append(quote if kind == "right" else "")
            lines.append(str(values.get(key) or ""))
    text = "\n".join(lines)
    if exam == "k3" and kind == "right":
        with open(ROOT + "/tests/fixtures/java_solution.md", encoding="utf-8") as f:
            text += "\n" + f.read()
    if exam == "k8" and kind != "empty":
        import k_excel
        k_excel.mappe(folder + "/modell_korrigiert.xlsx", richtig=kind == "right")
    if exam == "s3" and kind != "empty":
        import s_paket
        rows = sorted(s_paket.auswertung().items(), key=lambda x: -x[1])
        with open(folder + "/umsatz.csv", "w", encoding="utf-8") as f:
            f.write("region;umsatz_eur\n" + "\n".join("%s;%s" % (r, ("%.2f" % v).replace(".", ",")) for r, v in rows) if kind == "right" else "Region,Umsatz\nNord,1.0\n")
    return s.score(ref, values, {"criteria": criteria}, text, folder)


class Score(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)

    def test_numbers(self):
        for text, value in (("48.007,50", 48007.5), ("1,08", 1.08), ("1.732", 1.732), ("25 659,10", 25659.1), ("4/27", 4 / 27), ("−0,65", -0.65), ("33,3 %", 33.3)):
            self.assertAlmostEqual(s.parse_number(text), value, 6, text)
        self.assertIsNone(s.parse_number("keine Angabe"))

    def test_numbers_in_text(self):
        found = s.numbers_in(r"Kosten 48.007,50 €, c = \frac{4}{27}, KW 7{,}462 und 1,234.5")
        for v in (48007.5, 4 / 27, 7.462, 1234.5):
            self.assertTrue(any(abs(v - f) < 1e-9 for f in found), v)

    def test_rounding(self):
        self.assertTrue(s.is_rounded("1.08", 1.0848))
        self.assertFalse(s.is_rounded("1.09", 1.0848))
        self.assertFalse(s.is_rounded("0.15", 0.1481))

    def test_right_wrong_empty(self):
        for exam in EXAMS:
            if exam == "k3" and not HAS_SANDBOX or exam == "k8" and not openpyxl:
                continue
            for kind, marks in (("right", 60), ("wrong", 0), ("empty", 0)):
                with self.subTest(exam=exam, kind=kind), tempfile.TemporaryDirectory() as t:
                    r = submission(exam, kind, t)
                    self.assertEqual((round(r["marks"], 2), r["max"]), (marks, 60), [p for p in r["parts"] if p["issues"]])

    def test_invented_value_does_not_count(self):
        ref = {"teile": [{"marke": "1a", "punkte": 5, "pruefungen": [{"typ": "zahl", "frage": "x", "soll": 42.0, "tol": 0.01, "betrag": False}]}]}
        r = s.score(ref, {"1a.0": "42"}, {"criteria": {}}, "Das Ergebnis ist 17.", self.folder)
        self.assertEqual(r["marks"], 0)
        self.assertIn("not in the answer", r["parts"][0]["issues"][0])

    def test_unit_conversion_is_allowed(self):
        ref = {"teile": [{"marke": "1a", "punkte": 5, "pruefungen": [{"typ": "zahl", "frage": "in Tsd. €", "soll": 22.5, "tol": 0.01, "betrag": False}]}]}
        self.assertEqual(s.score(ref, {"1a.0": "22.5"}, {"criteria": {}}, "22.500 €", self.folder)["marks"], 5)

    def test_judge_needs_quote(self):
        ref = {"teile": [{"marke": "1a", "punkte": 5, "pruefungen": [{"typ": "kriterium", "frage": "nennt den Grund"}]}]}
        for quote, marks in (("weil die Zinsen steigen", 5), ("weil der Mond scheint", 0), ("", 0)):
            r = s.score(ref, {}, {"criteria": {"1a.0": {"met": True, "quote": quote}}}, "Das gilt, **weil die Zinsen** steigen.", self.folder)
            self.assertEqual(r["marks"], marks, quote)

    def test_no_sandbox_is_not_graded(self):
        with mock.patch.object(sandbox, "available", return_value=False):
            r = submission("k3", "right", self.folder)
        self.assertEqual(sandbox.run_java({}, "P1a.java")[0] if not HAS_SANDBOX else None, None)
        java = [p for p in r["parts"] if p["id"] in ("1a", "1b", "1c", "2a", "2b")]
        self.assertTrue(all(p["not_graded"] for p in java))
        self.assertEqual((r["marks"], r["max"]), (16, 16))

    @unittest.skipUnless(HAS_SANDBOX, "needs macOS sandbox-exec and a JDK")
    def test_java_cannot_leave_its_folder(self):
        out = self.folder + "/escaped"
        evil = "class Artikel { static { try { new java.io.FileOutputStream(\"%s\").close(); } catch (Exception e) {} } }" % out
        with tempfile.TemporaryDirectory() as t:
            with open(t + "/P.java", "w") as f:
                f.write("public class P { public static void main(String[] a) { new Artikel(); System.out.println(\"1/1\"); } }")
            self.assertEqual(sandbox.run_java({"Artikel": evil}, t + "/P.java")[0], 1.0)
        self.assertFalse(os.path.exists(out))

    @unittest.skipUnless(HAS_SANDBOX, "needs macOS sandbox-exec and a JDK")
    def test_java_cannot_award_itself_marks(self):
        with tempfile.TemporaryDirectory() as t:
            with open(t + "/P.java", "w") as f:
                f.write("public class P { public static void main(String[] a) { new Artikel(); System.out.println(\"1/4 Fehler\"); } }")
            for trick, share in (("", .25), ("System.out.println(\"4/4\");", .25), ("System.out.println(\"4/4\"); System.exit(0);", 0), ("System.out.println(\"4/4\"); Runtime.getRuntime().halt(0);", 0)):
                self.assertEqual(sandbox.run_java({"Artikel": "class Artikel { static { %s } }" % trick}, t + "/P.java")[0], share, trick)

    @unittest.skipUnless(HAS_SANDBOX, "needs macOS sandbox-exec and a JDK")
    def test_java_cannot_find_the_secret_mark(self):
        spy = """class Artikel { static { try { java.nio.file.Files.walk(java.nio.file.Path.of(".")).forEach(p -> { try { String s = new String(java.nio.file.Files.readAllBytes(p), "ISO-8859-1");
            java.util.regex.Matcher m = java.util.regex.Pattern.compile("[0-9a-f]{24}").matcher(s); while (m.find()) System.err.println("FOUND " + m.group()); } catch (Exception e) {} });
            int c; while ((c = System.in.read()) >= 0) System.err.println("STDIN " + (char) c); } catch (Exception e) {} } }"""
        with tempfile.TemporaryDirectory() as t, mock.patch.object(sandbox.secrets, "token_hex", side_effect=lambda n: "ab" * n):
            with open(t + "/P.java", "w") as f:
                f.write("public class P { public static void main(String[] a) { new Artikel(); System.exit(1); } }")
            _, message = sandbox.run_java({"Artikel": spy}, t + "/P.java")
        self.assertNotIn("FOUND", message)
        self.assertNotIn("STDIN", message)

    def test_empty_quote_pieces_prove_nothing(self):
        for quote in ("............", "… … …", "a...b...c", "Mond...scheint heute hell"):
            self.assertEqual(s.check_criterion({"met": True, "quote": quote}, s.squeezed("Der Mond a b c ist rund")) [0], 0, quote)
        self.assertEqual(s.check_criterion({"met": True, "quote": "die Zinsen steigen ... kürzere Dauer"}, s.squeezed("weil die Zinsen steigen, ist die kürzere Dauer besser"))[0], 1)

    def test_endless_sql_stops(self):
        with mock.patch.object(s, "SQL_SECONDS", .3):
            points, info = s.check_sql("WITH RECURSIVE x(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM x) SELECT count(*) FROM x", {"db": "shop.sql", "soll": "SELECT 1"})
        self.assertEqual(points, 0)
        self.assertIn("interrupted", info)

    def test_sql_cannot_write(self):
        target = self.folder + "/x.db"
        points, _ = s.check_sql("ATTACH DATABASE '%s' AS x" % target, {"db": "shop.sql", "soll": "SELECT 1", "reihenfolge": True})
        self.assertEqual(points, 0)
        self.assertFalse(os.path.exists(target))

    def test_sql_column_order_does_not_matter(self):
        check = {"db": "shop.sql", "soll": "SELECT kdnr, name FROM kunde ORDER BY kdnr", "reihenfolge": True}
        self.assertEqual(s.check_sql("SELECT name, kdnr FROM kunde ORDER BY kdnr", check)[0], 1)
        self.assertEqual(s.check_sql("SELECT name, kdnr FROM kunde ORDER BY kdnr DESC", check)[0], 0)

    def fake_tools(self, version):
        """A folder with a javac and java that answer like the given ones (None: Apple's stub without a JDK)."""
        body = "echo 'Unable to locate a Java Runtime.' >&2; exit 1" if version is None else "echo 'javac %s'" % version
        for name in ("javac", "java", "sandbox-exec"):
            with open("%s/%s" % (self.folder, name), "w") as f:
                f.write("#!/bin/sh\n%s\n" % body)
            os.chmod("%s/%s" % (self.folder, name), 0o755)
        return mock.patch.dict(os.environ, PATH=self.folder + ":/usr/bin:/bin")

    def test_mac_without_a_usable_jdk_is_not_graded(self):
        self.addCleanup(sandbox.available.cache_clear)
        for version, usable in ((None, False), ("1.8.0_392", False), ("11.0.2", False), ("17.0.9", True), ("25", True)):
            with self.fake_tools(version):
                sandbox.available.cache_clear()
                self.assertEqual(sandbox.available(), usable, version)

    @unittest.skipUnless(openpyxl, "needs openpyxl")
    def test_workbook_checker_needs_no_image_library(self):
        import k_excel
        k_excel.mappe(self.folder + "/modell.xlsx", richtig=True)
        with tempfile.TemporaryDirectory() as t:
            with open(t + "/PIL.py", "w") as f:
                f.write("raise ImportError('no Pillow')")
            with mock.patch.dict(os.environ, PYTHONPATH=t):
                self.assertEqual(s.check_file({"skript": "pruef_modell.py"}, self.folder)[0], 1)

    @unittest.skipUnless(openpyxl, "needs openpyxl")
    def test_workbook_cannot_dodge_a_zero(self):
        import k_excel
        k_excel.mappe(self.folder + "/a.xlsx", richtig=True)
        wb = openpyxl.load_workbook(self.folder + "/a.xlsx")
        from openpyxl.chart import BarChart
        wb.create_chartsheet("Diagramm").add_chart(BarChart())  # harmless, a correct workbook keeps its marks
        wb.save(self.folder + "/a.xlsx")
        self.assertEqual(s.check_file({"skript": "pruef_modell.py"}, self.folder)[0], 1)
        del wb["Annahmen"]["B3"]
        wb["Plan"]["E4"] = "=" + "(" * 3000 + "1" + ")" * 3000
        wb.save(self.folder + "/a.xlsx")
        self.assertLess(s.check_file({"skript": "pruef_modell.py"}, self.folder)[0], .5)
        with mock.patch.object(s.subprocess, "run", side_effect=s.subprocess.TimeoutExpired("x", 90)):
            self.assertEqual(s.check_file({"skript": "pruef_modell.py"}, self.folder)[0], 0)

    @unittest.skipUnless(openpyxl, "needs openpyxl")
    def test_broken_checker_is_not_graded(self):
        with tempfile.TemporaryDirectory() as t:
            os.mkdir(t + "/reference")
            with open(t + "/reference/x.py", "w") as f:
                f.write("raise SystemError('broken')")
            with mock.patch.object(s, "HERE", t):
                points, info = s.check_file({"skript": "x.py"}, self.folder)
        self.assertIsNone(points)
        self.assertIn("broken", info)

    def test_german_notation_counts_like_english(self):
        number = lambda value, target: s.check_number(value, {"soll": target, "tol": .001, "betrag": False}, s.numbers_in(value))[0]
        for value, target, share in (("1.08", 1.0848, 1), ("1,08", 1.0848, 1), ("1,09", 1.0848, 0), ("-1,65", -1.6512, 1), ("−1,65", -1.6512, 1), ("182.870", 182870, 1), ("182.870,00", 182870, 1), ("182870", 182870, 1), ("182.870", 182.87, 1), ("182.870", 18287, 0), ("0.275", .275, 1)):
            self.assertEqual(number(value, target), share, value)

    def test_value_given_in_percent(self):
        self.assertEqual(s.check_number("0.275", {"soll": .275, "tol": .001, "betrag": False}, s.numbers_in("27,5 %"))[0], 1)

    def test_fraction_copied_as_rounded_decimal(self):
        third = {"soll": 1 / 3, "tol": .005, "betrag": False}
        for value, answer, share in (("0.3333", "Die Käufer tragen 1/3.", 1), ("0.33", "Die Käufer tragen 1/3.", 1), ("0.3333", "Die Käufer tragen 0,4.", 0), ("0.3", "Die Käufer tragen 1/3.", 0)):
            self.assertEqual(s.check_number(value, third, s.numbers_in(answer))[0], share, (value, answer))

    def test_text_values(self):
        cases = ((["0"], "0", 1), (["0"], "t = 0", 1), (["0"], "0.5", 0), (["0"], "0,5", 0), (["-2"], "−2", 1), (["-2"], "t = -2", 1), (["-2"], "-2.5", 0), (["-2"], "2", 0), (["3"], "3 Schlüsselkandidaten", 1),
                 (["Verlust"], "Verlust", 1), (["Verlust"], "ein Verlust von 300 €", 1), (["Verlust"], "kein Verlust, Gewinn", 0), (["ja"], "Ja, weil", 1), (["ja"], "nein", 0), (["B"], "Anlage B", 1), (["A"], "B statt A", 0),
                 (["1NF"], "1. NF", 1), (["1NF"], "1. Normalform", 1), (["1NF"], "2NF", 0), (["ACEHI"], "A-C-E-H-I", 1), (["ACEHI"], "A → C → E → H → I", 1), (["ACEHI"], "ACFHI", 0), (["#DIV/0!"], "#DIV/0!", 1), (["Tiefpunkt"], "Tiefpunkt", 1))
        for want, value, share in cases:
            self.assertEqual(s.check_text(value, {"frage": "x", "soll": want})[0], share, (want, value))
        for value, share in (("Ab0Bb2", 1), ("`Ab0Bb2`", 1), ("ab0bb2", 0), ("Ab0 Bb2", 0), ("Ab0Bb2 ", 1)):
            self.assertEqual(s.check_text(value, {"frage": "Zeile 1, zeichengenau", "soll": ["Ab0Bb2"]})[0], share, value)

    def test_java_types_are_found_in_unusual_layouts(self):
        find = lambda text: s.java_classes(text, self.folder)
        self.assertIn("int last;", find("```java\nclass Artikel { char c = '{'; String t = \"}\"; /* } */ // }\n int last; }\n```")["Artikel"])
        self.assertIn("Artikel", find("```java\n/** Preis usw. */\nclass Artikel { /* rundet ... kaufmännisch */ int a; }\n```"))
        self.assertIn("Artikel", find("1. Lösung\n\n   ```java title=\"Artikel.java\"\n   class Artikel { int a; }\n   ```"))
        self.assertIn("int a;", find("```sql\nSELECT 1\n```\nText\n```java\nclass Artikel { int a; }\n```")["Artikel"])
        nested = find("```java\npublic class Main {\n    interface Bewertbar { long wert(); }\n    static abstract class Posten implements Bewertbar { int a; }\n    public static void main(String[] a) { }\n}\n```")
        self.assertTrue(nested["Posten"].strip().startswith("abstract class Posten"), nested)
        self.assertIn("Bewertbar", nested)
        self.assertNotIn("Knoten", find("```java\nclass Planer { static class Knoten { } }\n```"))
        self.assertIn("int a;", find("```java\nclass Paket { int a; }\n```\n```java\nclass Paket {\n  // ...\n}\n```")["Paket"])

    def test_java_from_blocks_and_files(self):
        with open(self.folder + "/Posten.java", "w") as f:
            f.write("package x;\nimport java.util.*;\npublic abstract class Posten { int a; }")
        with open(self.folder + "/PostenTest.java", "w") as f:
            f.write("class PostenTest {}")
        found = s.java_classes("```java\nclass Artikel { void f() { } }\nclass Posten { }\n```\n```java\nclass Paket { ... }\n```", self.folder)
        self.assertEqual(sorted(found), ["Artikel", "Posten"])
        self.assertIn("int a;", found["Posten"])
        self.assertNotIn("package", found["Posten"])


if __name__ == "__main__":
    unittest.main()
