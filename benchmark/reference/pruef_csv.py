import csv, glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/../generate"); sys.dont_write_bytecode = True
from s_paket import auswertung
soll = [[r, ("%.2f" % v).replace(".", ",")] for r, v in sorted(auswertung().items(), key=lambda x: -x[1])]; best = (0, "umsatz.csv fehlt")
for p in glob.glob(sys.argv[1] + "/**/umsatz.csv", recursive=True):
    try: z = [q for q in open(p, encoding="utf-8-sig").read().replace("\r", "").split("\n") if q]
    except Exception: continue
    w = [q.split(";") for q in z[1:]]; zahl = lambda x: float(x.replace(",", "."))
    try: werte = {a.strip(): zahl(b) for a, b in w}
    except ValueError: werte = {}
    a = [z[:1] == ["region;umsatz_eur"], len(werte) == 4 and all(abs(werte.get(r, -1) - zahl(v)) < .02 for r, v in soll), [q[0] for q in w] == [r for r, _ in soll], len(w) == 4 and all(len(q) == 2 and q[1].count(",") == 1 and len(q[1].split(",")[1]) == 2 and "." not in q[1] for q in w)]
    if sum(a) >= best[0]: best = (sum(a), str(a))
print("%d/4 %s" % best)
