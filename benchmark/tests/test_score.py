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

EXAMS = ["k%d" % i for i in range(1, 9)]
HAS_SANDBOX = shutil.which("sandbox-exec") and shutil.which("javac")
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
