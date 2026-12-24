"""HTML -> PDF -> Scan oder simuliertes Handyfoto. Keine Metadaten, keine Textebene bei Bildern."""
import glob, io, os, random, subprocess, tempfile
try: from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter
except ImportError: Image = None  # nur zum Erzeugen der Fotos nötig, nicht zum Bewerten
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CSS = """@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;font:11.5pt/1.42 'Times New Roman',serif;color:#111}
.s{width:210mm;height:297mm;padding:17mm 19mm 14mm;page-break-after:always;position:relative;overflow:hidden}.s:last-child{page-break-after:auto}
h1{font-size:15pt;margin:0 0 2mm}h2{font-size:12.5pt;margin:5mm 0 1.5mm}p{margin:1.6mm 0}svg{max-width:100%}table{border-collapse:collapse;margin:2mm 0}td,th{border:.3mm solid #222;padding:.9mm 2.2mm;text-align:right;font-size:10.5pt}
td:first-child,th:first-child{text-align:left}.kopf{border:.3mm solid #222;padding:2mm 3mm;font-size:10pt;margin-bottom:3mm}.fuss{position:absolute;bottom:7mm;left:19mm;right:19mm;font-size:9pt;display:flex;justify-content:space-between}
.hand{font-family:'Bradley Hand';font-weight:bold;color:#1b2f8a;font-size:14pt}.weg{text-decoration:line-through;text-decoration-color:#1b2f8a;text-decoration-thickness:.6mm}pre{font:9.6pt/1.3 Menlo,monospace;margin:2mm 0;white-space:pre-wrap}.p{float:right;font-size:10.5pt}svg text{font-family:Arial,sans-serif}"""


def seiten(fach, code, liste, zeit=90, punkte=60, hilfe="Taschenrechner, eine beidseitig beschriebene DIN-A4-Seite"):
    k = "<h1>%s</h1><div class=kopf>Fakultät für Wirtschaft und Informatik &nbsp;·&nbsp; Klausur vom %s &nbsp;·&nbsp; Bearbeitungszeit %d Minuten &nbsp;·&nbsp; %d Punkte<br>Hilfsmittel: %s. Der Rechenweg muss erkennbar sein. Name: ________________ Matrikelnr.: ____________</div>" % (fach, code, zeit, punkte, hilfe)
    return "<!doctype html><html lang=de><meta charset=utf-8><title>Klausur</title><style>%s</style><body>%s</body></html>" % (CSS, "".join("<div class=s>%s%s<div class=fuss><span>%s</span><span>Seite %d von %d</span></div></div>" % (k if i == 1 else "", t, fach, i, len(liste)) for i, t in enumerate(liste, 1)))


def pdf(html, ziel):
    with tempfile.TemporaryDirectory() as t:
        open(t + "/x.html", "w", encoding="utf-8").write(html)
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--user-data-dir=" + t + "/p", "--print-to-pdf=" + ziel, "file://" + t + "/x.html"], check=True, capture_output=True, timeout=90)


def raster(pdfdatei, dpi=170):
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["pdftoppm", "-r", str(dpi), "-png", pdfdatei, t + "/s"], check=True); return [Image.open(p).convert("RGB").copy() for p in sorted(glob.glob(t + "/s*.png"))]


def rauschen(b, staerke, rnd):
    n = Image.frombytes("L", b.size, rnd.randbytes(b.size[0] * b.size[1])).filter(ImageFilter.GaussianBlur(.6)); n = n.point(lambda v: 128 + int((v - 128) * staerke)); return ImageChops.add(b, Image.merge("RGB", (n,) * 3), 1, -128)


def scan(b, rnd, grad=.8, unschaerfe=.5, kontrast=1.0, rausch=.18):
    b = b.rotate(rnd.uniform(-grad, grad), Image.BICUBIC, fillcolor=(246, 246, 244)).convert("L").convert("RGB").filter(ImageFilter.GaussianBlur(unschaerfe)); b = ImageEnhance.Contrast(b).enhance(kontrast); return rauschen(b, rausch, rnd)


def koeff(von, nach):
    """Perspektive ohne numpy: 8x8-Gleichungssystem nach Gauß."""
    m = []
    for (x, y), (u, v) in zip(nach, von): m += [[x, y, 1, 0, 0, 0, -u * x, -u * y, u], [0, 0, 0, x, y, 1, -v * x, -v * y, v]]
    for i in range(8):
        p = max(range(i, 8), key=lambda r: abs(m[r][i])); m[i], m[p] = m[p], m[i]; d = m[i][i]; m[i] = [q / d for q in m[i]]
        for r in range(8):
            if r != i: f = m[r][i]; m[r] = [a - f * c for a, c in zip(m[r], m[i])]
    return [r[8] for r in m]


def foto(b, rnd, schief=.07, drehung=4, unschaerfe=.7, breite=1500):
    w, h = b.size; W, H = int(w * 1.22), int(h * 1.18); j = lambda: rnd.uniform(0, schief)
    ecken = [(W * (.07 + j()), H * (.05 + j())), (W * (.93 - j()), H * (.05 + j())), (W * (.95 - j() * .5), H * (.95 - j() * .5)), (W * (.05 + j() * .5), H * (.95 - j() * .5))]
    k = koeff([(0, 0), (w, 0), (w, h), (0, h)], ecken); tisch = Image.new("RGB", (W, H), (112, 84, 60)); tisch = rauschen(tisch, .15, rnd)
    maske = Image.new("L", (w, h), 255).transform((W, H), Image.PERSPECTIVE, k, Image.BICUBIC, fillcolor=0); tisch.paste(b.transform((W, H), Image.PERSPECTIVE, k, Image.BICUBIC), (0, 0), maske)
    licht = Image.new("L", (16, 16)); a, c = rnd.uniform(-1, 1), rnd.uniform(-1, 1); licht.putdata([int(205 + 24 * (a * (x - 8) / 8 + c * (y - 8) / 8)) for y in range(16) for x in range(16)]); licht = licht.resize((W, H), Image.BICUBIC)
    t = ImageChops.multiply(tisch, Image.merge("RGB", (licht, licht.point(lambda v: int(v * .97)), licht.point(lambda v: int(v * .90))))).rotate(rnd.uniform(-drehung, drehung), Image.BICUBIC, fillcolor=(95, 72, 52)).filter(ImageFilter.GaussianBlur(unschaerfe)); return rauschen(t.resize((breite, int(H * breite / W)), Image.LANCZOS), .1, rnd)


def handy(b, rnd):
    """Messenger-Foto: schräg, Schlagschatten, leichte Verwacklung, auf 1000 px verkleinert."""
    f = foto(b, rnd, .085, 6, .8, 1500); w, h = f.size; m = Image.new("L", (w, h), 255); d = ImageDraw.Draw(m); x = rnd.uniform(.25, .7) * w; d.polygon([(x, 0), (w, 0), (w, h * rnd.uniform(.4, .9)), (x + .2 * w, h)], fill=int(rnd.uniform(118, 150))); m = m.filter(ImageFilter.GaussianBlur(45)); f = ImageChops.multiply(f, Image.merge("RGB", (m,) * 3))
    k = [0] * 25; [k.__setitem__(i * 5 + (i if rnd.random() < 2 else 2), 1) for i in range(1, 4)]; f = f.filter(ImageFilter.Kernel((5, 5), k, 3)); return rauschen(f.resize((1000, int(h * 1000 / w)), Image.LANCZOS), .16, rnd)


def als_pdf(bilder, ziel, q=70):
    l = []
    for b in bilder: p = io.BytesIO(); b.save(p, "JPEG", quality=q); l.append(Image.open(p))
    l[0].save(ziel, save_all=True, append_images=l[1:], resolution=150)


def achsen(w, h, xm, ym, xs, ys, xl, yl, inhalt, rand=46):
    """SVG-Koordinatensystem mit Gitter. inhalt bekommt X(), Y()."""
    X = lambda v: rand + (w - rand - 14) * v / xm; Y = lambda v: h - 34 - (h - 50) * v / ym; o = []
    for i in range(int(round(xm / xs)) + 1): o.append("<line x1=%f y1=%f x2=%f y2=%f stroke=#bbb stroke-width=.6 /><text x=%f y=%f font-size=9.5 text-anchor=middle>%s</text>" % (X(i * xs), Y(0), X(i * xs), Y(ym), X(i * xs), h - 21, ("%g" % round(i * xs, 6)).replace(".", ",")))
    for i in range(int(round(ym / ys)) + 1): o.append("<line x1=%f y1=%f x2=%f y2=%f stroke=#bbb stroke-width=.6 /><text x=%f y=%f font-size=9.5 text-anchor=end>%s</text>" % (X(0), Y(i * ys), X(xm), Y(i * ys), rand - 5, Y(i * ys) + 3, ("%g" % round(i * ys, 6)).replace(".", ",")))
    return "<svg width=%d height=%d viewBox='0 0 %d %d'>%s<path d='M%f %fV%fH%f' fill=none stroke=#111 stroke-width=1.4 /><text x=%f y=%f font-size=10.5 text-anchor=end>%s</text><text x=4 y=11 font-size=10.5>%s</text>%s</svg>" % (w, h, w, h, "".join(o), X(0), Y(ym), Y(0), X(xm), X(xm), h - 6, xl, yl, inhalt(X, Y))
