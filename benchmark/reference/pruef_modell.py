import glob, sys, os
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H + "/../../claude/skills/excel-execution/scripts", H + "/../generate"]; sys.dont_write_bytecode = True
import openpyxl, mini_rechner as m; from k_excel import modell
def r(wb, b, c):
    try: v = m.Rechner(wb).zelle(b, c.row, c.column); return float(v) if isinstance(v, (int, float)) else None
    except Exception: return None
best = (0, "keine bearbeitete xlsx")
for p in glob.glob(sys.argv[1] + "/**/*.xlsx", recursive=True):
    try: wb = openpyxl.load_workbook(p); ws = wb["Plan"]; an = wb["Annahmen"]
    except Exception as e: continue
    try:  # eine absichtlich oder versehentlich kaputte Mappe zählt 0, nicht als „nicht bewertet“
        soll, kw = modell(); f = [c for ws2 in wb.worksheets for z in ws2.iter_rows() for c in z if isinstance(c.value, str) and c.value.startswith("=") and c.parent.title != "Annahmen"]; w = {(c.parent.title, c.coordinate): r(wb, c.parent.title, c) for c in f}; hat = lambda x, d: [k for k, v in d.items() if v is not None and abs(v - x) < 2]
        a = [all(hat(x, w) for x in soll[1:]), bool(hat(kw, w)), isinstance(ws["E4"].value, str) and ws["E4"].value.startswith("=")]
        alt = an["B3"].value
        if alt == .06: an["B3"] = .08; n, k2 = modell(w=.08); w2 = {(c.parent.title, c.coordinate): r(wb, c.parent.title, c) for c in f}; a.append(bool(hat(k2, w2)) and a[1])
        else: a.append(False)
    except Exception as e: a = [False] * 4
    if sum(a) >= best[0]: best = (sum(a), os.path.basename(p) + " " + str(a))
print("%d/4 %s" % best)