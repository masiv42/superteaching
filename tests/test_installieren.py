"""Der Installer fasst nichts an, wenn Claude Code einen anderen Ordner als ~/.claude benutzt."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

SKRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../installieren.py")


class Installieren(unittest.TestCase):
    def setUp(self):
        self.t = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.t, True)

    def start(self, *args, ordner=None):
        # Ohne PYTHONDONTWRITEBYTECODE legt das Python von macOS im leeren Home einen Ordner Library an.
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
        env.update({"HOME": self.t, "PYTHONDONTWRITEBYTECODE": "1"}, **({"CLAUDE_CONFIG_DIR": ordner} if ordner else {}))
        r = subprocess.run([sys.executable, SKRIPT, *args], capture_output=True, text=True, env=env, timeout=60)
        self.assertNotIn("Traceback", r.stderr, r.stderr)
        return r.returncode, r.stdout + r.stderr

    def test_anderer_konfigurationsordner_bricht_vor_jeder_aenderung_ab(self):
        os.mkdir(self.t + "/cfg")
        for args in ((), ("--ja",)):
            code, aus = self.start(*args, ordner=self.t + "/cfg")
            self.assertEqual(code, 1, aus)
            self.assertIn("CLAUDE_CONFIG_DIR", aus)
            self.assertIn(self.t + "/cfg", aus)
            self.assertEqual((os.listdir(self.t), os.listdir(self.t + "/cfg")), (["cfg"], []))

    def test_vorschau_aendert_nichts(self):
        for ordner in (None, self.t + "/.claude", self.t + "/.claude/"):  # auf den Standard gesetzt ist kein Hindernis
            code, aus = self.start(ordner=ordner)
            self.assertIn("Noch nichts geändert", aus)
            self.assertEqual(os.listdir(self.t), [])

    def test_installation_in_ein_leeres_home(self):
        code, aus = self.start("--ja")
        self.assertEqual(code, 0, aus)
        self.assertIn("0 fehlgeschlagen", aus)
        with open(self.t + "/.claude/settings.json", encoding="utf-8") as f:
            self.assertIn(self.t + "/.claude/auftragssystem/hook.py", f.read())


if __name__ == "__main__":
    unittest.main()
