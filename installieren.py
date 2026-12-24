#!/usr/bin/env python3
"""Installiert superteaching (Multi-Agenten-Team und Lernmodus) für Claude Code.

  python3 installieren.py               zeigt, was passieren würde
  python3 installieren.py --ja          installiert, sichert vorher gleichnamige Dateien
  python3 installieren.py --ja --mit-python   zusätzlich eine eigene Python-Umgebung mit openpyxl und reportlab

Ziel ist ~/.claude. Andere Skills, Agenten, Hooks und CLAUDE.md bleiben unverändert.
"""
import os, shutil, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__)); Q = os.path.join(H, "claude"); C = os.path.expanduser("~/.claude"); ja = "--ja" in sys.argv
if {"-h", "--help"} & set(sys.argv): print(__doc__); sys.exit()
if set(sys.argv[1:]) - {"--ja", "--mit-python"}: sys.exit(__doc__)
cfg = os.environ.get("CLAUDE_CONFIG_DIR")
if cfg and os.path.realpath(os.path.expanduser(cfg)) != os.path.realpath(C):  # Regeln, Skills und Hooks nennen ~/.claude im Wortlaut
    sys.exit("Nichts geändert: CLAUDE_CONFIG_DIR zeigt auf %s, das System läuft aber nur in %s.\nWenn Claude Code dort arbeiten soll, CLAUDE_CONFIG_DIR entfernen und neu starten. Das Plugin geht mit jedem Ordner." % (cfg, C))
teile = ["rules/auftragssystem.md", "agents/auftragssystem"] + ["skills/" + s for s in sorted(os.listdir(Q + "/skills"))] + ["auftragssystem"]
da = [t for t in teile if os.path.exists(os.path.join(C, t))]; b = os.path.join(C, "backups", "superteaching-" + time.strftime("%Y%m%d-%H%M%S"))
print("Ziel: %s\nInstalliert werden:\n  %s" % (C, "\n  ".join(teile)))
if da: print("Schon vorhanden, wird vorher gesichert nach %s:\n  %s" % (b, "\n  ".join(da)))
print("In settings.json kommen zwei Hook-Einträge (Stop, SubagentStart) dazu.")
if not ja: sys.exit("\nNoch nichts geändert. Zum Installieren: python3 installieren.py --ja")
for t in da:
    z = os.path.join(b, t); os.makedirs(os.path.dirname(z), exist_ok=True); (shutil.copytree if os.path.isdir(os.path.join(C, t)) else shutil.copy2)(os.path.join(C, t), z)
    if t != "auftragssystem": (shutil.rmtree if os.path.isdir(os.path.join(C, t)) else os.remove)(os.path.join(C, t))
for t in teile:
    z = os.path.join(C, t); os.makedirs(os.path.dirname(z), exist_ok=True)
    if os.path.isdir(os.path.join(Q, t)): shutil.copytree(os.path.join(Q, t), z, dirs_exist_ok=True)
    else: shutil.copy2(os.path.join(Q, t), z)
s = os.path.join(C, "settings.json")
if not os.path.exists(s): open(s, "w").write("{}\n")
V = os.path.join(C, "auftragssystem/verwalten.py"); subprocess.run(["/usr/bin/python3", V, "hooks-an"], check=True)
if "--mit-python" in sys.argv:
    v = os.path.join(C, "venvs/auftragssystem"); subprocess.run([sys.executable, "-m", "venv", v], check=True); subprocess.run([v + "/bin/pip", "install", "-q", "openpyxl", "reportlab"], check=True)
print("\nSelbsttest:", flush=True); r = subprocess.run(["/usr/bin/python3", V, "pruefen"]).returncode
print("\nFertig. Claude Code neu starten, dann normal schreiben." if not r else "\nInstalliert, aber der Selbsttest meldet Fehler (siehe oben)."); sys.exit(r)
