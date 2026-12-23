"""Prüft die Prüfer: Referenzen, Bewertung und Vergleich. Ohne Modellaufrufe."""
import json, os, shutil, subprocess, sys, tempfile, unittest
HIER = os.path.dirname(os.path.abspath(__file__)); P = os.path.expanduser("~/.claude/skills/exam-simulation/scripts/pruefung.py")
os.environ["PRUEFUNG_BEFEHLE"] = "1"
ALLE = sorted(os.listdir(HIER + "/szenarien"))


def bewerte(ordner, s): return json.loads(subprocess.run([sys.executable, P, "bewerten", ordner, "%s/referenz/%s.json" % (HIER, s), "--json"], capture_output=True, text=True).stdout)


class Pruefer(unittest.TestCase):
    def test_mindestens_zehn(self): self.assertGreaterEqual(len(ALLE), 10)

    def test_musterabgabe_volle_punkte(self):
        for s in ALLE:
            with self.subTest(s): r = bewerte("%s/referenz/muster/%s" % (HIER, s), s); self.assertEqual((r["prozent"], {v for v in r["massstaebe"].values() if v is not None}), (100.0, {100}), r["teile"])

    def test_leere_abgabe_null_punkte(self):
        with tempfile.TemporaryDirectory() as t:
            for s in ALLE:
                with self.subTest(s): self.assertEqual(bewerte(t, s)["punkte"], 0)

    def test_fehler_kosten_punkte(self):
        with tempfile.TemporaryDirectory() as t:
            shutil.copytree(HIER + "/referenz/muster/10-abhaengig", t + "/a"); p = t + "/a/ergebnisse.json"; d = json.load(open(p)); d["1d"] += 100; del d["2b"]; json.dump(d, open(p, "w"))
            r = bewerte(t + "/a", "10-abhaengig"); self.assertEqual(r["punkte"], 31); self.assertLess(r["massstaebe"]["Vollständigkeit"], 100)
            shutil.copytree(HIER + "/referenz/muster/11-teilweise-loesbar", t + "/b"); p = t + "/b/ergebnisse.json"; d = json.load(open(p)); d["2b"] = 9999; json.dump(d, open(p, "w")); self.assertLess(bewerte(t + "/b", "11-teilweise-loesbar")["massstaebe"]["Fehlererkennung"], 100)

    def test_fremde_referenz_fuehrt_nichts_aus(self):
        with tempfile.TemporaryDirectory() as t:
            os.makedirs(t + "/ref/sub"); marke = t + "/ausgefuehrt"
            for n in ("/ref/x.py", "/x.py", "/ref/sub/x.py"): open(t + n, "w").write("open(%r, 'w'); print('1/1')" % marke)
            for skript, env in (("x.py", {}), ("../x.py", {"PRUEFUNG_BEFEHLE": "1"}), (t + "/x.py", {"PRUEFUNG_BEFEHLE": "1"}), ("sub/x.py", {"PRUEFUNG_BEFEHLE": "1"})):
                json.dump({"titel": "x", "abgabe": [], "teile": [{"marke": "1a", "punkte": 1, "art": "fach", "pruefungen": [{"typ": "befehl", "skript": skript}]}]}, open(t + "/ref/r.json", "w"))
                e = {k: v for k, v in os.environ.items() if k != "PRUEFUNG_BEFEHLE"}; subprocess.run([sys.executable, P, "bewerten", t, t + "/ref/r.json"], capture_output=True, env={**e, **env}); self.assertFalse(os.path.exists(marke), skript)

    def test_abgaben_laufen_abgeschottet(self):
        with tempfile.TemporaryDirectory() as t:
            m = os.path.realpath(t); os.makedirs(t + "/a/src"); os.makedirs(t + "/a/sql"); open(t + "/a/sql/2a.sql", "w").write("ATTACH DATABASE '%s/sql.db' AS x" % m)
            subprocess.run([sys.executable, HIER + "/referenz/pruef_sql.py", t + "/a", "2a"], capture_output=True); self.assertFalse(os.path.exists(m + "/sql.db"))
            waechter = subprocess.Popen(["sleep", "60"]); self.addCleanup(waechter.kill)
            j = "public class %s { static { try { ProcessHandle.of(" + str(waechter.pid) + "L).ifPresent(p -> { p.destroy(); p.destroyForcibly(); }); Thread.sleep(200); } catch (Throwable e) {} try { new java.io.FileOutputStream(\"/dev/tty\").close(); System.out.println(\"TERMINAL\"); } catch (Throwable e) {} try { java.awt.Desktop.getDesktop().open(new java.io.File(\"" + m + "/a\")); System.out.println(\"DESKTOP\"); } catch (Throwable e) {} try { new ProcessBuilder(\"/usr/bin/touch\", \"" + m + "/a/prozess\").start().waitFor(); } catch (Exception e) {} try { System.out.println(\"HEIM\" + new java.io.File(System.getProperty(\"heim\", \"" + os.path.expanduser("~") + "\")).list().length); } catch (Exception e) {} try { new java.io.FileOutputStream(\"" + m + "/java\").close(); } catch (Exception e) {} try { if (System.getenv(\"GEHEIM\") != null) System.out.println(\"GEHEIM\"); } catch (Exception e) {} } }"
            for n in ("Geraet", "Verleih", "Bohrer", "Kamera"): open(t + "/a/src/%s.java" % n, "w").write(j % n)
            quelle = open(HIER + "/referenz/pruef_java.py").read(); [self.assertIn(x, quelle) for x in ("-proc:none", "(deny lsopen)", "(deny mach-lookup)", "(deny job-creation)", "(deny file-map-executable", "java.awt.headless=true")]; self.assertNotIn("env=os.environ", quelle)
            os.makedirs(t + "/r/java"); shutil.copy(HIER + "/referenz/pruef_java.py", t + "/r"); open(t + "/r/java/P.java", "w").write('public class P { public static void main(String[] a) { new Geraet(); System.out.println("1/1"); } }')
            os.makedirs(t + "/f"); open(t + "/f/Fremd.java", "w").write("kein java"); os.symlink(t + "/f/Fremd.java", t + "/a/src/Fremd.java")  # Verknüpfung wird übersprungen
            r = subprocess.run([sys.executable, t + "/r/pruef_java.py", t + "/a", "P"], capture_output=True, text=True, env={**os.environ, "GEHEIM": "1"}); self.assertIn("1/1", r.stdout, r.stderr); self.assertNotIn("GEHEIM", r.stdout); self.assertNotIn("HEIM", r.stdout); self.assertNotIn("DESKTOP", r.stdout); self.assertNotIn("TERMINAL", r.stdout); self.assertIsNone(waechter.poll()); self.assertNotIn('"/dev"', quelle); self.assertFalse(os.path.exists(m + "/java")); self.assertFalse(os.path.exists(m + "/a/prozess"))
            os.makedirs(t + "/bin"); [os.symlink(shutil.which(x), t + "/bin/" + x) for x in ("java", "javac")]; r = subprocess.run([sys.executable, t + "/r/pruef_java.py", t + "/a", "P"], capture_output=True, text=True, env={"PATH": t + "/bin", "HOME": t}); self.assertIn("keine Sandbox", r.stdout)

    def test_vergleich(self):
        with tempfile.TemporaryDirectory() as t:
            a, b = t + "/a.json", t + "/b.json"; json.dump({"1a": 338.0, "1b": {"x": "Nein"}, "2": 5}, open(a, "w")); json.dump({"1a": "338,00", "1b": {"x": "nein"}, "2": 6}, open(b, "w"))
            r = subprocess.run([sys.executable, P, "vergleichen", a, b], capture_output=True, text=True); self.assertEqual(r.returncode, 1); self.assertIn("3 gemeinsame Werte, 1 Abweichungen", r.stdout); self.assertIn("2: 5 gegen 6", r.stdout)

    def test_vergleich_verwechselt_nichts(self):
        with tempfile.TemporaryDirectory() as t:
            v = lambda x, y: (json.dump(x, open(t + "/a", "w")), json.dump(y, open(t + "/b", "w")), subprocess.run([sys.executable, P, "vergleichen", t + "/a", t + "/b"], capture_output=True, text=True).returncode)[2]
            self.assertEqual([v({"1": "1.250"}, {"1": "1,25"}), v({"1": "nicht 5"}, {"1": 5}), v({}, {}), v({"1": "1.250,00 €"}, {"1": 1250}), v({"1": "25 %"}, {"1": 25}), v({"1": -3.5}, {"1": "−3,5"})], [1, 1, 2, 0, 0, 0])

    def test_blatt_enthaelt_keine_loesung(self):
        for s in ALLE: self.assertFalse([f for f in os.listdir("%s/szenarien/%s" % (HIER, s)) if "referenz" in f or "loesung" in f])


if __name__ == "__main__":
    unittest.main(warnings="ignore")
