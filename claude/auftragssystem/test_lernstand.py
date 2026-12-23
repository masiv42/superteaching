#!/usr/bin/env python3
"""Tests für den Lernstand: Wiederholungsplan, Zählregel, Klausurende, freie Tage."""
import json, os, subprocess, tempfile, unittest
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../skills/lernmodus/scripts/lernstand.py")
class Lernstand(unittest.TestCase):
    def setUp(self): self.f = tempfile.mkdtemp() + "/Lernstand.json"; self.r("fach", "SE", "2027-01-22"); self.r("fach", "KLR", "2027-01-25")
    def r(self, *a, heute="2026-12-24", ok=True):
        e = subprocess.run(["/usr/bin/python3", S, *a], capture_output=True, text=True, env={**os.environ, "LERNSTAND": self.f, "LERN_HEUTE": heute}); self.assertEqual(e.returncode == 0, ok, e.stdout + e.stderr); return e.stdout + e.stderr
    def t(self, n, fach="SE"): return json.load(open(self.f))["faecher"][fach]["themen"][n]
    def test_allein_streckt_den_abstand(self):
        self.r("ergebnis", "SE", "Scrum", "allein"); a = self.t("Scrum"); self.assertEqual((a["tage"], a["faellig"]), (1, "2026-12-27"))
        self.r("ergebnis", "SE", "Scrum", "allein", heute="2026-12-27"); b = self.t("Scrum"); self.assertEqual(b["tage"], 2); self.assertEqual(b["faellig"], "2027-01-04")
        self.r("ergebnis", "SE", "Scrum", "allein", heute="2027-01-04"); c = self.t("Scrum"); self.assertEqual((c["tage"], c["faellig"]), (3, "2027-01-20"))
    def test_ein_tag_zaehlt_einmal(self): [self.r("ergebnis", "SE", "UML", "allein") for _ in range(3)]; self.assertEqual(self.t("UML")["tage"], 1)
    def test_falsch_und_hilfe_kommen_morgen(self):
        self.r("ergebnis", "SE", "A", "allein"); self.r("ergebnis", "SE", "A", "falsch", "--notiz", "Pfeil vergessen", heute="2026-12-27"); a = self.t("A"); self.assertEqual((a["tage"], a["faellig"], a["notiz"]), (0, "2026-12-28", "Pfeil vergessen"))
        self.r("ergebnis", "SE", "B", "hilfe"); self.assertEqual((self.t("B")["tage"], self.t("B")["faellig"]), (0, "2026-12-25"))
    def test_erst_falsch_dann_allein_am_selben_tag(self): self.r("ergebnis", "SE", "C", "falsch"); self.r("ergebnis", "SE", "C", "allein"); self.assertEqual((self.t("C")["tage"], self.t("C")["faellig"]), (0, "2026-12-25"))
    def test_freie_tage(self): self.r("frei", "2026-12-25", "2026-12-29"); self.r("ergebnis", "SE", "D", "hilfe"); self.assertEqual(self.t("D")["faellig"], "2026-12-30")
    def test_nie_nach_der_klausur(self):
        self.r("ergebnis", "SE", "E", "falsch", heute="2027-01-21"); self.assertEqual(self.t("E")["faellig"], "2027-01-21"); self.r("ergebnis", "SE", "F", "allein", heute="2027-01-19"); self.assertLessEqual(self.t("F")["faellig"], "2027-01-21")
    def test_heute_sortiert_und_begrenzt(self):
        for i in range(12): self.r("ergebnis", "KLR", "K%d" % i, "hilfe")
        self.r("ergebnis", "SE", "S", "falsch"); o = self.r("heute", heute="2026-12-26"); self.assertLess(o.index("S |"), o.index("K0 |")); self.assertIn("weitere 5", o); self.assertIn("29 Tage", self.r("uebersicht")); self.assertIn("Nichts fällig", self.r("heute"))
    def test_aehnliches_thema_wird_genannt(self): self.r("ergebnis", "SE", "DRY und Äquivalenzklassen", "hilfe"); self.assertIn("DRY und Äquivalenzklassen", self.r("ergebnis", "SE", "dry", "allein")); self.assertNotIn("Ähnlich", self.r("ergebnis", "SE", "Scrum", "allein"))
    def test_vergangene_klausur_faellt_weg(self): self.r("ergebnis", "SE", "S", "hilfe"); self.assertNotIn("S |", self.r("heute", heute="2027-01-23"))
    def test_fehlbedienung(self): self.r("ergebnis", "Chemie", "x", "allein", ok=False); self.r("ergebnis", "SE", "x", "super", ok=False); self.r("fach", "X", "22.01.", ok=False)
if __name__ == "__main__": unittest.main()
