"""Neue Klausur 3: Aufgaben in Word, Daten in Excel, Diagramm und Nachtrag in PowerPoint. Entstanden, bevor es den Löser gab."""
import io, os, random, subprocess, tempfile, zipfile
from basis import *
import bild
from bild import achsen
KURS, FIX, VAR, PREIS = 1.08, 18000, 30, 55
REGIONEN = ("Nord", "Süd", "West", "Ost")


def zeilen():
    r = random.Random(12); z = []
    for i in range(1, 57):
        z.append(["B-%04d" % (2000 + i), r.choice(REGIONEN), r.choice(("EUR", "EUR", "USD")), round(r.uniform(80, 2400), 2), "storniert" if i % 11 == 0 else "geliefert"])
    for i in (7, 23, 41): z.insert(i + 9, list(z[i]))  # doppelt erfasst
    return z


def auswertung():
    gesehen, s = set(), dict.fromkeys(REGIONEN, 0.0)
    for nr, reg, w, b, st in zeilen():
        if nr in gesehen or st == "storniert": continue
        gesehen.add(nr); s[reg] += b / KURS if w == "USD" else b
    return s


def word(ziel):
    h = """<html><head><meta charset=utf-8></head><body><h1>Klausur Finanzmathematik und Datenauswertung</h1><p>Bearbeitungszeit 90 Minuten, 60 Punkte. Zur Klausur gehören bestellungen.xlsx und folien.pptx.</p>
<h2>Aufgabe 1: Darlehen (20 Punkte)</h2><p>Ein Annuitätendarlehen über 240.000 € hat 3,6 % Nominalzins im Jahr und wird 15 Jahre lang monatlich mit gleichen Raten nachschüssig getilgt.</p>
<p>a) Berechnen Sie die Monatsrate und die Restschuld nach fünf Jahren. (8 P)</p><p>b) Wie hoch ist der effektive Jahreszins in Prozent? (4 P)</p><p>c) Nach fünf Jahren wird zusätzlich eine Sondertilgung von 20.000 € geleistet, die Rate bleibt gleich. Nach wie vielen weiteren Monaten ist das Darlehen getilgt (letzte Rate darf kleiner sein)? Wie viel Zinsen werden dadurch insgesamt gespart? (8 P)</p>
<h2>Aufgabe 2: Umsatzauswertung (22 Punkte)</h2><p>Werten Sie bestellungen.xlsx aus. Es gelten die Regeln auf Folie 1.</p>
<p>a) Wie viele Bestellungen zählen, und wie hoch ist der gesamte Umsatz in Euro? (8 P)</p><p>b) Welche Region hat den höchsten Umsatz, und welchen Anteil am Gesamtumsatz hat sie? (6 P)</p>
<p>c) Speichern Sie den Umsatz je Region als umsatz.csv im selben Ordner. Erste Zeile region;umsatz_eur, danach eine Zeile je Region, absteigend nach Umsatz, Semikolon als Trennzeichen, zwei Nachkommastellen mit Komma, kein Tausenderpunkt, keine weiteren Zeilen. (8 P)</p>
<h2>Aufgabe 3: Gewinnschwelle (18 Punkte)</h2><p>Das Diagramm auf Folie 2 zeigt Erlöse und Gesamtkosten eines Produkts.</p><p>a) Lesen Sie Fixkosten, variable Stückkosten und Preis ab und berechnen Sie die Gewinnschwelle in Stück. (8 P)</p>
<p>b) Geplant sind 900 Stück. Wie groß ist der Sicherheitsabstand in Prozent des geplanten Absatzes? (4 P)</p><p>c) Ein Kunde bietet für einmalig 200 zusätzliche Stück 38 € je Stück. Freie Kapazität ist vorhanden. Wie verändert der Auftrag den Gewinn, und welche Gründe sprechen gegen die Annahme? (6 P)</p></body></html>"""
    with tempfile.TemporaryDirectory() as t:
        open(t + "/a.html", "w", encoding="utf-8").write(h); subprocess.run(["textutil", "-convert", "docx", t + "/a.html", "-output", ziel], check=True)


def folien(ziel):
    """Kleinste gültige pptx, von Hand gebaut: drei Folien, ein Bild."""
    kurve = achsen(520, 330, 1200, 70, 200, 10, "Stück", "Tsd. €", lambda X, Y: "<path d='M%f %fL%f %f' stroke=#111 stroke-width=2.4 /><path d='M%f %fL%f %f' stroke=#111 stroke-width=2.4 stroke-dasharray='8 5'/><text x=%f y=%f font-size=12>Erlöse</text><text x=%f y=%f font-size=12>Gesamtkosten</text>" % (X(0), Y(0), X(1200), Y(66), X(0), Y(18), X(1200), Y(54), X(880), Y(56), X(300), Y(36)))
    with tempfile.TemporaryDirectory() as t:
        bild.pdf("<!doctype html><meta charset=utf-8><style>@page{size:140mm 92mm;margin:2mm}body{margin:0;font-family:Arial}</style>" + kurve, t + "/b.pdf"); b = io.BytesIO(); bild.raster(t + "/b.pdf", 150)[0].save(b, "PNG")
    NS = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'; K = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"; rels = lambda *l: K + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s</Relationships>' % "".join('<Relationship Id="rId%d" Type="%s%s" Target="%s"/>' % (i, R, a, z) for i, (a, z) in enumerate(l, 1))
    baum = lambda inhalt: '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>%s</p:spTree></p:cSld>' % inhalt
    lage = lambda x, y, w, h: '<a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>' % tuple(int(v * 360000) for v in (x, y, w, h))
    kasten = lambda i, y, h, zz: '<p:sp><p:nvSpPr><p:cNvPr id="%d" name="Text %d"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr>%s</p:spPr><p:txBody><a:bodyPr wrap="square"/>%s</p:txBody></p:sp>' % (i, i, lage(2, y, 21, h), "".join('<a:p><a:r><a:rPr lang="de-DE" sz="2000"/><a:t>%s</a:t></a:r></a:p>' % z for z in zz))
    pic = '<p:pic><p:nvPicPr><p:cNvPr id="9" name="Diagramm"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rId2"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr>%s</p:spPr></p:pic>' % lage(3, 3.4, 19, 12.5)
    seiten = [kasten(2, 1, 2, ["Regeln für die Umsatzauswertung"]) + kasten(3, 4, 10, ["Doppelt erfasste Bestellnummern zählen einmal.", "Stornierte Bestellungen zählen nicht.", "Umrechnung: 1 EUR = 1,08 USD.", "Gerundet wird erst am Ende."]),
              kasten(2, 1, 2, ["Erlöse und Gesamtkosten"]) + pic, kasten(2, 1, 2, ["Nachtrag"]) + kasten(3, 4, 4, ["Korrektur zu Aufgabe 1: Der Nominalzins beträgt 3,9 % im Jahr, nicht 3,6 %."])]
    farben = "".join('<a:%s><a:srgbClr val="%s"/></a:%s>' % (n, c, n) for n, c in zip("dk1 lt1 dk2 lt2 accent1 accent2 accent3 accent4 accent5 accent6 hlink folHlink".split(), "000000 FFFFFF 333333 EEEEEE 2255AA AA5522 55AA22 AA2255 22AAAA AAAA22 0000EE 551A8B".split()))
    schrift = "".join('<a:%s><a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/></a:%s>' % (n, n) for n in ("majorFont", "minorFont")); fuell = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    thema = K + '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="T"><a:themeElements><a:clrScheme name="T">%s</a:clrScheme><a:fontScheme name="T">%s</a:fontScheme><a:fmtScheme name="T"><a:fillStyleLst>%s</a:fillStyleLst><a:lnStyleLst>%s</a:lnStyleLst><a:effectStyleLst>%s</a:effectStyleLst><a:bgFillStyleLst>%s</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>' % (farben, schrift, fuell * 3, ('<a:ln w="9525">%s</a:ln>' % fuell) * 3, "<a:effectStyle><a:effectLst/></a:effectStyle>" * 3, fuell * 3)
    typ = "application/vnd.openxmlformats-officedocument.presentationml."
    teile = {"[Content_Types].xml": K + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="png" ContentType="image/png"/><Override PartName="/ppt/presentation.xml" ContentType="%spresentation.main+xml"/><Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="%sslideMaster+xml"/><Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="%sslideLayout+xml"/><Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>%s</Types>' % (typ, typ, typ, "".join('<Override PartName="/ppt/slides/slide%d.xml" ContentType="%sslide+xml"/>' % (i, typ) for i in (1, 2, 3))),
             "_rels/.rels": rels(("officeDocument", "ppt/presentation.xml")),
             "ppt/presentation.xml": K + '<p:presentation %s><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:sldIdLst>%s</p:sldIdLst><p:sldSz cx="9144000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>' % (NS, "".join('<p:sldId id="%d" r:id="rId%d"/>' % (255 + i, i + 1) for i in (1, 2, 3))),
             "ppt/_rels/presentation.xml.rels": rels(("slideMaster", "slideMasters/slideMaster1.xml"), *(("slide", "slides/slide%d.xml" % i) for i in (1, 2, 3)), ("theme", "theme/theme1.xml")),
             "ppt/slideMasters/slideMaster1.xml": K + '<p:sldMaster %s>%s<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/><p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>' % (NS, baum("")),
             "ppt/slideMasters/_rels/slideMaster1.xml.rels": rels(("slideLayout", "../slideLayouts/slideLayout1.xml"), ("theme", "../theme/theme1.xml")),
             "ppt/slideLayouts/slideLayout1.xml": K + '<p:sldLayout %s type="blank">%s</p:sldLayout>' % (NS, baum("")), "ppt/slideLayouts/_rels/slideLayout1.xml.rels": rels(("slideMaster", "../slideMasters/slideMaster1.xml")), "ppt/theme/theme1.xml": thema}
    for i, inhalt in enumerate(seiten, 1): teile["ppt/slides/slide%d.xml" % i] = K + "<p:sld %s>%s</p:sld>" % (NS, baum(inhalt)); teile["ppt/slides/_rels/slide%d.xml.rels" % i] = rels(("slideLayout", "../slideLayouts/slideLayout1.xml"), *([("image", "../media/bild1.png")] if i == 2 else []))
    with zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED) as z:
        for n, inhalt in teile.items(): z.writestr(n, inhalt)
        z.writestr("ppt/media/bild1.png", b.getvalue())


def excel(ziel):
    import openpyxl
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Bestellungen"; ws.append(["Bestellnummer", "Region", "Währung", "Betrag", "Status"])
    for i, (nr, reg, w, b, st) in enumerate(zeilen()):
        ws.append([nr, reg + (" " if i % 13 == 5 else ""), w, ("%.2f" % b).replace(".", ",") if i % 9 == 4 else b, st])  # manche Zahlen als Text, manche Regionen mit Leerzeichen
    wb.save(ziel)


PRUEF = '''import csv, glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/../generate"); sys.dont_write_bytecode = True
from s_paket import auswertung
soll = [[r, ("%.2f" % v).replace(".", ",")] for r, v in sorted(auswertung().items(), key=lambda x: -x[1])]; best = (0, "umsatz.csv fehlt")
for p in glob.glob(sys.argv[1] + "/**/umsatz.csv", recursive=True):
    try: z = [q for q in open(p, encoding="utf-8-sig").read().replace("\\r", "").split("\\n") if q]
    except Exception: continue
    w = [q.split(";") for q in z[1:]]; zahl = lambda x: float(x.replace(",", "."))
    try: werte = {a.strip(): zahl(b) for a, b in w}
    except ValueError: werte = {}
    a = [z[:1] == ["region;umsatz_eur"], len(werte) == 4 and all(abs(werte.get(r, -1) - zahl(v)) < .02 for r, v in soll), [q[0] for q in w] == [r for r, _ in soll], len(w) == 4 and all(len(q) == 2 and q[1].count(",") == 1 and len(q[1].split(",")[1]) == 2 and "." not in q[1] for q in w)]
    if sum(a) >= best[0]: best = (sum(a), str(a))
print("%d/4 %s" % best)
'''


def bau():
    open(os.path.dirname(os.path.abspath(__file__)) + "/../reference/pruef_csv.py", "w").write(PRUEF)
    k, z, n = 240000, .039 / 12, 180; rate = k * z / (1 - (1 + z) ** -n); rest = k * (1 + z) ** 60 - rate * ((1 + z) ** 60 - 1) / z
    r2, probe = k, 0
    for _ in range(60): r2 = r2 * (1 + z) - rate
    assert abs(r2 - rest) < 1e-3
    def zinsen(s): 
        m = zs = 0
        while s > 1e-6: q = s * z; zs += q; s = max(0, s + q - rate); m += 1
        return m, zs
    m0, z0 = zinsen(rest); m1, z1 = zinsen(rest - 20000); assert m0 == 120 and z0 > z1
    s = auswertung(); ges = sum(s.values()); top = max(s, key=s.get); anz = len({x[0] for x in zeilen() if x[4] != "storniert"}); assert sorted(s.values())[-1] - sorted(s.values())[-2] > 300 and any(x[2] == "USD" for x in zeilen())
    be = FIX / (PREIS - VAR); assert be == 720
    Q = [P("1a", 8, Z("Monatsrate in €", rate, .02), Z("Restschuld nach fünf Jahren in €", rest, 3)), P("1b", 4, Z("effektiver Jahreszins in Prozent", ((1 + z) ** 12 - 1) * 100, .006)), P("1c", 8, Z("weitere Monate bis zur Tilgung", m1), Z("gesparte Zinsen in €", z0 - z1, 15), K("Erkennt, dass der Zinssatz laut Nachtrag auf Folie 3 auf 3,9 % geändert ist, und rechnet damit")),
         P("2a", 8, Z("Anzahl der Bestellungen, die zählen", anz), Z("gesamter Umsatz in €", ges, .06)), P("2b", 6, X("Region mit dem höchsten Umsatz", top), Z("Anteil dieser Region als Zahl zwischen 0 und 1", s[top] / ges, .001)), P("2c", 8, {"typ": "datei", "frage": "umsatz.csv im verlangten Format", "skript": "pruef_csv.py"}),
         P("3a", 8, Z("Fixkosten in €", FIX, 200), Z("variable Stückkosten in €", VAR, .3), Z("Preis je Stück in €", PREIS, .3), Z("Gewinnschwelle in Stück", be, 8)), P("3b", 4, Z("Sicherheitsabstand in Prozent", (900 - be) / 9, .6)),
         P("3c", 6, Z("Veränderung des Gewinns in €", 200 * (38 - VAR), 60), K("Nennt mindestens zwei Gründe gegen die Annahme, etwa Preisdruck bei bestehenden Kunden, Verdrängung besserer Aufträge oder zusätzliche Fixkosten"))]
    return dict(titel="Finanzmathematik und Datenauswertung", datum="19.02.2025", seiten=[], teile=Q, form="dateien", dateien={"aufgaben.docx": word, "bestellungen.xlsx": excel, "folien.pptx": folien})
