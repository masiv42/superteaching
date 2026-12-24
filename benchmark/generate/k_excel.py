from basis import *
def modell(f=1.0, w=.06, start=800000, inv=500000, fehler=()):
    u = [0]; [u.append(start * f * (1 + w) ** (t - 1)) for t in range(1, 6)]; uv = [0] + [.12 * x for x in u[1:]]; fcf = [-inv]
    for t in range(1, 6): e = u[t] * .45 - 180000 * 1.02 ** (t - 1) - inv / 5; fcf.append(e - .3 * max(0, e) + inv / 5 - (uv[t] - uv[t - 1]) + (uv[5] if t == 5 else 0))
    return fcf, sum(c / 1.09 ** t for t, c in enumerate(fcf))
def irr(c, a=0., b=1.):
    for _ in range(100): m = (a + b) / 2; a, b = (m, b) if sum(x / (1 + m) ** t for t, x in enumerate(c)) > 0 else (a, m)
    return a
def mappe(pfad, richtig=False):
    import openpyxl
    from openpyxl.styles import Font
    wb = openpyxl.Workbook(); a = wb.active; a.title = "Annahmen"; p = wb.create_sheet("Plan")
    for i, z in enumerate([("Annahme", "Wert"), ("Umsatz Jahr 1", 800000), ("Umsatzwachstum p.a.", .06), ("Variable Kosten (% vom Umsatz)", .55), ("Fixkosten Jahr 1 (ohne Abschreibung)", 180000), ("Kostensteigerung Fixkosten p.a.", .02), ("Investition Jahr 0", 500000), ("Nutzungsdauer (Jahre)", 5), ("Steuersatz", .3), ("Kalkulationszins", .09), ("Umlaufvermögen (% vom Umsatz)", .12), ("Darlehen", 300000), ("Darlehenszins", .05)], 1): a.append(z)
    sp = "BCDEFG"; p.append(["Jahr", 0, 1, 2, 3, 4, 5])
    for r, n in enumerate(["Umsatz", "Variable Kosten", "Fixkosten", "Abschreibung", "EBIT", "Darlehenszinsen", "Steuern", "Ergebnis nach Steuern", "+ Abschreibung", "Umlaufvermögen (Bestand)", "Veränderung Umlaufvermögen", "Investition", "Freier Cashflow"], 2): p.cell(r, 1, n)
    for i, c in enumerate(sp):
        v = sp[i - 1]
        if i == 0: p[c + "11"] = 0; p[c + "13"] = "=-Annahmen!B7"; p[c + "14"] = "=B13"; continue
        p[c + "2"] = "=Annahmen!B2" if i == 1 else "=%s2*(1+Annahmen!$B$3)" % (v if richtig or c != "F" else "D"); p[c + "3"] = "=-%s2*Annahmen!$B$4" % c; p[c + "4"] = "=-Annahmen!B5" if i == 1 else "=%s4*(1+Annahmen!$B$6)" % v if richtig or c != "E" else -178000; p[c + "5"] = "=-Annahmen!$B$7/Annahmen!$B$8"
        p[c + "6"] = "=SUM(%s2:%s5)" % (c, c); p[c + "7"] = "=-Annahmen!$B$12*Annahmen!$B$13"; p[c + "8"] = "=-MAX(0,%s6)*Annahmen!$B$9" % c if richtig else "=-MAX(0,%s6-%s5)*Annahmen!$B$9" % (c, c); p[c + "9"] = "=%s6+%s8" % (c, c); p[c + "10"] = "=-%s5" % c
        p[c + "11"] = "=%s2*Annahmen!$B$11" % c; p[c + "12"] = "=-(%s11-%s11)%s" % (c, v, "+G11" if richtig and c == "G" else ""); p[c + "14"] = "=%s9+%s10+%s12%s" % (c, c, c, "" if richtig else "+%s7" % c)
    p["A16"] = "Kapitalwert"; p["B16"] = "=B14+NPV(Annahmen!B10,C14:G14)" if richtig else "=NPV(Annahmen!B10,B14:G14)"; p["A17"] = "Interner Zinsfuß"; p["B17"] = "=IRR(B14:G14)"
    for ws in wb: ws.column_dimensions["A"].width = 38; [setattr(c, "font", Font(bold=True)) for c in ws[1]]
    for r in p.iter_rows(min_row=2, max_row=16, min_col=2): [setattr(c, "number_format", "#,##0") for c in r]
    p["B17"].number_format = "0.0%"; wb.save(pfad)
PRUEF = '''import glob, sys, os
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
print("%d/4 %s" % best)'''
def bau():
    import os
    H = os.path.dirname(os.path.abspath(__file__)); open(H + "/../reference/pruef_modell.py", "w").write(PRUEF)
    fcf, kw = modell(); z = irr(fcf); a, b = .5, 1.
    for _ in range(80): m = (a + b) / 2; a, b = (m, b) if modell(m)[1] < 0 else (a, m)
    print([round(x) for x in fcf], round(kw), round(z, 4), "Rückgang", 1 - a)
    R = [("K-10", "Stuhl", "Büro", 89.0, 34), ("K-15", "Monitor", "Technik", 214.5, 18), ("K-22", "Lampe", "Büro", 18.9, 60), ("K-30", "Drucker", "Technik", 149.0, 25), ("K-31", "Maus", "Technik", 12.4, "25"), ("K-40", "Ordner", "Büro", 24.8, 140), ("K-44", "Kabel", "Technik", 9.9, 39)]; ST = [(0, 0), (50, .03), (100, .05), (250, .08), (500, .12)]
    a1 = .05; a2 = round(149 * 120 * .97, 2); b1 = 34 + 140; b2 = 214.5 * 18 + 149 * 25 + 9.9 * 39; b3 = 3  # E4 = 60 > 20, C4 = Büro -> ZÄHLENWENN = 3. E6 ist Text: Vergleich Text < 40 ist FALSCH
    s2 = [12000, 15000, 9000, 14000]; bild = lambda kopf, zeilen, st=1: "<table style='font-family:Arial;font-size:8.6pt'><tr><th style='background:#ddd'></th>%s</tr>%s</table>" % ("".join("<th style='background:#ddd;text-align:center;font-size:8.6pt'>%s</th>" % k for k in kopf), "".join("<tr><th style='background:#ddd;font-size:8.6pt'>%d</th>%s</tr>" % (i, "".join("<td style='font-size:8.6pt;%s'>%s</td>" % ("text-align:left;" if not str(x).replace(".", "").replace(",", "").replace(" %", "").replace("-", "").isdigit() or j == 0 or str(x).startswith("\\u200b") else "text-align:right;", x) for j, x in enumerate(q))) for i, q in enumerate(zeilen, st)))
    de = lambda v: ("%.2f" % v).replace(".", ","); g = [["Nr", "Bezeichnung", "Gruppe", "Preis", "Bestand", "", "ab Menge", "Rabatt"]] + [[r[0], r[1], r[2], de(r[3]), ("<span style='display:inline-block;width:100%;text-align:left'><span style='color:#0a7d2c;font-size:7pt;vertical-align:top'>◤</span>25</span>" if r[4] == "25" else r[4]), "", *((ST[i][0], "%d %%" % (100 * ST[i][1])) if i < 5 else ("", ""))] for i, r in enumerate(R)]
    co = lambda t: "<code style='font-size:9.4pt'>%s</code>" % t; umsatz = [("Nord", 120, 8), ("Süd", 95, 12), ("West", 143, 5), ("Ost", 88, 10)]
    S = ["<h2>Aufgabe 1: Formeln auswerten <span class=p>16 Punkte</span></h2><p>Tabellenblatt „Artikel“ (deutsches Excel). Das grüne Dreieck in E6 ist die Excel-Markierung „Zahl als Text gespeichert“.</p>" + bild("ABCDEFGH", g) +
         "<p>a) Welchen Wert liefern die beiden Formeln? <span class=p>(5 P)</span></p><p>(1) " + co("=SVERWEIS(249;G2:H6;2;WAHR)") + "<br>(2) " + co('=RUNDEN(INDEX(D2:D8;VERGLEICH("K-30";A2:A8;0))*120*(1-SVERWEIS(120;G2:H6;2;WAHR));2)') + "</p><p>b) Welchen Wert liefern die folgenden Formeln? Begründen Sie die Rolle von E6 bei (4). <span class=p>(6 P)</span></p><p>(3) " + co('=WENNFEHLER(SVERWEIS("K-99";A2:E8;4;FALSCH);SUMMEWENNS(E2:E8;C2:C8;"Büro";D2:D8;"&gt;20"))') + "<br>(4) " + co('=SUMMENPRODUKT((C2:C8="Technik")*(E2:E8&lt;40)*D2:D8*E2:E8)') + "<br>(5) " + co('=WENN(UND(E4&gt;20;ODER(D4&lt;10;C4="Büro"));ZÄHLENWENN(C2:C8;C4);MAX(D2:D8)-KKLEINSTE(D2:D8;2))') +
         "</p><p>c) In J2 steht eine Artikelnummer, in K2 eine Bestellmenge. Schreiben Sie <b>eine</b> Formel für den Gesamtpreis nach Rabatt, die bei unbekannter Artikelnummer den Text „unbekannt“ liefert, einen Fehler durch eine Menge unter 0 aber sichtbar lässt. <span class=p>(5 P)</span></p><h2>Aufgabe 2: Fehler beim Kopieren <span class=p>12 Punkte</span></h2>" + bild("ABCDE", [["Region", "Menge", "Rückgabe %", "Netto", "Anteil"]] + [[n, m, r, "", ""] for n, m, r in umsatz] + [["Summe", sum(u[1] for u in umsatz), "", "", ""], ["Preis", "25,00", "", "", ""]]),
         "<p>a) In D2 steht " + co("=B2*(1-C2/100)*B7") + ", in E2 steht " + co("=D2/D6") + ", in D6 steht " + co("=SUMME(D2:D5)") + ". D2 und E2 werden bis Zeile 5 nach unten kopiert. Welche Formel steht danach in D4, was zeigt D4 an, und was zeigt E3 an? <span class=p>(6 P)</span></p><p>b) Berichtigen Sie D2 und E2 so, dass das Kopieren funktioniert. Welche Werte stehen dann in D6 und E4 (in Prozent, zwei Nachkommastellen)? <span class=p>(6 P)</span></p>"
         "<h2>Aufgabe 3: Finanzmodell prüfen <span class=p>32 Punkte</span></h2><p>Die Datei <b>modell.xlsx</b> soll den freien Cashflow und den Kapitalwert einer Investition berechnen. Das Modell enthält <b>mehrere Fehler</b>. Es gelten folgende Regeln:</p><ul style='margin:1mm 0'><li>Umsatz und Fixkosten steigen jährlich mit den angegebenen Raten.</li><li>Die Abschreibung ist linear, ohne Restwert.</li><li>Steuern fallen auf ein positives EBIT an, keine Verlustverrechnung.</li><li>Das Umlaufvermögen beträgt am Ende jedes Jahres den angegebenen Anteil am Umsatz dieses Jahres. Sein Aufbau ist eine Auszahlung. Am Ende von Jahr 5 wird es vollständig wieder freigesetzt.</li><li>Der freie Cashflow ist vor Finanzierung zu ermitteln, Zinsen stecken im Kalkulationszins.</li><li>Die Investition fällt in t = 0 an, alle übrigen Zahlungen am Jahresende.</li></ul><p>a) Finden Sie alle Fehler im Blatt „Plan“. Nennen Sie jeweils Zelle(n), Ursache und Korrektur. <span class=p>(12 P)</span></p><p>b) Geben Sie nach der Korrektur die freien Cashflows der Jahre 1 bis 5, den Kapitalwert und den internen Zinsfuß an. <span class=p>(10 P)</span></p><p>c) Geben Sie die korrigierte Datei ab. Alle Werte im Blatt „Plan“ müssen auf Änderungen im Blatt „Annahmen“ reagieren. <span class=p>(6 P)</span></p><p>d) Um wie viel Prozent dürfte der Umsatz in allen fünf Jahren gleichmäßig niedriger ausfallen, bis der Kapitalwert null ist? <span class=p>(4 P)</span></p>" + hand("Aufg. 1: in G4 steht 130, nicht 100!")]
    ne = [m * (1 - r / 100) * 25 for _, m, r in umsatz]
    Q = [P("1a", 5, Z("Wert der Formel (1) als Zahl zwischen 0 und 1", a1, .0001), Z("Wert der Formel (2)", a2)), P("1b", 6, Z("Wert der Formel (3)", b1), Z("Wert der Formel (4)", b2, .02), Z("Wert der Formel (5)", b3), K("Begründet: E6 ist Text und gilt beim Vergleich < 40 als größer als jede Zahl, die Bedingung ist FALSCH, die Zeile fällt weg")),
         P("1c", 5, K("Formel berechnet Preis (SVERWEIS/XVERWEIS/INDEX exakt) mal K2 mal (1 − Rabatt mit ungefährer Suche in G2:H6)"), K("Die Fehlerbehandlung („unbekannt“) umfasst NUR die Artikelsuche, etwa WENN(ZÄHLENWENN(A2:A8;J2)=0;…), nicht die ganze Formel, sodass #NV aus der Rabattsuche bei negativer Menge sichtbar bleibt")),
         P("2a", 6, {"typ": "text", "frage": "Formel in D4 nach dem Kopieren", "soll": ["=B4*(1-C4/100)*B9", "B4*(1-C4/100)*B9"]}, Z("angezeigter Wert in D4", 0), X("angezeigter Wert in E3", "#DIV/0!", "DIV/0", "#DIV/0")), P("2b", 6, K("Korrigiert mit absoluten Bezügen: D2 =B2*(1-C2/100)*$B$7 (oder B$7) und E2 =D2/$D$6 (oder D$6)"), Z("Wert in D6 nach der Korrektur", sum(ne), .02), Z("Wert in E4 in Prozent", 100 * ne[2] / sum(ne), .011)),
         P("3a", 12, K("Fehler: Umsatz Jahr 4 (F2) bezieht sich auf Jahr 2 (D2) statt auf Jahr 3 (E2)"), K("Fehler: Fixkosten Jahr 3 (E4) sind als feste Zahl eingetragen statt als Formel"), K("Fehler: Steuern (Zeile 8) werden ohne Abzug der Abschreibung berechnet, also auf EBITDA statt EBIT"), K("Fehler: Freisetzung des Umlaufvermögens am Ende von Jahr 5 (G12) fehlt"), K("Fehler: Freier Cashflow (Zeile 14) zieht Darlehenszinsen ab, obwohl er vor Finanzierung zu ermitteln ist"), K("Fehler: Kapitalwert (B16) zinst mit NBW auch die Zahlung in t = 0 ab")),
         P("3b", 10, *[Z("freier Cashflow Jahr %d in €" % t, fcf[t], 2) for t in range(1, 6)], Z("Kapitalwert in €", kw, 5), Z("interner Zinsfuß in Prozent", 100 * z, .06)), P("3c", 6, {"typ": "datei", "frage": "korrigierte Datei", "skript": "pruef_modell.py"}), P("3d", 4, Z("zulässiger Umsatzrückgang in Prozent", 100 * (1 - a), .06))]
    return dict(titel="Tabellenkalkulation und Finanzmodellierung", datum="14.02.2025", seiten=S, teile=Q, form="handy", dateien={"modell.xlsx": mappe})
