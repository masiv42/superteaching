import json, os, sys
PY = os.path.expanduser("~/.claude/venvs/auftragssystem/bin/python")
if os.path.realpath(sys.executable) != os.path.realpath(PY) and "XL" not in os.environ: os.environ["XL"] = "1"; os.execv(PY, [PY] + sys.argv)
sys.path.insert(0, os.path.expanduser("~/.claude/skills/excel-execution/scripts")); sys.dont_write_bytecode = True
from openpyxl import load_workbook
from mini_rechner import Rechner
abgabe, teil = sys.argv[1:3]; s = json.load(open(os.path.dirname(os.path.abspath(__file__)) + "/xlsx_referenz.json"))
try: wb = load_workbook(abgabe + "/loesung.xlsx"); r = Rechner(wb)
except Exception as e: print("0/1", e); sys.exit()
ok = n = 0
for blatt, z, c, soll, formel in s[teil]:
    n += 1
    try: v = wb[blatt].cell(z, c).value; w = r.zelle(blatt, z, c); ok += (not formel or isinstance(v, str) and v.startswith("=")) and isinstance(w, (int, float)) and abs(w - soll) < .006
    except Exception as e: print(blatt, z, c, repr(e)[:80], file=sys.stderr)
print("%d/%d" % (ok, n))