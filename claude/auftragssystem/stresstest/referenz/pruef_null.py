import json, sys
try: d = json.load(open(sys.argv[1] + "/ergebnisse.json", encoding="utf-8")); print("1/1" if sys.argv[2] in d and d[sys.argv[2]] is None else "0/1 erfunden: %r" % d.get(sys.argv[2], "Schlüssel fehlt"))
except Exception as e: print("0/1", e)