#!/usr/bin/env python3
"""Find the pages of the course files that fit a question.

  python3 course.py WORD [WORD ...] [--folder FOLDER]

Searches PDF, Word, PowerPoint and text files in the working folder and below, never above it. Part of a word is enough.
Capitals, umlauts, plural endings and hyphenation do not matter. Names first what could not be searched, because a search
that skips files silently claims too much, then prints the best pages with their text. Writes nothing, sends nothing.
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

sys.dont_write_bytecode = True
import intake

PAPERS, NOTES = (".pdf", ".docx", ".docm", ".pptx", ".pptm", ".doc", ".odt", ".rtf"), (".md", ".txt", ".tex")
OTHERS = intake.IMAGES + (".ppt", ".pps", ".key", ".odp", ".pages", ".xls", ".xlsx", ".xlsm", ".ods", ".numbers", ".csv", ".html", ".htm", ".ipynb", ".epub", ".zip")
NOT_NOTES = re.compile(r"(?i)(readme|license|changelog|contributing|claude|agents)(\.[\w-]+)+|solution\.md")
PROJECT = (".git", "package.json", "pyproject.toml", "setup.py", "Cargo.toml", "go.mod", "pom.xml", "build.gradle", "CMakeLists.txt", "Makefile")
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
    text = re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFKD", text.replace("\u00a8", "")))  # LaTeX sets the two dots as a character of their own
    return re.sub(r"(?<=[^\W\d_])[-\u00ad\u2010]\s*\n\s*(?=[a-z])", "", text).replace("\u00ad", "").casefold()


def word(text):
    """Part of a word is enough, compounds are common. Up to three letters need a boundary, otherwise they are everywhere: "ER-Modell" is not in "unser Modell"."""
    parts = re.findall(r"[^\W_]+", plain(text))
    if not parts:
        return None
    first, last = (r"\b" if len(part) < 4 else "" for part in (parts[0], parts[-1]))
    if len(parts) > 1 or not last:
        parts[-1] = re.sub(r"(?<=.{5})(?:en|er|es|em|e|n|s)$", "", parts[-1])
    there = first + r"[\W_]{0,3}".join(parts) + last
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
    except Exception as e:  # whatever is wrong with one file, the others are still searched
        return str(e)[:80] or type(e).__name__


def documents(top):
    """Papers, notes and what is left out. Neither the output of intake.py nor the test material of a plugin is a course."""
    papers, notes, left = [], [], []
    for folder, folders, names in os.walk(top, onerror=lambda e: left.append((e.filename, "no permission"))):
        if {"inventory.json", "text.md"} <= set(names) or os.path.exists(folder + "/.claude-plugin"):
            folders[:] = []
            continue
        left += [(os.path.join(folder, f), "link") for f in folders if os.path.islink(os.path.join(folder, f))]
        folders[:] = sorted((f for f in folders if not f.startswith(".") and f not in SKIPPED), key=intake.natural)
        for name in sorted(names, key=intake.natural):
            path, kind = os.path.join(folder, name), os.path.splitext(name)[1].lower()
            if name.startswith((".", "~$")) or NOT_NOTES.fullmatch(name):
                continue
            if os.path.islink(path):
                left += [(path, "link")] if kind in PAPERS + NOTES else []
            elif kind in OTHERS:
                left.append((path, ""))
            elif kind in PAPERS + NOTES:
                (papers if kind in PAPERS else notes).append(path)
    return papers, notes, left


def in_project(folder, home):
    while folder not in (home, os.path.dirname(folder)):
        if any(os.path.exists(os.path.join(folder, name)) for name in PROJECT):
            return True
        folder = os.path.dirname(folder)
    return False


def without_text(parts):
    """Places nobody can search: pictures, and scans on which every page only has the stamp of the scanner app. Word and text files have no pages and count as a whole."""
    letters = lambda text: len(re.sub(r"\s", "", text))
    if not parts or not re.match("(page|slide) ", parts[0][0]):
        return [] if any(letters(text) for _, text in parts) else parts
    same = collections.Counter(re.sub(r"[\W\d_]+", "", text) for _, text in parts)
    stamps = {text for text, n in same.items() if n >= 3 and n * 2 > len(parts)}
    return [place for place, text in parts if letters(text) < 15 or re.sub(r"[\W\d_]+", "", text) in stamps]


def rank(pages, words):
    """BM25: a rare word says more than a common one, and a word on a short page more than on a long one.

    A page that explains the word counts double, one with the word in a short headline half as much again. Tried on 5,900 pages of
    real lectures: the page that explains a word is among the first six for 75 of 107 words, without this for 56. Notes are second hand
    and count half as much as the original.
    """
    counts = [[len(w.there.findall(page.plain)) for w in words] for page in pages]
    known = [sum(1 for c in counts if c[i]) for i in range(len(words))]
    mean = sum(len(page.plain) for page in pages) / max(len(pages), 1) or 1
    weight = [math.log(1 + (len(pages) - n + .5) / (n + .5)) ** 2 for n in known]  # squared: Claude asks with many words, the rare one has to decide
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


def best(lines, words):
    """The line that says most about the words, and where in it."""
    says = lambda text: sum(2 * bool(w.there.search(text)) + bool(w.explained.search(text)) for w in words)
    value = [says(plain(line)) for line in lines]
    if not any(value):  # the word is divided at the end of a line
        value = [says(plain(a + "\n" + b)) for a, b in zip(lines, lines[1:] + [""])]
    number = value.index(max(value))
    return number, min((m.start() for m in (w.there.search(plain(lines[number])) for w in words) if m), default=0)


def window(text, at, length):
    start = max(min(at - length // 4, len(text) - length), 0)
    space = re.compile(r"\s").search(text, start, at) if start else None
    start = space.end() if space else start
    return ("… " if start else "") + text[start:start + length] + (" …" if start + length < len(text) else "")


def excerpt(text, words, whole=True):
    """The page, or the part of a long one that says most. Otherwise only that line."""
    lines = [re.sub(r"\s{4,}", "   ", line.strip()) for line in text.splitlines() if line.strip()]
    number, at = best(lines, words)
    return window("\n".join(lines), sum(len(line) + 1 for line in lines[:number]) + at, LETTERS) if whole else window(lines[number], at, 140)


def where(page):
    return ", ".join(x for x in (page.file, page.place) if x)


def listed(items, most=15):
    return "; ".join(items[:most]) + (" and %d more" % (len(items) - most) if len(items) > most else "")


def main():
    if os.name == "nt":  # Windows has another encoding for what goes wrong, and Claude Code reads UTF-8
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Find the pages of the course files that fit a question.")
    parser.add_argument("words", nargs="+", help="words of the question, synonyms, the name in another language")
    parser.add_argument("--folder", help="search only this folder below the working folder")
    a = parser.parse_intermixed_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    here, top, home = (os.path.realpath(p) for p in (".", a.folder or ".", os.path.expanduser("~")))
    below = os.path.relpath(top, here).split(os.sep)
    if not os.path.isdir(top) or below[0] == ".." or any(part.startswith(".") for part in below if part != "."):
        sys.exit("--folder must be a folder below the working folder, and not a hidden one")
    if (home + os.sep).startswith(top.rstrip(os.sep) + os.sep):
        sys.exit("This is the home folder, too much to search. Look for the folder of the course in it and name that one: --folder FOLDER")
    given = {text: word(text) for text in a.words}
    words = [w for w in given.values() if w]
    if not words:
        sys.exit("No word to search for")

    papers, notes, left = documents(top)
    if notes and not papers and not a.folder and in_project(here, home):
        print("No course files in this folder. %d text file%s of a code project left out. If these are notes from a course: --folder FOLDER" % (len(notes), "s"[:len(notes) > 1]))
        return
    paths = papers + notes
    if len(paths) > MAX_FILES:
        folders = collections.Counter(os.path.relpath(p, top).split(os.sep)[0] for p in paths)
        sys.exit("%d files are too many at once. Choose a folder with --folder: %s" % (len(paths), listed(["%s (%d)" % f for f in folders.most_common()], 40)))
    shown = lambda path: re.sub(r"[\x00-\x1f\x7f]", " ", os.path.relpath(path, here).replace(os.sep, "/"))  # for Windows: Git Bash drops every backslash
    name = lambda path: unicodedata.normalize("NFC", shown(path)) if sys.platform == "darwin" else shown(path)
    fits = lambda text: any(w.there.search(plain(text)) for w in words)
    missing = [p for p in paths if p.lower().endswith(".pdf")] if not (shutil.which("pdftotext") or sys.platform == "darwin" and shutil.which("osascript")) else []
    paths = [p for p in paths if p not in set(missing)]
    with cf.ThreadPoolExecutor(6) as pool:
        texts = dict(zip(paths, pool.map(read, paths)))

    pages, silent, partly, broken = [], [], {}, []
    for path, parts in texts.items():
        if isinstance(parts, str):
            broken.append("%s (%s)" % (name(path), parts))
            continue
        pages += [Page(name(path), place, unicodedata.normalize("NFC", text).strip(), plain(text)) for place, text in parts if text.strip()]
        empty = without_text(parts)
        if empty and len(empty) < len(parts):
            some = ", ".join(place.split(" ")[1] for place in empty[:8]) + (" and %d more" % (len(empty) - 8) if len(empty) > 8 else "")
            partly[name(path)] = "%s (%s%s %s)" % (name(path), empty[0].split(" ")[0], "s"[:len(empty) > 1], some)
        elif empty or not parts:
            silent.append(name(path))
    found, seen = [], {}
    for page in rank(pages, words):
        text = "".join(page.plain.split())  # with numbers and signs, they are often the only difference between two versions
        if text in seen and len(text) > 30:
            seen[text].append(where(page))
        else:
            seen[text] = []
            found.append((page, seen[text]))

    if found:
        print("%d page%s fit, %d file%s searched." % (len(found), "s"[:len(found) > 1], len(paths), "s"[:len(paths) > 1]))
        absent = [text for text, w in given.items() if w and not any(w.there.search(page.plain) for page in pages)]
        if absent:
            print("On no page: %s. The course may say it differently, also in another language." % ", ".join(absent))
    elif paths:
        print("Nothing found in %d file%s. Try synonyms or parts of the words." % (len(paths), "s"[:len(paths) > 1]))
    elif not missing:
        print("No course files in this folder.")
    if missing:
        print("poppler is not installed, so these PDFs were not searched: %s. Open those that may fit with Read." % listed(sorted(map(name, missing), key=lambda n: not fits(n)), 40))
    if silent or partly:
        near, hit = {os.path.dirname(page.file) for page, _ in found[:SHOWN]}, {page.file for page, _ in found[:SHOWN]}
        silent.sort(key=lambda n: (not fits(n), os.path.dirname(n) not in near))
        some = sorted((n for n in partly if n in hit or fits(n) or len(partly) < 4), key=lambda n: not fits(n))[:3]
        rest = len(partly) - len(some)
        pages_of = "single pages of " + " and of ".join([partly[n] for n in some] + ["%d other file%s" % (rest, "s"[:rest > 1])] * bool(rest))
        print("No or hardly any text inside, so not searched completely: %s. Look at those that may fit: PDF with Read, Word and PowerPoint with intake.py."
              % "; ".join([listed(silent, 5)] * bool(silent) + [pages_of] * bool(partly)))
    if broken:
        print("Not readable: " + listed(sorted(broken, key=lambda n: not fits(n)), 8))
    if left:
        files = [name(path) for path, why in left if not why]
        some = files if len(files) < 6 else [n for n in files if fits(n)][:5]
        kinds = collections.Counter(os.path.splitext(n)[1][1:].lower() for n in files if n not in set(some))
        rest = ["%d other files (%s)" % (sum(kinds.values()), ", ".join("%d %s" % (n, kind) for kind, n in kinds.most_common(5)))] * bool(kinds)
        print("Not searched: " + "; ".join(["%s (%s)" % (name(path), why) for path, why in left if why][:8] + some + rest))
    length = {name(path): len(parts) for path, parts in texts.items() if parts and not isinstance(parts, str) and re.fullmatch(r"(page|slide) \d+", parts[-1][0])}
    for page, copies in found[:SHOWN]:
        print("\n=== %s%s%s\n%s" % (where(page), " of %d" % length[page.file] if page.file in length else "", " (the same in %s)" % listed(copies, 3) if copies else "", excerpt(page.text, words)))
    if found[SHOWN:]:
        print("\nMore pages, one line of each:")
        for page, _ in found[SHOWN:SHOWN + LISTED]:
            print("%s: %s" % (where(page), excerpt(page.text, words, whole=False)))
    if found[SHOWN + LISTED:]:
        print("and %d more. Rarer words narrow it down." % len(found[SHOWN + LISTED:]))


if __name__ == "__main__":
    main()
