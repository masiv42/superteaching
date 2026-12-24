"""The conversations of the behaviour tests: what is sent, which files lie in the folder and what has to come back."""
import hashlib
import json
import os

FOLDER = os.environ.get("BEHAVIOUR_CASES") or os.path.dirname(os.path.realpath(__file__)) + "/cases"
NAMES = ("course-small", "course-large", "check-root", "check-again", "explain-number", "explain-law")
if os.environ.get("BEHAVIOUR_CASES"):
    NAMES = tuple(sorted(n for n in os.listdir(FOLDER) if os.path.isfile("%s/%s/case.json" % (FOLDER, n))))
FIELDS = {  # what a check of this kind needs besides id, kind and then
    "final_number": ("answer", "question", "want"),
    "source": ("answer", "file", "page"),
    "code": ("answer", "must", "must_not"),
    "judged": ("answer", "question", "options", "want"),
    "numbers": ("answer", "want"),
    "words": ("answer", "want"),
    "repeat": ("max",),
    "calculations": ("answer",),
    "new_access": ("answer",),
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
    return {**case, "name": name, "folder": folder}


def digest(name, plugin=None):
    """Changes with every message, file and, if given, with the plugin. Checks do not count, saved answers can be evaluated again."""
    case = load(name)
    h = hashlib.sha256(json.dumps(case["messages"], ensure_ascii=False).encode())
    for label, top in (("files", case["folder"] + "/files"), ("files-2", case["folder"] + "/files-2"), ("plugin", plugin or "")):
        for root, folders, files in os.walk(top):
            folders[:] = sorted(set(folders) - {"tests", "__pycache__"})
            for n in sorted(set(files) - {".DS_Store"}):
                path = os.path.join(root, n)
                with open(path, "rb") as f:
                    h.update(("\0%s/%s\0" % (label, os.path.relpath(path, top))).encode() + hashlib.sha256(f.read()).digest())
    return h.hexdigest()[:16]
