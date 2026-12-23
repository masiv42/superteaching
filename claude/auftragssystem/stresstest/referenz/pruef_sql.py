import json, os, re, sqlite3, sys
abgabe, nr = sys.argv[1:3]; h = os.path.dirname(os.path.abspath(__file__)); soll_sql = json.load(open(h + "/sql_referenz.json"))[nr]
db = lambda: (lambda c: (c.executescript(open(h + "/geheim.sql", encoding="utf-8").read()), c)[1])(sqlite3.connect(":memory:"))
def lesend(c):
    erlaubt = (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, 33)  # 33 = rekursive Abfrage. Kein ATTACH, kein Schreiben
    c.set_authorizer(lambda art, *_: sqlite3.SQLITE_OK if art in erlaubt else sqlite3.SQLITE_DENY); return c
runden = lambda zeilen: [tuple(round(x, 2) if isinstance(x, (int, float)) else x for x in z) for z in zeilen]
try:
    text = open("%s/sql/%s.sql" % (abgabe, nr), encoding="utf-8").read(); text = re.sub(r"--[^\n]*", "", text).strip().rstrip(";")
    ist, soll = runden(lesend(db()).execute(text).fetchall()), runden(db().execute(soll_sql.rstrip(";")).fetchall())
    print("2/2" if ist == soll else "1/2 Reihenfolge falsch" if sorted(ist) == sorted(soll) else "0/2 Soll %s Ist %s" % (soll, ist))
except Exception as e: print("0/2", e)