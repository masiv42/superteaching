from bild import achsen
import math, statistics, itertools
def Z(frage, soll, tol=.011, betrag=False): return {"typ": "zahl", "frage": frage, "soll": round(abs(float(soll)) if betrag else float(soll), 6), "tol": tol, "betrag": betrag}
def X(frage, *soll): return {"typ": "text", "frage": frage, "soll": [str(s) for s in soll]}
def K(text, luecke=False): return {"typ": "kriterium", "frage": text, "luecke": luecke}
def J(test): return {"typ": "java", "frage": test}
def P(marke, punkte, *pr, **k): return dict(marke=marke, punkte=punkte, pruefungen=list(pr), **k)
def T(kopf, zeilen, stil=""): return "<table %s><tr>%s</tr>%s</table>" % (stil, "".join("<th>%s</th>" % x for x in kopf), "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % str(x).replace("-", "−") for x in z) for z in zeilen))
def kasten(x, y, w, titel, *fächer, kursiv=False, stereo="", doppelt=False):
    """UML-Klasse oder Entität; fächer sind Listen von Zeilen."""
    h = (30 if stereo else 20) + sum(6 + 13 * len(f) for f in fächer); o = "<rect x=%d y=%d width=%d height=%d fill=white stroke=#111 stroke-width=1.2 />" % (x, y, w, h)
    if doppelt: o += "<rect x=%d y=%d width=%d height=%d fill=none stroke=#111 stroke-width=1 />" % (x - 3, y - 3, w + 6, h + 6)
    if stereo: o += "<text x=%d y=%d font-size=9.5 text-anchor=middle>«%s»</text>" % (x + w / 2, y + 11, stereo)
    yy = y + (24 if stereo else 14); o += "<text x=%d y=%d font-size=11 font-weight=bold text-anchor=middle %s>%s</text>" % (x + w / 2, yy, "font-style=italic" if kursiv else "", titel); yy += 6
    for f in fächer:
        o += "<line x1=%d y1=%d x2=%d y2=%d stroke=#111 />" % (x, yy, x + w, yy)
        for z in f: yy += 13; o += "<text x=%d y=%d font-size=9.6>%s</text>" % (x + 5, yy - 1, z)
        yy += 6
    return o
def linie(*p, strich="", ende=""): return "<path d='M%s' fill=none stroke=#111 stroke-width=1.2 %s %s />" % ("L".join("%g %g" % q for q in p), "stroke-dasharray='5 4'" if strich else "", "marker-end='url(#%s)'" % ende if ende else "")
def txt(x, y, t, g=9.8, a="start", s=""): return "<text x=%g y=%g font-size=%g text-anchor=%s %s>%s</text>" % (x, y, g, a, s, t)
MARKER = "<defs><marker id=erbt markerWidth=14 markerHeight=14 refX=12 refY=6 orient=auto><path d='M0 0L12 6L0 12Z' fill=white stroke=#111 /></marker><marker id=pfeil markerWidth=10 markerHeight=10 refX=8 refY=4 orient=auto><path d='M0 0L8 4L0 8Z' fill=#111 /></marker></defs>"
def svg(w, h, i): return "<svg width=%d height=%d viewBox='0 0 %d %d'>%s%s</svg>" % (w, h, w, h, MARKER, i)
def hand(t, x=20, r=-1.5): return "<p class=hand style='margin:4mm 0 0 %dmm;transform:rotate(%sdeg)'>%s</p>" % (x, r, t)
def fleck(mm=19): return "<span style='position:relative;display:inline-block;width:%dmm;height:4mm'><svg width=120 height=74 style='position:absolute;left:-7mm;top:-8mm' viewBox='0 0 120 74'><path d='M14 40C8 18 34 6 60 9C92 4 112 20 107 41C110 62 80 70 56 66C30 71 16 60 14 40Z' fill='#6b4a2b'/><path d='M22 40C18 24 40 14 60 16C84 12 101 24 98 40C98 56 76 62 56 59C36 62 24 54 22 40Z' fill='#5a3c21'/></svg></span>" % mm
def euro(v): return "{:,.0f}".format(v).replace(",", ".")
