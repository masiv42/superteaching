#!/usr/bin/env python3
"""Study memory: what was practised, which mistakes were made, when it comes back.

  progress.py today [--subject S]                    what to review now, then what is new, most exam marks first
  progress.py result SUBJECT TOPIC alone|help|wrong [--note "the mistake"] [--new] [--new-subject]
  progress.py topics SUBJECT "TOPIC=MARKS" ...       what the past papers ask, with the marks of one paper
  progress.py merge SUBJECT FROM INTO                two names for the same topic
  progress.py overview                               how many marks stick, are shaky or not started
  progress.py page [--lang en|de]                    the same as a page to look at and print, next to the memory
  progress.py exam SUBJECT YYYY-MM-DD                set or change an exam date
  progress.py off FROM TO                            days without studying

Everything is in one file, ~/study-progress.json, and nothing leaves this computer. With --here it lies in the working folder
or the nearest one above that has it, for apps that do not keep the home folder. Then every command needs --here.
alone = a whole task right without help. A day counts if nothing went wrong on it, a day with a mistake takes one away.
A topic sticks after three such days. The gaps are derived from spacing research, they have not been tested as a schedule.
"""
import argparse, contextlib, datetime as dt, json, os, re, shlex, sys, tempfile, unicodedata

sys.dont_write_bytecode = True
NAME, HOW, LIMIT, STICKS, DAY, read = "study-progress.json", ("alone", "help", "wrong"), 8, 3, dt.timedelta(1), dt.date.fromisoformat
GAPS = (1, 3, 7, 21)  # days until the next review while there is no exam date
TODAY = read(os.environ["STUDY_TODAY"]) if os.environ.get("STUDY_TODAY") else dt.date.today()


# ---------- where it lies, reading and writing

def is_ours(path):
    """A course folder may come from somebody else: links in it are not followed, files of other users are not read."""
    return os.path.isfile(path) and not os.path.islink(path) and (not hasattr(os, "getuid") or os.stat(path).st_uid == os.getuid())


def memory():
    """The file named in STUDY_PROGRESS, else the one in the home folder. A file that came with a course counts only with --here."""
    if os.environ.get("STUDY_PROGRESS"):
        return os.path.realpath(os.environ["STUDY_PROGRESS"])
    folder = os.getcwd()
    while HERE and folder != os.path.dirname(folder):
        path = os.path.join(folder, NAME)
        if is_ours(path) and os.path.realpath(path) != HOME:
            return path
        folder = os.path.dirname(folder)
    return os.path.join(os.getcwd(), NAME) if HERE else HOME


HOME = os.path.realpath(os.path.expanduser("~/" + NAME))
HERE = "--here" in sys.argv
sys.argv = [a for a in sys.argv if a != "--here"]
FILE = memory()


@contextlib.contextmanager
def one_after_the_other():
    """Two windows or two calls at once would overwrite each other's entry."""
    try:
        import fcntl
    except ImportError:  # Windows
        yield
        return
    folder = os.open(os.path.dirname(FILE), os.O_RDONLY)
    try:
        fcntl.flock(folder, fcntl.LOCK_EX)
        yield
    finally:
        os.close(folder)


def line(text, most=100):
    """One line without control characters. What is noted today is printed tomorrow and must not look like the program's own words."""
    return " ".join("".join(c if c.isprintable() else " " for c in unicodedata.normalize("NFC", str(text))).split())[:most]


def title(text):
    """The name of a subject or topic. Claude copies names into commands, so nothing in them may mean anything to a shell."""
    return line(re.sub(r"""["`$\\]""", " ", line(text)))


def note(text):
    """Printed in quotation marks, so it has none of its own."""
    return line(text, 200).replace('"', "'")


def load():
    """Only what belongs there, everything else in the file is dropped."""
    path = HOME if HERE and not is_ours(FILE) else FILE
    if not is_ours(path):
        return {"off": [], "subjects": {}}
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        data = {"off": sorted(str(read(d)) for d in raw.get("off", [])), "subjects": {}}
        for name, subject in raw["subjects"].items():
            topics = {}
            for topic, t in subject["topics"].items():
                log = [[str(read(e[0])), HOW[HOW.index(e[1])]] + [note(n) for n in e[2:3]] for e in t["log"]]
                if t.get("note") and log and not any(len(e) > 2 for e in log):  # the first version kept only the last one
                    log[-1] = log[-1][:2] + [note(t["note"])]
                topics[title(topic)] = {**({"marks": t["marks"]} if 0 < t.get("marks", 0) < 1000 else {}), "log": log, **({"due": str(read(t["due"]))} if t.get("due") else {})}
            data["subjects"][title(name)] = {"topics": topics, **({"exam": str(read(subject["exam"]))} if subject.get("exam") else {})}
    except (ValueError, KeyError, TypeError, AttributeError, IndexError):
        sys.exit("%s is damaged. Nothing was changed. Repair it or rename it to start again." % path)
    if path != FILE:
        print("Taken over from %s." % path)
    return data


def write(path, text):
    """A new file takes the place of the old one. Nothing is written through a link."""
    number, new = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".study-progress-")
    try:
        with os.fdopen(number, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(new, path)
    except BaseException:
        os.unlink(new)
        raise


# ---------- the schedule

def right_days(topic):
    """On how many days everything was right without help, three at most. A day with a mistake takes one away."""
    count, by_day = 0, {}
    for entry in topic["log"]:
        by_day.setdefault(entry[0], []).append(entry[1])
    for _, hows in sorted(by_day.items()):
        count = max(0, count - 1) if "wrong" in hows else count if "help" in hows else min(STICKS, count + 1)
    return count


def study_day(target, exam, off, clean):
    """The first study day from then on, at the latest the last one before the exam. None: no day is left and nothing went wrong."""
    if exam is None or exam < TODAY:
        while str(target) in off:
            target += DAY
        return str(target)
    days = [d for d in (TODAY + DAY * i for i in range(1, (exam - TODAY).days)) if str(d) not in off]
    return str(next((d for d in days if d >= target), days[-1])) if days else None if clean else str(TODAY)


def next_review(topic, exam, off):
    """The gap grows with the time left: tomorrow, then about 10 %, then about 30 %, finally just before the exam."""
    clean = all(e[1] == "alone" for e in topic["log"] if e[0] == str(TODAY))
    days = right_days(topic) if clean else 0
    if exam is None or exam < TODAY:
        target = TODAY + DAY * GAPS[days]
    elif days == STICKS:
        target = max(exam - 2 * DAY, TODAY + DAY)
    else:
        target = TODAY + DAY * max(1, round((exam - TODAY).days * (0, .10, .30)[days]))
    return study_day(target, exam, off, clean)


def move(subject, off, needed):
    """New dates for reviews that no longer fit, after a new exam date or new days off."""
    for t in subject["topics"].values():
        if t.get("due", "") > str(TODAY) and needed(t["due"]):
            due = study_day(read(t.pop("due")), exam_of(subject), off, right_days(t) == STICKS)
            if due:
                t["due"] = due


def exam_of(subject):
    return read(subject["exam"]) if subject.get("exam") else None


def state(topic):
    return "not started" if not topic["log"] else "sticks" if right_days(topic) == STICKS else "shaky"


def mistakes(topic):
    """The noted ones, newest first, each once."""
    return list(dict.fromkeys(e[2] for e in reversed(topic["log"]) if len(e) > 2))


# ---------- the commands

def find(names, wanted):
    """The existing name, whatever the capitals and spaces."""
    return next((n for n in names if n.casefold() == title(wanted).casefold()), None)


def subject_for(data, a):
    """The subject by name. A second one for the same course is the most common slip, so a new one has to be wanted."""
    name = find(data["subjects"], a.subject)
    if name is None:
        if data["subjects"] and not a.new_subject:
            sys.exit("Nothing was changed: %s is unknown. Known subjects: %s. Use the one that fits, or add --new-subject." % (title(a.subject), ", ".join(data["subjects"])))
        name = title(a.subject)
        data["subjects"][name] = {"topics": {}}
    return name, data["subjects"][name]


def worth(name, topic):
    return "%s (%s marks)" % (name, topic["marks"]) if topic.get("marks") else name


def record(data, a):
    name, subject = subject_for(data, a)
    topics = subject["topics"]
    topic = find(topics, a.topic)
    if topic is None and topics and not a.new:
        sys.exit("Not recorded: %s is unknown. Known topics: %s. Use the one that fits, or add --new." % (title(a.topic), ", ".join(topics)))
    topic = topic or title(a.topic)
    t = topics.setdefault(topic, {"log": []})
    t["log"].append([str(TODAY), a.how] + ([note(a.note)] if a.note else []))
    t.pop("due", None)
    due = next_review(t, exam_of(subject), data["off"])
    if due:
        t["due"] = due
    print("Remembered. %s: %s, right without help on %d of %d days. %s" % (topic, a.how, right_days(t), STICKS, "Next review: " + due if due else "No review left before the exam"))
    if subject.get("exam") and exam_of(subject) < TODAY:
        print("The exam was on %s. If there is another one: exam %s YYYY-MM-DD" % (subject["exam"], shlex.quote(name)))


def register(data, a):
    name, subject = subject_for(data, a)
    topics = subject["topics"]
    for topic, value in a.topics:
        topics.setdefault(find(topics, topic) or topic, {"log": []})["marks"] = value
    print("%s: %d topics, %g marks" % (name, len(topics), sum(t.get("marks", 0) for t in topics.values())))
    without = [k for k, t in topics.items() if not t.get("marks")]
    if without:
        print("Without marks: %s. If one belongs to a topic with marks: merge %s %s \"TOPIC WITH MARKS\"" % (", ".join(without), shlex.quote(name), shlex.quote(without[0])))


def merge(data, a):
    subject = data["subjects"].get(find(data["subjects"], a.subject), {"topics": {}})
    old, new = find(subject["topics"], a.old), find(subject["topics"], a.new)
    if not old or not new or old == new:
        sys.exit("Nothing was changed. Known topics: %s" % (", ".join(subject["topics"]) or "none"))
    both = subject["topics"].pop(old), subject["topics"][new]
    t = both[1]
    t["log"] = sorted(both[0]["log"] + both[1]["log"], key=lambda e: e[0])
    for key, choose in (("marks", max), ("due", min)):
        values = [x[key] for x in both if x.get(key)]
        if values:
            t[key] = choose(values)
    print("%s is now part of %s" % (old, worth(new, t)))


def set_exam(data, a):
    if a.date < TODAY:
        sys.exit("Nothing was changed: %s is over, today is %s. Check the year." % (a.date, TODAY))
    name, subject = subject_for(data, a)
    subject["exam"] = str(a.date)
    move(subject, data["off"], lambda due: due >= subject["exam"])
    print("%s: exam on %s, %d days left" % (name, a.date, (a.date - TODAY).days))


def days_off(data, a):
    if not 0 <= (a.end - a.start).days < 366:
        sys.exit("Nothing was changed. Write the first day, then the last one, at most a year.")
    data["off"] = sorted(set(data["off"]) | {str(a.start + DAY * i) for i in range((a.end - a.start).days + 1)})
    for subject in data["subjects"].values():
        move(subject, data["off"], lambda due: due in data["off"])
    print("Days off: %d" % len(data["off"]))


def today(active, over, wanted):
    if wanted is not None:
        active, over = ([x for x in some if x[0] == find([n for n, _ in some], wanted)] for some in (active, over))
    if any(s["topics"] for _, s in active):
        print("Today is %s. Memory: %s" % (TODAY, FILE))
        due = sorted((s.get("exam", "9"), right_days(t), t["due"], n, k, mistakes(t)) for n, s in active for k, t in s["topics"].items() if t.get("due", "9") <= str(TODAY))
        print("Review first:" if due else "Nothing to review.")
        for _, days, _, n, k, notes in due[:LIMIT]:
            print("  %s: %s | %d of %d days%s" % (n, k, days, STICKS, ' | last mistake: "%s"' % notes[0] if notes else ""))
        if len(due) > LIMIT:
            print("  and %d more, spread them over the next days" % (len(due) - LIMIT))
        print("New, most marks first:")
        for n, s in active:
            new = sorted((k for k, t in s["topics"].items() if not t["log"]), key=lambda k: -s["topics"][k].get("marks", 0))
            when = "exam in %d days" % (exam_of(s) - TODAY).days if s.get("exam") else "no exam date yet"
            if not any(t.get("marks") for t in s["topics"].values()):
                print("  %s: no marks yet | %s. Read the past papers, then: topics %s \"TOPIC=MARKS\" ..." % (n, when, shlex.quote(n)))
            elif new:
                print("  %s: %s | %s" % (n, ", ".join(worth(k, s["topics"][k]) for k in new[:5]), when))
    elif not over:
        print("Nothing recorded yet%s. If there are past papers, register what they ask: topics SUBJECT \"TOPIC=MARKS\" ..." % (" for " + line(wanted) if wanted else ""))
    for n, s in over:
        print("%s: the exam was on %s. If there is another one: exam %s YYYY-MM-DD" % (n, s["exam"], shlex.quote(n)))


def overview(active):
    if not active:
        print("Nothing recorded yet.")
    for n, s in active:
        groups = {g: [(k, t) for k, t in s["topics"].items() if state(t) == g] for g in ("sticks", "shaky", "not started")}
        total = lambda some: sum(t.get("marks", 0) for _, t in some)
        whole = total(s["topics"].items())
        count = total if whole else len
        print("%s: %s. %g of %g %s stick, %g shaky, %g not started" % (n, "exam on %s, %d days left" % (s["exam"], (exam_of(s) - TODAY).days) if s.get("exam") else "no exam date yet",
                                                                       count(groups["sticks"]), whole or len(s["topics"]), "marks" if whole else "topics", count(groups["shaky"]), count(groups["not started"])))
        for g, some in groups.items():
            for k, t in some:
                print("  %s: %s%s%s" % (g, worth(k, t), ", next review " + t["due"] if t.get("due") else "", ', last mistake: "%s"' % mistakes(t)[0] if mistakes(t) and g == "shaky" else ""))


def show(active, lang):
    import page
    view = [(n, s.get("exam"), [{"name": k, "marks": t.get("marks", 0), "state": state(t), "days": right_days(t), "due": t.get("due"), "mistakes": mistakes(t)[:3]} for k, t in s["topics"].items()]) for n, s in active]
    target = os.path.splitext(FILE)[0] + ".html"  # no choice: the skill runs this without asking
    write(target, page.render(view, TODAY, lang))
    print("Written: " + target)


# ---------- the command line

def day(text):
    try:
        return read(text)
    except ValueError:
        raise argparse.ArgumentTypeError("write the date as YYYY-MM-DD, not %s" % text)


def marks(text):
    """"Bayes=20" -> ("Bayes", 20)"""
    topic, _, number = text.rpartition("=")
    try:
        value = float(number.replace(",", "."))
    except ValueError:
        value = -1
    if not title(topic) or not 0 < value < 1000:
        raise argparse.ArgumentTypeError('write it as "TOPIC=MARKS", not "%s"' % text)
    return title(topic), int(value) if value == int(value) else value


def arguments():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("today"); q.add_argument("--subject")
    s.add_parser("overview")
    q = s.add_parser("page"); q.add_argument("--lang", choices=["en", "de"], default="en")
    q = s.add_parser("result"); q.add_argument("subject"); q.add_argument("topic"); q.add_argument("how", choices=HOW); q.add_argument("--note"); q.add_argument("--new", action="store_true"); q.add_argument("--new-subject", action="store_true")
    q = s.add_parser("topics"); q.add_argument("subject"); q.add_argument("topics", nargs="+", type=marks, metavar="TOPIC=MARKS"); q.add_argument("--new-subject", action="store_true")
    q = s.add_parser("exam"); q.add_argument("subject"); q.add_argument("date", type=day); q.add_argument("--new-subject", action="store_true")
    q = s.add_parser("merge"); q.add_argument("subject"); q.add_argument("old", metavar="FROM"); q.add_argument("new", metavar="INTO")
    q = s.add_parser("off"); q.add_argument("start", type=day, metavar="FROM"); q.add_argument("end", type=day, metavar="TO")
    return p.parse_args()


def main():
    a = arguments()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    change = {"result": record, "topics": register, "merge": merge, "exam": set_exam, "off": days_off}.get(a.cmd)
    if change:
        with one_after_the_other():
            data = load()
            change(data, a)
            write(FILE, json.dumps(data, ensure_ascii=False, indent=1))
        return
    subjects = sorted(load()["subjects"].items(), key=lambda x: x[1].get("exam", "9"))
    active = [x for x in subjects if x[1].get("exam", "9") >= str(TODAY)]
    if a.cmd == "today":
        today(active, [x for x in subjects if x not in active], a.subject)
    elif a.cmd == "page":
        show(active, a.lang)
    else:
        overview(active)


if __name__ == "__main__":
    main()
