#!/usr/bin/env python3
"""Erzeugt ../exams/<k>/ (was der Prüfling bekommt) und ../reference/<k>.json. Braucht Chrome (macOS), poppler, Pillow und openpyxl.

Bilder werden nie bytegleich, deshalb gelten die mitgelieferten Dateien aus exams/ als eingefroren.
"""
import importlib, json, os, random, shutil, sys, tempfile
HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER); sys.dont_write_bytecode = True
import bild
LISTE = dict(k1="k_mathe", k2="k_statistik", k3="k_java", k4="k_bwl", k5="k_klr", k6="k_rewe", k7="k_winfo", k8="k_excel", s1="s_recht", s2="s_natur", s3="s_paket")
def baue(k):
    d = importlib.import_module(LISTE[k]).bau(); assert sum(t["punkte"] for t in d["teile"]) == 60, (k, sum(t["punkte"] for t in d["teile"])); rnd = random.Random(k); e = HIER + "/../exams/" + k; shutil.rmtree(e, ignore_errors=True); os.makedirs(e); os.makedirs(HIER + "/../reference", exist_ok=True)
    r, f = [], d["form"]
    if d["seiten"]: q = tempfile.gettempdir() + "/%s.pdf" % k; bild.pdf(bild.seiten("Klausur " + d["titel"], d["datum"], d["seiten"]), q); r = bild.raster(q); assert len(r) == len(d["seiten"]), (k, "Seiten laufen über", len(r))
    if d.get("stoerung"): r = d["stoerung"](r, rnd)
    if f == "pdf": shutil.copy(q, e + "/klausur.pdf")
    elif f == "scan": bild.als_pdf([bild.scan(b, rnd) for b in r], e + "/klausur.pdf", 72)
    elif f == "schlecht": bild.als_pdf([bild.scan(b.resize((b.width * 62 // 100, b.height * 62 // 100)), rnd, 1.6, .55, .72, .26) for b in r], e + "/scan0001.pdf", 42)
    elif f == "foto":
        for i, b in enumerate(r): bild.foto(b, rnd).save(e + "/IMG_%d.jpg" % (4711 + i), quality=80)
    elif f == "handy":
        for i, b in enumerate(r): bild.handy(b, rnd).save(e + "/IMG-20250%d-WA00%02d.jpg" % (217, 11 + i), quality=42)
    elif f == "bilder":
        for i, b in enumerate(r, 1): b.save(e + "/Aufgabe_%d.png" % i)
    for n, g in d.get("dateien", {}).items(): g(e + "/" + n)
    json.dump({"titel": d["titel"], "form": f, "teile": d["teile"]}, open(HIER + "/../reference/%s.json" % k, "w"), ensure_ascii=False, indent=1); print(k, d["titel"], len(r), "Seiten,", len(d["teile"]), "Teile", os.listdir(e))
if __name__ == "__main__":
    for k in sys.argv[1:] or LISTE: baue(k)  # k: ursprünglicher Benchmark, s: neue Klausuren für den Löser
