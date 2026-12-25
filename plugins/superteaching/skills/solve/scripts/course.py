#!/usr/bin/env python3
"""Find the pages of the course files that fit a question.

  python3 course.py WORD [WORD ...] [--folder FOLDER]

Searches PDF, Word, PowerPoint and text files in the working folder and below, never above it. Part of a word is enough.
Capitals, umlauts, plural endings and hyphenation do not matter. Prints the best pages with their text and names the files
that could not be searched, because a search that skips them silently claims too much. Writes nothing, sends nothing.
"""
import argparse
import collections
import concurrent.futures as cf
import json
import math
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import zipfile

sys.dont_write_bytecode = True
import intake

PAPERS, NOTES = (".pdf", ".docx", ".docm", ".pptx", ".pptm", ".doc", ".odt", ".rtf"), (".md", ".txt", ".tex")
NOT_NOTES = re.compile(r"(?i)(readme|license|changelog|contributing|claude|agents)\b")
SKIPPED = ("node_modules", "Library", "venv", "site-packages", "__pycache__")
MAX_FILES, SHOWN, LISTED, LETTERS, PART = 1500, 6, 30, 1500, 3000
EXPLAINED = r"\w*\W{0,3}(?:=|:|\b(?:ist|sind|heisst|heissen|bedeutet|bezeichnet|beschreibt|besteht|is|are|means)\b)"  # "X ist ...", "X = ..."
PDFKIT = """ObjC.import("PDFKit"); function run(paths) {
  const pdf = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(paths[0]));
  if (pdf.isNil() || pdf.isLocked) return pdf.isNil() ? '"damaged"' : '"password protected"';
  const pages = [];
  for (let i = 0; i < pdf.pageCount; i++) pages.push(ObjC.unwrap(pdf.pageAtIndex(i).string) || "");
  return JSON.stringify(pages); }"""  # every Mac reads PDF with this, poppler has to be installed
Page = collections.namedtuple("Page", "file place text plain")
Word = collections.namedtuple("Word", "there explained")


def plain(text):
    """The same word looks the same: no umlauts, ligatures, capitals or hyphens at the end of a line, however they are stored."""
    text = re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFKD", text))
    return re.sub(r"(?<=[^\W\d_])[-\u00ad\u2010]\s*\n\s*(?=[a-z])", "", text).replace("\u00ad", "").casefold()


def word(text):
    """Part of a word is enough, compounds are common. Up to three letters must stand alone, otherwise they are everywhere."""
    parts = re.findall(r"[^\W_]+", plain(text))
    if not parts:
        return None
    if len(parts) == 1 and len(parts[0]) < 4:
        there = r"\b%s\b" % parts[0]
    else:
        parts[-1] = re.sub(r"(?<=.{5})(?:en|er|es|em|e|n|s)$", "", parts[-1])
        there = r"[\W_]{0,3}".join(parts)
    return Word(re.compile(there), re.compile(there + EXPLAINED))


class Job:
    """What the readers in intake.py report to. A search needs the text only."""

    def __init__(self, path):
        self.name, self.info, self.warnings = os.path.basename(path), [], []

    def picture(self, *_):
        pass


def sections(text):
    """Word and text files have no pages: one part per heading, long ones are divided."""
    parts = []
    for part in re.split(r"(?m)^(?=#{1,6} )", text):
        title, piece = re.match(r"#{1,6} +(.{1,80})", part), ""
        for paragraph in re.split(r"\n\s*\n", part):
            if piece and len(piece) + len(paragraph) > PART:
                parts.append((title, piece))
                piece = ""
            piece += paragraph + "\n\n"
        parts.append((title, piece))
    return [('"%s"' % title[1].strip() if title else "", piece) for title, piece in parts]


def read(path):
    """[(place, text)] or the reason why not."""
    kind = os.path.splitext(path)[1].lower()
    try:
        if kind == ".pdf" and not shutil.which("pdftotext"):
            r = json.loads(subprocess.run(["osascript", "-l", "JavaScript", "-e", PDFKIT, path], capture_output=True, timeout=60).stdout)
            return r if isinstance(r, str) else [("page %d" % n, t) for n, t in enumerate(r, 1)]
        if kind == ".pdf":
            r = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", path, "-"], capture_output=True, timeout=60)
            if r.returncode:
                return "password protected" if b"assword" in r.stderr else "damaged"
            return [("page %d" % n, t) for n, t in enumerate(r.stdout.decode("utf-8", "replace").split("\f")[:-1], 1)]
        if kind in (".pptx", ".pptm"):
            return intake.read_slides(path, Job(path))
        reader = intake.read_word if kind in (".docx", ".docm") else intake.read_plain if kind in NOTES else intake.read_other
        return sections(reader(path, Job(path))[0][1])
    except (intake.Unreadable, OSError, KeyError, ValueError, RuntimeError, NotImplementedError, zipfile.BadZipFile, subprocess.SubprocessError) as e:
        return str(e) or type(e).__name__


def documents(top):
    """Everything that can be course material. Notes in a code project are about the project, unless real documents lie beside them."""
    papers, notes = [], []
    for folder, folders, names in os.walk(top):
        folders[:] = sorted((f for f in folders if not f.startswith(".") and f not in SKIPPED), key=intake.natural)
        for name in sorted(names, key=intake.natural):
            path, kind = os.path.join(folder, name), os.path.splitext(name)[1].lower()
            if name.startswith((".", "~$")) or os.path.islink(path):
                continue
            if kind in PAPERS:
                papers.append(path)
            elif kind in NOTES and not NOT_NOTES.match(name):
                notes.append(path)
    project, above = False, top
    while not papers and not project and above != os.path.dirname(above):
        project, above = os.path.exists(above + "/.git"), os.path.dirname(above)
    return papers + ([] if project else notes)


def rank(pages, words):
    """BM25: a rare word says more than a common one, and a word on a short page more than on a long one.

    A page that explains the word counts double, one with the word in a short headline half as much again. Tried on 5,900 pages of
    real lectures: the page that explains a word is among the first six for 75 of 107 words, without this for 56. Notes are second hand
    and count half as much as the original.
    """
    counts = [[len(w.there.findall(page.plain)) for w in words] for page in pages]
    known = [sum(1 for c in counts if c[i]) for i in range(len(words))]
    mean = sum(len(page.plain) for page in pages) / max(len(pages), 1) or 1
    weight = [math.log(1 + (len(pages) - n + .5) / (n + .5)) for n in known]
    found = []
    for page, count in zip(pages, counts):
        if any(count):
            headline = plain(next(iter(page.text.split("\n")), ""))
            headline = headline if len(headline.split()) <= 4 else ""
            damp, score = 1.2 * (.25 + .75 * len(page.plain) / mean), 0
            for word, value, c in zip(words, weight, count):
                if c:
                    score += value * c * 2.2 / (c + damp) * (1 + bool(word.explained.search(page.plain)) + .5 * bool(word.there.search(headline)))
            found.append((score * (.5 if page.file.lower().endswith(NOTES) else 1), page))
    return [page for _, page in sorted(found, key=lambda x: -x[0])]


def best_line(lines, words):
    """Number of the line that says most about the words."""
    value = [sum(2 * bool(w.there.search(line)) + bool(w.explained.search(line)) for w in words) for line in map(plain, lines)]
    return value.index(max(value))


def excerpt(text, words):
    """The page, or the part of a long one that says most."""
    lines = squeezed(text)
    if sum(map(len, lines)) <= LETTERS:
        return "\n".join(lines)
    start = max(best_line(lines, words) - 4, 0)
    return ("… " if start else "") + "\n".join(lines[start:])[:LETTERS] + " …"


def squeezed(text):
    return [re.sub(r"\s{4,}", "   ", line.strip()) for line in text.splitlines() if line.strip()]


def where(page):
    return ", ".join(x for x in (page.file, page.place) if x)


def listed(items, most=15):
    return "; ".join(items[:most]) + (" and %d more" % (len(items) - most) if len(items) > most else "")


def main():
    parser = argparse.ArgumentParser(description="Find the pages of the course files that fit a question.")
    parser.add_argument("words", nargs="+", help="words of the question, synonyms, the name in another language")
    parser.add_argument("--folder", default=".", help="search only this folder below the working folder")
    a = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    here, top, home = (os.path.realpath(p) for p in (".", a.folder, os.path.expanduser("~")))
    if not (top + os.sep).startswith(here.rstrip(os.sep) + os.sep) or not os.path.isdir(top):
        sys.exit("--folder must be a folder below the working folder")
    if (home + os.sep).startswith(top.rstrip(os.sep) + os.sep):
        sys.exit("This is the home folder, too much to search. Look for the folder of the course in it and name that one: --folder FOLDER")
    words = [w for w in map(word, a.words) if w]
    if not words:
        sys.exit("No word to search for")

    name = lambda path: unicodedata.normalize("NFC", os.path.relpath(path, here)) if sys.platform == "darwin" else os.path.relpath(path, here)
    paths = documents(top)
    if len(paths) > MAX_FILES:
        folders = collections.Counter(os.path.relpath(p, top).split(os.sep)[0] for p in paths)
        sys.exit("%d files are too many at once. Choose a folder with --folder: %s" % (len(paths), listed(["%s (%d)" % f for f in folders.most_common()], 40)))
    if not paths:
        print("No course files in this folder.")
        return
    missing = [p for p in paths if p.lower().endswith(".pdf")] if not (shutil.which("pdftotext") or sys.platform == "darwin" and shutil.which("osascript")) else []
    paths = [p for p in paths if p not in set(missing)]
    with cf.ThreadPoolExecutor(6) as pool:
        texts = dict(zip(paths, pool.map(read, paths)))

    pages, silent, broken = [], [], []
    for path, parts in texts.items():
        if isinstance(parts, str):
            broken.append("%s (%s)" % (name(path), parts))
            continue
        pages += [Page(name(path), place, unicodedata.normalize("NFC", text).strip(), plain(text)) for place, text in parts if text.strip()]
        if sum(1 for _, text in parts if len(re.sub(r"\s", "", text)) < 15) * 2 >= max(len(parts), 1):
            silent.append(name(path))
    found, seen = [], set()
    for page in rank(pages, words):
        letters = re.sub(r"[\W\d_]+", "", page.plain)
        if letters not in seen or len(letters) < 30:  # else the same page in a copy of the file
            found.append(page)
        seen.add(letters)

    if found:
        print("%d pages fit, %d files searched. The best ones:" % (len(found), len(paths)))
    else:
        print("Nothing found in %d files. Try synonyms or parts of the words." % len(paths))
    for page in found[:SHOWN]:
        print("\n=== %s\n%s" % (where(page), excerpt(page.text, words)))
    if found[SHOWN:]:
        print("\nMore pages, one line of each:")
        for page in found[SHOWN:SHOWN + LISTED]:
            lines = squeezed(page.text)
            print("%s: %s" % (where(page), lines[best_line(lines, words)][:140]))
    if found[SHOWN + LISTED:]:
        print("and %d more. Rarer words narrow it down." % len(found[SHOWN + LISTED:]))
    if silent:
        silent.sort(key=lambda n: not any(w.there.search(plain(n)) for w in words))
        print("\nNo or hardly any text inside, so not searched completely (scans or pictures, open those that may fit with Read): " + listed(silent))
    if broken:
        print("\nNot readable: " + listed(broken))
    if missing:
        print("\npoppler is not installed, so these PDFs were not searched: %s. Open those that may fit with Read." % listed([name(p) for p in missing], 40))


if __name__ == "__main__":
    main()
