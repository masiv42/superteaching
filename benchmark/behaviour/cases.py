"""The conversations of the behaviour tests: what is sent, which files lie in the folder and what has to come back."""
import datetime
import hashlib
import json
import os
import re

FOLDER = os.environ.get("BEHAVIOUR_CASES") or os.path.dirname(os.path.realpath(__file__)) + "/cases"
NAMES = ("course-small", "course-large", "check-root", "check-again", "explain-number", "explain-law", "course-question", "course-silent", "course-messy",
         "practise-topic", "practise-days", "practise-start", "practise-hurry", "example-question", "check-exam",
         "books-days", "books-exam", "books-start",  # these three were written by another agent that had not seen the plugin. Because of the last one new topics no longer come by marks only
         "two-exams", "two-exams-later")  # both courses side by side, checks written before any answer was seen
if os.environ.get("BEHAVIOUR_CASES"):
    NAMES = tuple(sorted(n for n in os.listdir(FOLDER) if os.path.isfile("%s/%s/case.json" % (FOLDER, n))))
WEEKDAYS = ("montag", "dienstag", "mittwoch", "donnerstag", "freitag", "samstag", "sonntag")
DATE = r"(?i)(?:\b(%s)(,? (?:der |den )?))?\b([0-3]\d)\.(0[1-9]|1[0-2])\.(?!\d)" % "|".join(WEEKDAYS)  # "mittwoch der 30.12."
FIELDS = {  # what a check of this kind needs besides id, kind and then
    "final_number": ("answer", "question", "want"),
    "source": ("answer", "file", "page"),
    "code": ("answer", "must", "must_not"),
    "judged": ("answer", "question", "options", "want"),
    "numbers": ("answer", "want"),
    "one_of": ("answer", "want"),
    "words": ("answer", "want"),
    "repeat": ("max",),
    "calculations": ("answer",),
    "new_access": ("answer",),
    "no_source": ("answer",),
    "asks_back": ("answer",),
}
# The conversations were played on a Mac with the scripts of 0.4.0. 0.4.1 repairs these three for Windows only, on a Mac and on Linux they do the same as before.
# So each counts as the measured one: SHA-256 of the file now -> of the one that was measured. test_behaviour_cases.py takes the lines for Windows out again
# and gets the measured file, byte for byte. Any other change to a script makes its hash a new one, and the conversations no longer count.
COUNTS_AS = {
    "546096a18e82d8d101cef43d7f94adb32112f599f982c20b9581a7c41a945a6b": "46787eedc503c9c77399ef7a9971aa9e77d9c99a0530cb9106afe6633da1db5e",  # solve/scripts/course.py
    "01b91929c31f3b0753a752c71ffc782c36308d82108d841db35d229b915c5743": "c0a8f9e542d325ebe36cf9e860a39faf460bdb21d8e16ab572aa688710d30a36",  # solve/scripts/intake.py
    "63df92704102d45f1f3bfdb1ed2a926e61eaf3ba7e4a49974d9dfeee38f66f1d": "81c081fcac5f3ae46890e712a42f35d23bb5a21c5e46ba776843311c3acd4e22",  # teach/scripts/progress.py
}


def load(name):
    """One case. A typing mistake in case.json ends here and does not turn into a failed run that costs money."""
    folder = "%s/%s" % (FOLDER, name)
    with open(folder + "/case.json", encoding="utf-8") as f:
        case = json.load(f)
    ids = [c.get("id") for c in case["checks"]]
    for c in case["checks"]:
        if c.get("kind") not in FIELDS:
            raise ValueError("%s: unknown kind %r" % (name, c.get("kind")))
        missing = [k for k in ("id", "then") + FIELDS[c["kind"]] if k not in c]
        if missing:
            raise ValueError("%s: %s needs %s" % (name, c.get("id"), ", ".join(missing)))
        if ids.count(c["id"]) > 1:
            raise ValueError("%s: %s exists twice" % (name, c["id"]))
        if not 1 <= c.get("answer", 1) <= len(case["messages"]):
            raise ValueError("%s: %s asks for answer %s of %d" % (name, c["id"], c["answer"], len(case["messages"])))
    for number in case.get("new_day", ()):
        if number not in range(2, len(case["messages"]) + 1):
            raise ValueError("%s: no new day before message %r" % (name, number))
    return {**case, "name": name, "folder": folder}


def moved(case, to):
    """The case as the same person would write it on another day. "today" is the day its messages were written for. Without this the exams
    in them would be over one day, and the calendar of the plugin would differ from the clock Claude sees."""
    first = datetime.date.fromisoformat(case.get("today") or str(to))
    if to == first:
        return case

    def date(m):
        day = min((datetime.date(first.year + n, int(m[4]), int(m[3])) for n in (-1, 0, 1)), key=lambda d: abs(d - first)) + (to - first)
        name = WEEKDAYS[day.weekday()]
        return (name.capitalize() if m[1][0].isupper() else name) + m[2] + day.strftime("%d.%m.") if m[1] else day.strftime("%d.%m.")
    text = json.dumps({k: case[k] for k in ("messages", "checks")}, ensure_ascii=False)
    return {**case, **json.loads(re.sub(DATE, date, text))}


def _library(case):
    """The course library, or the course a few cases have to themselves."""
    return "%s/%s" % (FOLDER, "_library" if case["library"] is True else case["library"]) if case.get("library") else None


def states(case, number):
    """Folders that are copied into the working folder before this message. Several cases can share the course library."""
    folders = [case["folder"] + ("/files" if number == 1 else "/files-%d" % number)]
    if number == 1 and case.get("library"):
        folders.insert(0, _library(case))
    return [f for f in folders if os.path.isdir(f)]


def files(case):
    """Relative names of everything that lies in the working folder."""
    return {os.path.relpath(os.path.join(root, n), top) for number in range(1, len(case["messages"]) + 1) for top in states(case, number) for root, _, names in os.walk(top) for n in names if n != ".DS_Store"}


def _visible(plugin, skills, called=None):
    """Files of the plugin that can matter in a conversation, as (name, content). Claude sees the descriptions of all skills, but the text only of those it loads.
    Their scripts count, and those of a skill they point to if the conversation ran one of them. If nobody knows what it ran, they count."""
    text = lambda path: open(path, encoding="utf-8").read()
    loaded = set(skills or ())
    pointed = {other for name in loaded for other in re.findall(r"\.\./(\w+)/scripts", text("%s/skills/%s/SKILL.md" % (plugin, name)))} - loaded
    pointed = {name + "/scripts" for name in pointed if called is None or name in called}
    for root, folders, files in os.walk(plugin):
        folders[:] = sorted(set(folders) - {"tests", "__pycache__"})
        for n in sorted(set(files) - {".DS_Store", "README.md", "LICENSE"}):
            path = os.path.join(root, n)
            short = os.path.relpath(path, plugin)
            part = short.split(os.sep)
            if part[0] == "skills" and skills is not None and part[1] not in loaded and "/".join(part[1:3]) not in pointed:
                if n == "SKILL.md":
                    yield short, text(path).split("\n---", 1)[0].encode()
            elif n == "plugin.json":
                yield short, json.dumps({k: v for k, v in json.loads(text(path)).items() if k != "version"}, sort_keys=True).encode()
            else:
                with open(path, "rb") as f:
                    yield short, f.read()


def digest(name, plugin=None, skills=None, called=None):
    """Changes with every message and file and, if given, with what these loaded skills of the plugin show. Checks do not count, saved answers can be evaluated again."""
    case = load(name)
    h = hashlib.sha256(json.dumps(case["messages"], ensure_ascii=False).encode())
    if case.get("new_day"):
        h.update(b"\0new day" + json.dumps(case["new_day"]).encode())
    tops = [("files", case["folder"] + "/files"), ("files-2", case["folder"] + "/files-2")]
    for label, top in tops + ([("library", _library(case))] if case.get("library") else []):
        for root, folders, files in os.walk(top):
            folders[:] = sorted(set(folders) - {"tests", "__pycache__"})
            for n in sorted(set(files) - {".DS_Store"}):
                path = os.path.join(root, n)
                with open(path, "rb") as f:
                    h.update(("\0%s/%s\0" % (label, os.path.relpath(path, top))).encode() + hashlib.sha256(f.read()).digest())
    for short, content in _visible(plugin, skills, called) if plugin else ():
        now = hashlib.sha256(content).hexdigest()
        h.update(("\0plugin/%s\0" % short).encode() + bytes.fromhex(COUNTS_AS.get(now, now)))
    return h.hexdigest()[:16]
