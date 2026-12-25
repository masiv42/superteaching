#!/usr/bin/env python3
"""Study memory: what was practised, which mistake was made, when it comes back.

  progress.py today [--subject S]                    what to review now, then what is new, most exam marks first
  progress.py result SUBJECT TOPIC alone|help|wrong [--note "the mistake"] [--new]
  progress.py topics SUBJECT "TOPIC=MARKS" ...       what the past papers ask, with the marks of one paper
  progress.py overview                               how many marks stick, are shaky or not started
  progress.py page [--lang en|de]                    the same as a page to look at and print, next to the file below
  progress.py exam SUBJECT YYYY-MM-DD                set or change an exam date
  progress.py off FROM TO                            days without studying

Everything is in one file, ~/study-progress.json, and nothing leaves this computer. With --here it lies in the working folder
instead, for apps that do not keep the home folder. Once it is there it is found again, from the folders below too.
alone = correct without help. Counts once per day, and only if the first attempt of the day was right.
A topic sticks after three different days. The gaps are derived from spacing research,
they have not been tested as a complete schedule.
"""
import argparse, datetime as dt, json, os, sys

sys.dont_write_bytecode = True
NAME = "study-progress.json"
LIMIT, STICKS, DAY, read = 8, 3, dt.timedelta(1), dt.date.fromisoformat
GAPS = (1, 3, 7, 21)  # days until the next review while there is no exam date
TODAY = read(os.environ["STUDY_TODAY"]) if os.environ.get("STUDY_TODAY") else dt.date.today()


def memory():
    """The file named in STUDY_PROGRESS, else the one in this folder or the nearest one above, else the one in the home folder."""
    if os.environ.get("STUDY_PROGRESS"):
        return os.path.abspath(os.environ["STUDY_PROGRESS"])
    folder = os.getcwd()
    if "--here" in sys.argv:
        sys.argv.remove("--here")
        return os.path.join(folder, NAME)
    while not os.path.isfile(os.path.join(folder, NAME)) and folder != os.path.dirname(folder):
        folder = os.path.dirname(folder)
    found = os.path.join(folder, NAME)
    return found if os.path.isfile(found) else os.path.expanduser("~/" + NAME)


FILE = memory()


def load():
    if not os.path.isfile(FILE):
        return {"off": [], "subjects": {}}
    try:
        with open(FILE, encoding="utf-8") as f:
            data = json.load(f)
        return {**data, "off": data.get("off", []), "subjects": {**data["subjects"]}}
    except (ValueError, KeyError, TypeError):
        sys.exit("%s is damaged. Nothing was changed. Repair it or rename it to start again." % FILE)


def save(data):
    with open(FILE + ".new", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(FILE + ".new", FILE)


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
    if not topic.strip() or not 0 < value < 1000:
        raise argparse.ArgumentTypeError('write it as "TOPIC=MARKS", not "%s"' % text)
    return topic.strip(), int(value) if value == int(value) else value


def find(names, wanted):
    """The existing name, whatever the capitals and spaces."""
    same = lambda text: " ".join(text.split()).casefold()
    return next((n for n in names if same(n) == same(wanted)), None)


def next_date(days, exam, off):
    """The gap grows with the time left: tomorrow, then about 10 %, then about 30 %, finally just before the exam."""
    if exam is None:
        target = TODAY + DAY * GAPS[min(days, len(GAPS) - 1)]
    else:
        left = (exam - TODAY).days
        if days >= STICKS:
            target = exam - 2 * DAY if left > 2 else TODAY + DAY
        else:
            target = TODAY + dt.timedelta(1 if days == 0 else max(1, round(left * (.10 if days == 1 else .30))))
    while str(target) in off:
        target += DAY
    return str(max(TODAY, target if exam is None else min(target, exam - DAY)))


def exam_of(subject):
    return read(subject["exam"]) if subject.get("exam") else None


def state(topic):
    return "sticks" if topic["days"] >= STICKS else "shaky" if topic["log"] else "not started"


def worth(name, topic):
    return "%s (%s marks)" % (name, topic["marks"]) if topic.get("marks") else name


def record(data, a):
    subjects = data["subjects"]
    subject = find(subjects, a.subject)
    if subject is None and subjects and not a.new:
        sys.exit("Not recorded: %s is unknown. Known subjects: %s. Use the one that fits, or add --new." % (a.subject, ", ".join(subjects)))
    topics = subjects.setdefault(subject or a.subject.strip(), {"topics": {}})["topics"]
    topic = find(topics, a.topic)
    if topic is None and topics and not a.new:
        sys.exit("Not recorded: %s is unknown. Known topics: %s. Use the one that fits, or add --new." % (a.topic, ", ".join(topics)))
    topic = topic or a.topic.strip()
    t = topics.setdefault(topic, {"days": 0, "log": []})
    first = not any(d == str(TODAY) for d, _ in t["log"])
    if a.how == "wrong" and first:
        t["days"] = max(0, t["days"] - 1)
    elif a.how == "alone" and first:
        t["days"] += 1
    clean = a.how == "alone" and all(h == "alone" for d, h in t["log"] if d == str(TODAY))
    t["log"].append([str(TODAY), a.how])
    t["due"] = next_date(t["days"] if clean else 0, exam_of(subjects[subject or a.subject.strip()]), data["off"])
    if a.note:
        t["note"] = a.note
    print("Remembered. %s: %s, correct without help on %d of %d days. Next review: %s" % (topic, a.how, min(STICKS, t["days"]), STICKS, t["due"]))


def today(active, wanted):
    if wanted is not None:
        active = [x for x in active if x[0] == find([n for n, _ in active], wanted)]
    if not any(s["topics"] for _, s in active):
        print("Nothing recorded yet%s. If there are past papers, register what they ask: topics SUBJECT \"TOPIC=MARKS\" ..." % (" for " + wanted if wanted else ""))
        return
    print("Today is %s. Memory: %s" % (TODAY, FILE))
    due = [(s.get("exam") or "9", t["days"], t["due"], n, k, t.get("note")) for n, s in active for k, t in s["topics"].items() if t.get("due", "9") <= str(TODAY)]
    print("Review first:" if due else "Nothing to review.")
    for _, days, _, n, k, note in sorted(due, key=lambda x: x[:5])[:LIMIT]:
        print("  %s: %s | %d of %d days%s" % (n, k, min(STICKS, days), STICKS, " | last mistake: " + note if note else ""))
    if len(due) > LIMIT:
        print("  and %d more, spread them over the next days" % (len(due) - LIMIT))
    new = [(n, s, sorted((k for k, t in s["topics"].items() if state(t) == "not started"), key=lambda k: -s["topics"][k].get("marks", 0))) for n, s in active]
    if any(names for _, _, names in new):
        print("New, most marks first:")
    for n, s, names in new:
        if names:
            print("  %s: %s | %s" % (n, ", ".join(worth(k, s["topics"][k]) for k in names[:5]), "exam in %d days" % (exam_of(s) - TODAY).days if s.get("exam") else "no exam date yet"))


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
                print("  %s: %s%s%s" % (g, worth(k, t), ", next review " + t["due"] if t.get("due") else "", ", last mistake: " + t["note"] if t.get("note") and g == "shaky" else ""))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("today"); q.add_argument("--subject")
    s.add_parser("overview")
    q = s.add_parser("result"); q.add_argument("subject"); q.add_argument("topic"); q.add_argument("how", choices=["alone", "help", "wrong"]); q.add_argument("--note"); q.add_argument("--new", action="store_true")
    q = s.add_parser("topics"); q.add_argument("subject"); q.add_argument("topics", nargs="+", type=marks, metavar="TOPIC=MARKS")
    q = s.add_parser("page"); q.add_argument("--lang", choices=["en", "de"], default="en")
    q = s.add_parser("exam"); q.add_argument("subject"); q.add_argument("date", type=day)
    q = s.add_parser("off"); q.add_argument("start", type=day); q.add_argument("end", type=day)
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    data = load()
    subjects = data["subjects"]
    if a.cmd in ("today", "overview", "page"):
        active = sorted(((n, x) for n, x in subjects.items() if not x.get("exam") or exam_of(x) >= TODAY), key=lambda x: x[1].get("exam") or "9")
        if a.cmd == "page":
            import page
            target = os.path.splitext(FILE)[0] + ".html"  # no choice: the skill runs this without asking
            with open(target, "w", encoding="utf-8") as f:
                f.write(page.render(active, TODAY, a.lang))
            return print("Written: " + target)
        return today(active, a.subject) if a.cmd == "today" else overview(active)
    if a.cmd == "result":
        record(data, a)
    elif a.cmd == "off":
        data["off"] = sorted(set(data["off"]) | {str(a.start + DAY * i) for i in range((a.end - a.start).days + 1)})
        print("Days off: %d" % len(data["off"]))
    else:
        name = find(subjects, a.subject) or a.subject.strip()
        others = [n for n in subjects if n != name]
        if name not in subjects and others:
            print("New subject %s. There are already: %s" % (name, ", ".join(others)))
        subject = subjects.setdefault(name, {"topics": {}})
        if a.cmd == "exam":
            subject["exam"] = str(a.date)
            for t in subject["topics"].values():
                if t.get("due"):
                    t["due"] = str(max(TODAY, min(read(t["due"]), a.date - DAY)))
            print("%s: exam on %s, %d days left" % (name, a.date, (a.date - TODAY).days))
        else:
            for topic, value in a.topics:
                subject["topics"].setdefault(find(subject["topics"], topic) or topic, {"days": 0, "log": []})["marks"] = value
            print("%s: %d topics, %g marks" % (name, len(subject["topics"]), sum(t.get("marks", 0) for t in subject["topics"].values())))
    save(data)


if __name__ == "__main__":
    main()
