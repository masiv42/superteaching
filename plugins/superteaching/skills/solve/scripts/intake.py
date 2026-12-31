#!/usr/bin/env python3
"""Read task files of any kind completely and list every part, so that nothing is overlooked.

  python3 intake.py FILE_OR_FOLDER... [--out FOLDER]

Reads PDF, photos, scans, screenshots, Word, PowerPoint, Excel, CSV and text. Writes to the output folder:
  text.md         everything readable, with file and page
  inventory.json  parts with points, for check.py
Pages that have to be looked at are listed as images. Only the standard library is required. poppler (PDF) and the
macOS command line tools (straighten photos, read text in images) are used if they are there.
"""
import argparse
import csv
import hashlib
import io
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import xml.parsers.expat
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
IMAGES = (".jpg", ".jpeg", ".png", ".heic", ".webp", ".tif", ".tiff", ".gif", ".bmp")
TEXTS = (".txt", ".md", ".html", ".htm", ".tex", ".py", ".java", ".sql", ".js", ".ts", ".c", ".cpp", ".cs", ".r", ".json", ".xml", ".ipynb")
MAX_BYTES, MAX_IMAGES, MAX_CELLS, MAX_LETTERS = 60_000_000, 40, 3000, 300_000


class Unreadable(Exception):
    pass


def run(cmd, seconds=60):
    return subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace", timeout=seconds)


def natural(path):
    return [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)", path)]


# ---------- Office files

class Package:
    """A docx, pptx or xlsx: a zip with XML inside."""

    def __init__(self, path):
        try:
            self.zip = zipfile.ZipFile(path)
        except (zipfile.BadZipFile, OSError):
            raise Unreadable("damaged, password protected or not an Office file")
        self.names, self.left = self.zip.namelist(), 3 * MAX_BYTES

    def data(self, name):
        size = self.zip.getinfo(name).file_size
        self.left -= size
        if size > MAX_BYTES or self.left < 0:
            raise Unreadable("%s is unusually large" % name)
        return self.zip.read(name)

    def xml(self, name):
        if name not in self.names:
            return None
        def refuse(*_):  # Office files have no document type. With one, entities could blow up the text
            raise Unreadable("%s contains a document type" % name)
        data, guard = self.data(name), xml.parsers.expat.ParserCreate()
        guard.StartDoctypeDeclHandler = refuse
        try:
            guard.Parse(data, True)
            return ET.fromstring(data)
        except (ET.ParseError, xml.parsers.expat.ExpatError) as e:
            raise Unreadable("%s: %s" % (name, e))

    def links(self, name):
        """Relationship id -> (type, target) of one part."""
        folder, base = name.rsplit("/", 1)
        root, found = self.xml("%s/_rels/%s.rels" % (folder, base)), {}
        for r in root if root is not None else ():
            target = r.get("Target", "")
            found[r.get("Id")] = r.get("Type", "").rsplit("/", 1)[-1], target.lstrip("/") if target.startswith("/") else posixpath.normpath(folder + "/" + target)
        return found


def tag(e):
    return e.tag.rsplit("}", 1)[-1]


def attribute(e, name):
    return next((v for k, v in e.attrib.items() if k.rsplit("}", 1)[-1] == name), None)


def table(rows):
    if not rows:
        return ""
    width = max(map(len, rows))
    lines = ["| " + " | ".join(str(c).replace("\n", " ").replace("|", "\\|") for c in r + [""] * (width - len(r))) + " |" for r in rows]
    return "\n".join([lines[0], "|" + "---|" * width] + lines[1:])


def formula(e):
    """Fractions, powers and roots of Word and PowerPoint in one line. Reading only the letters would turn (a + b) / 2 into a + b2."""
    kind, parts, signs = tag(e), {}, {}
    for x in e:  # every part once, otherwise nested formulas take twice as long with every level
        if tag(x) == kind + "Pr":
            signs = {tag(y): attribute(y, "val") for y in x}
        elif tag(x) != "mr":
            parts.setdefault(tag(x), []).append(word_text(x).strip())
    part = lambda name: "".join(parts.get(name, ()))
    group = lambda text: text if re.fullmatch(r"\w*", text) else "(%s)" % text
    low, high = (mark + group(part(name)) if part(name) else "" for mark, name in (("_", "sub"), ("^", "sup")))
    if kind == "f":
        return "%s/%s" % tuple(x if re.fullmatch(r"\w*(_\w+)?", x) else "(%s)" % x for x in (part("num"), part("den")))
    if kind == "rad":
        return "%s√%s" % (part("deg"), group(part("e")))
    if kind == "d":
        return (signs.get("begChr", "(") or "") + (signs.get("sepChr", "|") or "").join(parts.get("e", ())) + (signs.get("endChr", ")") or "")
    if kind == "nary":
        return "%s%s%s %s" % (signs.get("chr", "∫"), low, high, part("e"))
    if kind == "func":
        return part("fName") + (part("e") if part("e").startswith("(") else "(%s)" % part("e"))
    if kind in ("bar", "acc"):
        return part("e") + (signs.get("chr", "\u0302") if kind == "acc" else "\u0304")
    if kind in ("limLow", "limUpp"):
        return part("e") + ("_" if kind == "limLow" else "^") + group(part("lim"))
    if kind == "m":
        return "[%s]" % "; ".join(", ".join(word_text(x) for x in row if tag(x) == "e") for row in e if tag(row) == "mr")
    return part("e") + low + high  # sSub, sSup, sSubSup


def word_text(e):
    out = ""
    for x in e:
        t = tag(x)
        if t in ("f", "rad", "d", "nary", "func", "bar", "acc", "limLow", "limUpp", "m", "sSub", "sSup", "sSubSup") and x.tag.split("}")[0].endswith("/math"):
            out += formula(x)
        elif t == "t":
            out += x.text or ""
        elif t == "tab":
            out += "\t"
        elif t in ("br", "cr"):
            out += "\n"
        elif t == "del":
            gone = "".join(y.text or "" for y in x.iter() if tag(y) == "delText")
            out += "[deleted in track changes: %s]" % gone if gone.strip() else ""
        elif t in ("footnoteReference", "endnoteReference"):
            out += "[note %s]" % attribute(x, "id")
        elif t not in ("pPr", "rPr", "instrText", "Fallback"):
            out += word_text(x)
    return out


def word_blocks(e):
    for x in e:
        t = tag(x)
        if t == "p":
            style = next((attribute(y, "val") or "" for y in x.iter() if tag(y) == "pStyle"), "")
            text = word_text(x)
            if text.strip():
                yield ("## " if re.match(r"(?i)heading|berschrift|title|titel", style) else "") + text
        elif t == "tbl":
            yield table([["\n".join(word_blocks(c)) for c in row if tag(c) == "tc"] for row in x if tag(row) == "tr"])
        elif t in ("oMath", "oMathPara"):
            yield word_text(x)
        elif t in ("sdt", "sdtContent", "body", "ins"):
            yield from word_blocks(x)


def read_word(path, job):
    p = Package(path)
    root = p.xml("word/document.xml")
    if root is None:
        raise Unreadable("no text inside")
    text = "\n\n".join(b for e in root for b in word_blocks(e))
    for part, title in (("footnotes", "note"), ("endnotes", "note"), ("comments", "comment")):
        extra = p.xml("word/%s.xml" % part)
        for n in extra if extra is not None else ():
            content = "\n".join(word_blocks(n)).strip()
            if content:
                text += "\n\n[%s %s] %s" % (title, attribute(n, "id"), content)
                if title == "comment":
                    job.warnings.append("%s has a comment: %s" % (job.name, content[:120]))
    if "[deleted in track changes" in text:
        job.warnings.append("%s has tracked changes, the current text counts" % job.name)
    for name in sorted((n for n in p.names if n.startswith("word/media/")), key=natural):
        job.picture(p, name, "picture in %s" % job.name)
    return [("", text)]


def read_slides(path, job):
    p, pages = Package(path), []
    paragraphs = lambda e: "\n".join(t for t in (word_text(x) for x in e.iter() if tag(x) == "p") if t.strip())
    order = sorted((n for n in p.names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)), key=natural)
    deck = p.xml("ppt/presentation.xml")
    if deck is not None:  # the order on screen, file numbers can differ
        links = p.links("ppt/presentation.xml")
        shown = [links.get(attribute(x, "id") if ":" in str(attribute(x, "id")) else next((v for k, v in x.attrib.items() if k.endswith("}id")), None), ("", ""))[1] for x in deck.iter() if tag(x) == "sldId"]
        order = [n for n in shown if n in p.names] or order
    for number, name in enumerate(order, 1):
        root, text = p.xml(name), []
        number = number if deck is not None else int(re.search(r"\d+", name)[0])
        for x in root.iter():
            if tag(x) == "tbl":
                text.append(table([[paragraphs(c) for c in row if tag(c) == "tc"] for row in x if tag(row) == "tr"]))
        inside = {id(y) for x in root.iter() if tag(x) == "tbl" for y in x.iter()}
        text.insert(0, "\n".join(t for t in (word_text(x) for x in root.iter() if tag(x) == "p" and id(x) not in inside) if t.strip()))
        for kind, target in p.links(name).values():
            if kind == "notesSlide" and target in p.names:
                notes = paragraphs(p.xml(target))
                if notes.strip():
                    text.append("[speaker notes] " + notes)
            elif kind == "image" and target in p.names:
                job.picture(p, target, "slide %d of %s" % (number, job.name))
            elif kind == "chart" and target in p.names:
                text.append("[chart data] " + "; ".join("%s: %s" % (tag(s), ", ".join(v.text or "" for v in s.iter() if tag(v) == "v")) for s in p.xml(target).iter() if tag(s) in ("cat", "val", "xVal", "yVal")))
        hidden = root.get("show") == "0"
        if hidden:
            job.warnings.append("slide %d of %s is hidden" % (number, job.name))
        pages.append(("slide %d%s" % (number, " (hidden)" if hidden else ""), "\n\n".join(t for t in text if t)))
    if not pages:
        raise Unreadable("no slides inside")
    return pages


def read_sheet(path, job):
    p = Package(path)
    book = p.xml("xl/workbook.xml")
    if book is None:
        raise Unreadable("no worksheets inside")
    shared = ["".join(t.text or "" for t in si.iter() if tag(t) == "t")[:500] for si in (p.xml("xl/sharedStrings.xml") if "xl/sharedStrings.xml" in p.names else ())]
    links, pages, left, letters = p.links("xl/workbook.xml"), [], MAX_CELLS, MAX_LETTERS
    for sheet in (x for x in book.iter() if tag(x) == "sheet"):
        title, target = str(sheet.get("name"))[:60], links.get(next((v for k, v in sheet.attrib.items() if k.endswith("}id")), None), ("", ""))[1]
        if target not in p.names:
            continue
        if sheet.get("state") in ("hidden", "veryHidden"):
            job.warnings.append("sheet %s of %s is hidden" % (title, job.name))
        rows, texts, errors, hidden, cells = [], [], [], [], 0
        for row in (x for x in p.xml(target).iter() if tag(x) == "row"):
            if row.get("hidden") in ("1", "true"):
                hidden.append(row.get("r", "?")[:12])
            line = []
            for c in (x for x in row if tag(x) == "c"):
                cells += 1
                kind, ref = c.get("t"), c.get("r", "")[:12]
                value = next((x.text or "" for x in c if tag(x) == "v"), "")
                formula = next((x.text or "" for x in c if tag(x) == "f"), "")
                if kind == "s" and value.isdigit() and int(value) < len(shared):
                    value = shared[int(value)]
                elif kind == "inlineStr":
                    value = "".join(t.text or "" for t in c.iter() if tag(t) == "t")
                if kind in ("s", "inlineStr", "str") and not formula and re.fullmatch(r"\s*[-+]?\d[\d.,]*\s*", value):
                    texts.append(ref)
                if kind == "e":
                    errors.append("%s %s" % (ref, value[:60]))
                if (value or formula) and len(line) < left and letters > 0:
                    line.append("%s: %s%s" % (ref, value[:500], " (=%s)" % formula[:500] if formula else ""))
                    letters -= len(line[-1]) + 2
            if line:
                rows.append("; ".join(line))
                left -= len(line)
        where = "sheet %s of %s" % (title, job.name)
        for found, message in ((texts, "numbers stored as text"), (errors, "error values"), (hidden, "hidden rows")):
            if found:
                job.warnings.append("%s: %s: %s%s" % (where, message, ", ".join(found[:12]), " and %d more" % (len(found) - 12) if len(found) > 12 else ""))
        note = "" if left > 0 and letters > 0 else "\n[cut off, %d cells in this sheet, evaluate the file with Python]" % cells
        pages.append(("sheet " + title, "\n".join(rows) + note))
    return pages


# ---------- plain files

def decode(data):
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            pass
    return data.decode("utf-8", "replace")


def read_plain(path, job):
    if os.path.getsize(path) > MAX_BYTES:
        raise Unreadable("unusually large")
    with open(path, "rb") as f:
        return [("", decode(f.read()))]


def read_csv(path, job):
    text = read_plain(path, job)[0][1]
    try:
        separator = csv.Sniffer().sniff(text[:5000], ";,\t|").delimiter
    except csv.Error:
        separator = ";" if text[:2000].count(";") > text[:2000].count(",") else ","
    rows = [r for r in csv.reader(io.StringIO(text), delimiter=separator) if r]
    job.info.append("%s: %d data rows, separator %r, columns: %s" % (job.name, max(len(rows) - 1, 0), separator, ", ".join(rows[0][:20]) if rows else "none"))
    return [("", table([r[:30] for r in rows[:200]]) + ("\n[first 200 of %d rows, evaluate the file with Python]" % (len(rows) - 1) if len(rows) > 201 else ""))]


def read_other(path, job):
    kind = os.path.splitext(path)[1].lower()[1:]
    with open(path, "rb") as f:
        start = f.read(8)
    if not start.startswith({"doc": b"\xd0\xcf\x11\xe0", "odt": b"PK", "rtf": b"{\\rtf"}[kind]):
        raise Unreadable("the content is not %s" % kind)
    if not shutil.which("textutil"):
        raise Unreadable("convert it to PDF or docx first")
    return [("", run(["textutil", "-format", kind, "-noload", "-convert", "txt", "-stdout", path]).stdout)]


# ---------- pages that are pictures

def vision_program():
    source = HERE + "/vision.swift"
    if sys.platform != "darwin" or not shutil.which("swiftc") or not os.path.isfile(source):
        return None
    with open(source, "rb") as f:
        name = "vision-" + hashlib.sha256(f.read()).hexdigest()[:16]
    folder = os.path.expanduser("~/Library/Caches/superteaching")
    program = folder + "/" + name
    if not os.path.isfile(program):
        os.makedirs(folder, mode=0o700, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder) as t:
            if run(["swiftc", "-O", source, "-o", t + "/v"], 160).returncode:
                return None
            os.replace(t + "/v", program)
    return program


def look(images, out):
    """Straighten photos and read their text. Returns {path: (path to look at, text, unsure lines, straightened)}."""
    found = {i: (i, "", 0, False) for i in images}
    try:
        program = vision_program() if images else None
        if program:
            pairs = [x for n, i in enumerate(images, 1) for x in (i, "%s/%02d-%s.jpg" % (out, n, re.sub(r"[^\w-]+", "_", os.path.splitext(os.path.basename(i))[0])))]
            for line in run([program] + pairs, 150).stdout.splitlines():
                d = json.loads(line)
                found[d["in"]] = d["out"], d["text"], d["unsure"], d["straightened"]
        elif shutil.which("tesseract"):
            for i in images:
                found[i] = i, run(["tesseract", i, "-", "-l", "deu+eng"]).stdout or run(["tesseract", i, "-"]).stdout, 0, False
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return found


def read_pdf(path, job):
    if not shutil.which("pdfinfo") or not shutil.which("pdftotext") or not shutil.which("pdftoppm"):
        job.info.append('%s: poppler is not installed, open the file with the Read tool instead (pages="1-20" and so on, every page)' % job.name)
        return [("", "")]
    r = run(["pdfinfo", path])
    count = re.search(r"^Pages:\s+(\d+)", r.stdout, re.M)
    if not count:
        raise Unreadable("password protected" if "assword" in r.stderr else "damaged PDF")
    count = int(count[1])
    texts = (run(["pdftotext", "-layout", "-enc", "UTF-8", path, "-"]).stdout.split("\f") + [""] * count)[:count]
    area = {}
    for line in run(["pdfimages", "-list", path]).stdout.splitlines()[2:]:
        f = line.split()
        try:
            area[int(f[0])] = area.get(int(f[0]), 0) + int(f[3]) / float(f[12]) * int(f[4]) / float(f[13])
        except (ValueError, IndexError, ZeroDivisionError):
            pass
    pages = []
    for number, text in enumerate(texts, 1):
        letters = len(re.sub(r"\s", "", text))
        scanned = letters < 40 or area.get(number, 0) > 25 and letters < 300
        if scanned or area.get(number, 0) > 4 or re.search(r"(?i)\b(abb\.|abbildung|figure|fig\.|diagramm?|skizze|graph)", text):
            if len(job.images) < MAX_IMAGES:
                target = "%s/%s-page%03d" % (job.out, job.stem, number)
                run(["pdftoppm", "-r", "170", "-png", "-singlefile", "-f", str(number), "-l", str(number), path, target])
                if os.path.isfile(target + ".png"):
                    job.images.append((target + ".png", "page %d of %s%s" % (number, job.name, "" if scanned else ", has a figure"), len(pages) if scanned else None))
            else:
                job.warnings.append("page %d of %s was not rendered, open it with the Read tool" % (number, job.name))
        pages.append(("page %d" % number, text.rstrip()))
    job.info.append("%s: %d pages" % (job.name, count))
    return pages


def read_image(path, job):
    if path.lower().endswith(".heic") and shutil.which("sips"):  # the Read tool cannot open HEIC
        target = "%s/%s.jpg" % (job.out, job.stem)
        if run(["sips", "-s", "format", "jpeg", path, "--out", target]).returncode == 0:
            path = target
    job.images.append((path, job.name, 0))
    return [("", "")]


class Job:
    """One input file."""

    def __init__(self, path, number, out):
        self.path, self.name, self.out = path, os.path.basename(path), out
        self.stem = "%02d-%s" % (number, re.sub(r"[^\w-]+", "_", os.path.splitext(self.name)[0]))
        self.images, self.warnings, self.info, self.pages, self.error = [], [], [], [], ""

    def picture(self, package, name, where):
        try:
            data = package.data(name) if len(self.images) < MAX_IMAGES else None
        except Unreadable:
            data = None
        if data is None:  # the text is still worth reading
            note = "%s has more pictures than could be shown, look at the original" % self.name
            self.warnings += [note] if note not in self.warnings else []
            return
        target = "%s/%s-%s" % (self.out, self.stem, re.sub(r"[^\w.-]+", "_", os.path.basename(name)))
        with open(target, "wb") as f:
            f.write(data)
        if name.lower().endswith(IMAGES):
            self.images.append((target, where, None))
        else:
            self.warnings.append("%s: drawing %s cannot be shown, export the page as PDF" % (where, os.path.basename(name)))

    def read(self):
        ending = os.path.splitext(self.name)[1].lower()
        reader = {".pdf": read_pdf, ".docx": read_word, ".docm": read_word, ".pptx": read_slides, ".pptm": read_slides, ".xlsx": read_sheet, ".xlsm": read_sheet, ".csv": read_csv, ".tsv": read_csv,
                  ".doc": read_other, ".odt": read_other, ".rtf": read_other}.get(ending) or (read_image if ending in IMAGES else read_plain if ending in TEXTS else None)
        try:
            if not reader:
                raise Unreadable("unknown file type")
            self.pages = reader(self.path, self)
        except (Unreadable, OSError, KeyError, ValueError, RuntimeError, NotImplementedError, zipfile.BadZipFile, subprocess.SubprocessError) as e:
            self.error = str(e) or type(e).__name__


# ---------- what does the sheet ask for?

POINTS = r"(\d+(?:[.,]\d+)?)\s*(?:Punkte?n?|Pkt\.?|Pt\.?|P\.?|marks?|points?|pts\.?|credits?)(?!\w)"
MAIN = re.compile(r"^[\s#*_>]*(?:Aufgabe|Aufg\.|Übung|Task|Exercise|Problem|Question|Frage|Case|Fall)\s*(?:Nr\.\s*)?(\d{1,2})(?![\d.,]*\d)\b(.*)", re.I)
SUB = re.compile(r"^[\s*_]*\(?([a-z])\)[\s*_]*(.*)")
DOTTED = re.compile(r"^[\s#*_]*(\d{1,2}\.\d{1,2})[.):]?\s+(\S.*)")
NUMBERED = re.compile(r"^[\s*_]*(\d{1,2})[.)]\s+(\S.*)")
CHOICE = re.compile(r"multiple.choice|ankreuz|kreuzen sie|welche der folgenden|welche aussage|which of the following|tick ", re.I)
FIX = re.compile(r"korrektur\s*(?:zu\b|gilt|[:!])|korrigiert:|druckfehler|nachtrag|errat(?:um|a)\b|\bstatt\b.{0,15}\d|\d.{0,18}[,;(]?\s*\bnicht\b\s*(?:mehr\s*)?\d|correction|corrigend|instead of \d|should (?:be|read)|^\W*(?:zu\s+)?aufg\.\s*\d", re.I)
SOURCE = re.compile(r"\b(Anlage|Anhang|Abbildung|Abb\.|Tabelle|Appendix|Figure|Fig\.|Table|Exhibit|Folie|Material)\s+(\d{1,2}|(?<=(?:pendix|xhibit)\s)[A-Z])\b")


def number(text):
    m = re.search(POINTS, text)
    return float(m[1].replace(",", ".")) if m else None


def inventory(pages):
    """Find tasks and parts line by line. Returns parts, printed totals, lines that look like corrections
    and {file: task number} where a known number starts again, probably another sheet."""
    lines = [(where, line, job) for where, text, job in pages for line in text.replace("[unsure] ", "").replace("₽", "P").splitlines()]
    named = any(MAIN.match(line) for _, line, _ in lines)
    tasks, current, sheet, fixes, again, mentioned = [], None, None, [], {}, None
    for where, line, job in lines:
        if FIX.search(line) and len(line) < 220 and not SUB.match(line):
            fixes.append((where, " ".join(line.split())))
        main, dotted, numbered, sub = MAIN.match(line), DOTTED.match(line), NUMBERED.match(line), SUB.match(line)
        known = {t["id"]: t for t in tasks}
        if main and named:
            if main[1] in known and not re.search(r"fortsetzung|continued", line, re.I):
                # A remark about an earlier task, or a second sheet with the same numbers
                mentioned = main[1] if known[main[1]]["job"] is not job and not FIX.search(line) else None
                if mentioned and not re.match(r"\s*[a-zäöüß,;]", main[2]):  # not "Aufgabe 1 und runden Sie" in the middle of a sentence
                    again.setdefault(job, mentioned)
                continue
            mentioned = None
            current = known.get(main[1]) or {"id": main[1], "job": job, "where": where, "points": number(main[2]), "parts": [], "text": "", "own": None}
            if main[1] not in known:
                tasks.append(current)
            current["text"] += main[2]
            continue
        if not named and numbered and int(numbered[1]) == len(tasks) + 1:
            current = {"id": numbered[1], "job": job, "where": where, "points": None, "parts": [], "text": numbered[2], "own": number(numbered[2])}
            tasks.append(current)
            continue
        if not named and numbered and numbered[1] == "1" and tasks[0]["job"] is not job or mentioned and current["job"] is not job and (sub and sub[1] == "a" or dotted and dotted[1] == mentioned + ".1"):
            again.setdefault(job, mentioned or "1")
        if current is None:
            sheet = sheet or number(line)
            continue
        last = current["parts"][-1] if current["parts"] else None
        if dotted and dotted[1].split(".")[0] == current["id"] and dotted[1] not in [p["id"] for p in current["parts"]]:
            current["parts"].append({"id": dotted[1], "points": number(dotted[2]), "where": where})
        elif sub and sub[1] == "e" and last and last["id"] == current["id"] + "b":  # text recognition reads c) as e)
            current["parts"].append({"id": current["id"] + "c", "points": number(sub[2]), "where": where})
        elif sub and not CHOICE.search(current["text"]) and (last is None and sub[1] == "a" or last and last["id"][-1].isalpha() and 0 < ord(sub[1]) - ord(last["id"][-1]) <= 2):
            current["parts"].append({"id": current["id"] + sub[1], "points": number(sub[2]), "where": where})
        else:
            value = re.search(r"[({\[]\s*" + POINTS + r"\s*[)}\]]", line)
            if last and last["points"] is None and value:
                last["points"] = float(value[1].replace(",", "."))
            elif not last:
                current["text"] += " " + line
                current["points"] = current["points"] or number(line)
    # A number list without task words is only a sheet if there are several tasks.
    if not named and len(tasks) < 2:
        tasks, again = [], {}
    return tasks, sheet, fixes, again


def neat(x):
    return None if x is None else int(x) if x == int(x) else x


def report(jobs, out):
    pages, listing = [], []
    pictures = [(image, where, page, job) for job in jobs for image, where, page in job.images]
    seen = look([p[0] for p in pictures], out)
    look_at = []
    for image, where, page, job in pictures:
        shown, text, unsure, straight = seen[image]
        look_at.append(shown)
        listing.append("  %s   (%s%s%s)" % (shown, where, ", straightened" if straight else "", ", %d lines hard to read" % unsure if unsure else ""))
        if page is not None and text:
            title, old = job.pages[page]
            job.pages[page] = title, (old + "\n" if old.strip() else "") + text
        elif text:
            job.pages.append(("text in " + where, text))
    for job in jobs:
        for title, text in job.pages:
            pages.append((job.name + (", " + title if title else ""), text, job))
    with open(out + "/text.md", "w", encoding="utf-8") as f:
        for where, text, _ in pages:
            f.write("===== %s =====\n%s\n\n" % (where, text.strip()))
    tasks, sheet, fixes, again = inventory(pages)
    parts, problems = [], []
    for t in tasks:
        for x in t["parts"]:  # a misread number, no part is worth more than its task
            x["points"] = None if x["points"] and t["points"] and x["points"] > t["points"] else x["points"]
        own = t["parts"] or [{"id": t["id"], "points": t["points"] or t["own"], "where": t["where"]}]
        parts += [{"id": p["id"], "points": neat(p["points"]), "where": p["where"]} for p in own]
        if t["parts"] and t["points"] and None not in [p["points"] for p in own] and abs(sum(p["points"] for p in own) - t["points"]) > .01:
            problems.append("task %s: parts add up to %g, the sheet says %g. A part may be missing" % (t["id"], sum(p["points"] for p in own), t["points"]))
    totals = [t["points"] for t in tasks]
    if sheet and totals and None not in totals and abs(sum(totals) - sheet) > .01:
        problems.append("all tasks add up to %g, the sheet says %g. A task may be missing" % (sum(totals), sheet))
    everything = "\n".join(text for _, text, _ in pages)
    named = {m[1] + " " + m[2] for m in SOURCE.finditer(everything)}
    caption = lambda s: re.search(r"(?m)^[\s#*_=]*(?:===== )?" + re.escape(s) + r"\b\s*(?:[:.(–-]|$)", everything)
    slides = {title for job in jobs for title, _ in job.pages}
    gone = sorted(s for s in named if not caption(s) and not any(re.sub(r"\W", "", s.lower()) in re.sub(r"[\W_]", "", j.name.lower()) for j in jobs)
                  and not (s.startswith("Folie") and any(t.startswith("slide " + s.split()[1]) for t in slides)))
    with open(out + "/inventory.json", "w", encoding="utf-8") as f:
        json.dump({"parts": parts, "points_total": neat(sheet), "images": look_at, "files": [j.name for j in jobs if not j.error], "not_read": {j.name: j.error for j in jobs if j.error}, "corrections": [], "repeated": [{"task": n, "file": j.name} for j, n in again.items()]}, f, ensure_ascii=False, indent=1)

    say = lambda text: print("\n".join(line[:1000] for line in text.split("\n")))
    say("Text: %s/text.md\nInventory: %s/inventory.json" % (out, out))
    for job in jobs:
        if job.error:
            say("NOT READ: %s: %s" % (job.name, job.error))
        for line in job.info:
            say(line)
    if look_at:
        say("LOOK AT every one of these images with the Read tool. Recognised text is only a draft, numbers and formulas count as seen in the image:")
        say("\n".join(listing))
    if parts:
        say("PARTS FOUND (%d): %s" % (len(parts), ", ".join(p["id"] + (" (%s P)" % p["points"] if p["points"] is not None else "") for p in parts)))
        say("Compare with the original. If the list is wrong: check.py %s/inventory.json --parts 1a=5 1b=7 ..." % out)
    else:
        say("NO NUMBERED PARTS FOUND. List them yourself if there are several: check.py %s/inventory.json --parts 1a=5 ..." % out)
    for p in problems:
        say("CHECK: " + p)
    for job, task in again.items():
        say("CHECK: task %s starts again in %s. If that is another sheet, its parts are NOT in the list: run intake.py and check.py once per sheet, each with its own folder. If it is the same sheet, confirm the list with --parts" % (task, job.name))
    unread = [p["id"] for p in parts if p["points"] is None]
    if unread and len(unread) < len(parts):
        say("CHECK: points not readable: %s" % ", ".join(unread))
    if gone:
        say("MENTIONED BUT NOT FOUND, look for it or report it as missing: " + ", ".join(gone))
    for where, line in fixes[:15]:
        say("POSSIBLE CORRECTION (%s): %s" % (where, line))
    for job in jobs:
        for w in job.warnings[:20]:
            say("NOTE: " + w)


def main():
    for stream in (sys.stdout, sys.stderr):  # Windows would stop at the first sign its code page does not have
        stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="+")
    p.add_argument("--out")
    a = p.parse_args()
    paths, links = [], []
    for f in a.files:
        f = os.path.abspath(os.path.expanduser(f))
        if not os.path.exists(f):
            print("Not found: " + f, file=sys.stderr)
            return 2
        if any(x.startswith(".") for x in os.path.realpath(f).split(os.sep)):
            print("Hidden folders and files are not read: " + f, file=sys.stderr)
            return 2
        if os.path.islink(f):  # it could lead anywhere
            print("This is a link, name the file itself: " + f, file=sys.stderr)
            return 2
        if not os.path.isdir(f):
            paths.append(f)
            continue
        for n in sorted(os.listdir(f), key=natural):
            path = os.path.join(f, n)
            if os.path.isfile(path) and not n.startswith((".", "~$")):
                links.append(n) if os.path.islink(path) else paths.append(path)
    if a.out:
        out = os.path.realpath(os.path.expanduser(a.out))
        inside = any((out + os.sep).startswith(os.path.realpath(x) + os.sep) for x in (os.getcwd(), tempfile.gettempdir()))
        if not inside or any(x.startswith(".") for x in out.split(os.sep)) or os.path.exists(out) and (not os.path.isdir(out) or os.listdir(out)):
            print("--out has to be a new or empty folder inside the current or the temporary folder", file=sys.stderr)
            return 2
        os.makedirs(out, exist_ok=True)
    else:
        out = tempfile.mkdtemp(prefix="solve-")
    out = out.replace(os.sep, "/")  # for Windows: Claude copies the commands named below, and Git Bash drops every backslash
    for name in links:
        print("NOT READ: %s: a link, copy the file itself" % name)
    jobs = [Job(path, i, out) for i, path in enumerate(paths, 1)]
    for job in jobs:
        job.read()
    report(jobs, out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
