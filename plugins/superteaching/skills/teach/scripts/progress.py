#!/usr/bin/env python3
"""Study memory: what was practised, which mistakes were made, what comes next.

  progress.py today [--subject S]                 what to do now, in this order
  progress.py result SUBJECT TOPIC alone|help|wrong [--note 'the mistake'] [--task 'FILE NUMBER'] [--new] [--new-subject]
  progress.py undo SUBJECT TOPIC                  takes back the last result of a topic
  progress.py topics SUBJECT "TOPIC=MARKS" ...    what the exam asks, with the marks per paper. Only "TOPIC" if nobody knows them
  progress.py merge SUBJECT FROM INTO             two names for one topic. Two names for one subject: merge FROM INTO
  progress.py plan [--per-day N]                  day by day until the last exam, if everything goes right
  progress.py overview                            how many marks stick, are shaky or not started
  progress.py page [--lang en|de]                 the same as a page to look at and print, next to the memory
  progress.py exam SUBJECT YYYY-MM-DD             set or change an exam date
  progress.py off FROM TO [--remove]              days without studying

Everything is in one file, ~/study-progress.json, and nothing leaves this computer. With --here it lies in the working folder
or the nearest one above that has it, for apps that do not keep the home folder. Then every command needs --here.

alone = a whole task right without help. A day counts if nothing went wrong on it, a day with a mistake takes one away. A topic
sticks after three such days, until it needs help again or was not touched for two months. Only results are stored, every date is
worked out from them. The gaps are derived from spacing research, the order is a rule of thumb. Neither has been tested as a schedule.
"""
import argparse, contextlib, datetime as dt, glob, json, math, os, re, shlex, sys, tempfile, unicodedata

sys.dont_write_bytecode = True
NAME, HOW, DAY, read = "study-progress.json", ("alone", "help", "wrong"), dt.timedelta(1), dt.date.fromisoformat
STICKS, SHOWN, PER_DAY, FORGOTTEN, AHEAD = 3, 8, 3, 60, 200  # right days until a topic sticks, topics listed at once, tasks a day unless told otherwise, days without practice, days a plan looks ahead
GAPS, NO_DATE = {1: 3, 2: 7, 3: 21}, 60  # without an exam date: days until the next review by right days, and how far away the exam counts
SHARE = {1: .10, 2: .30}  # with an exam date: part of the time that was left
NEED, MISTAKE = {"new": 4, 0: 3, 1: 2, 2: 1.5, 3: 1}, 30  # what a task on a topic is worth, new ones and then by right days. What went wrong last time goes before the rest of its subject
try:
    TODAY = read(os.environ["STUDY_TODAY"]) if os.environ.get("STUDY_TODAY") else dt.date.today()
except ValueError:
    sys.exit("STUDY_TODAY: write the date as YYYY-MM-DD")


# ---------- where it lies, reading and writing

def is_ours(path):
    """A course folder may come from somebody else, so links in it are not followed. The file has to belong to you
    or to whoever owns the working folder: in a container the owner of a mounted folder often has another number."""
    return os.path.isfile(path) and not os.path.islink(path) and os.stat(path).st_uid in (getattr(os, "getuid", int)(), os.stat(os.getcwd()).st_uid)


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
    folder = None
    try:
        import fcntl
        folder = os.open(os.path.dirname(FILE), os.O_RDONLY)
        fcntl.flock(folder, fcntl.LOCK_EX)
    except (ImportError, OSError):  # Windows, or a mounted folder without locks
        pass
    try:
        yield
    finally:
        if folder is not None:
            os.close(folder)


def line(text, most=100):
    """One line without control characters. What is noted today is printed tomorrow and must not look like the program's own words."""
    return " ".join("".join(c if c.isprintable() else " " for c in unicodedata.normalize("NFC", str(text))).split())[:most]


def title(text):
    """The name of a subject or topic. Claude copies names into commands, so nothing in them may mean anything to a shell."""
    return line(re.sub(r"""["`$\\]""", " ", line(text).replace("'", "\u2019")))


def note(text):
    """Printed in quotation marks, so it has none of its own."""
    return re.sub("[\"']", "\u2019", line(text, 200))


def load():
    """Only what belongs there, everything else in the file is dropped."""
    path = HOME if HERE and not is_ours(FILE) else FILE
    if path != FILE and os.path.isfile(FILE) and not os.path.islink(FILE):
        sys.exit("Nothing was changed: %s belongs to another user of this computer." % FILE)
    data = {"off": [], "a_day": PER_DAY, "subjects": {}}
    if not os.path.isfile(path):
        return data
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        data["off"] = sorted(str(read(d)) for d in raw.get("off", []))
        data["a_day"] = min(20, max(1, int(raw.get("a_day", PER_DAY))))
        for name, subject in raw["subjects"].items():
            topics = {}
            for topic, t in subject["topics"].items():
                log = sorted(([str(read(e[0])), HOW[HOW.index(e[1])]] + [note(n) for n in (e[2:4] + ["", ""])[:2]] for e in t["log"]), key=lambda e: e[0])
                if t.get("note") and log and not any(e[2] for e in log):  # the first version kept only the last one
                    log[-1][2] = note(t["note"])
                join(topics, title(topic), {**({"marks": t["marks"]} if 0 <= t.get("marks", -1) < 1000 else {}), "log": log})
            data["subjects"][title(name)] = {"topics": topics, **({"exam": str(read(subject["exam"]))} if subject.get("exam") else {})}
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError):
        sys.exit("%s is damaged. Nothing was changed. Repair it or rename it to start again." % path)
    if path != FILE:
        print("Taken over from %s." % path)
    return data


def join(topics, name, topic):
    """Two entries for the same topic become one, nothing is lost."""
    if name not in topics:
        topics[name] = topic
        return
    kept = topics[name]
    kept["log"] = sorted(kept["log"] + topic["log"], key=lambda e: e[0])
    if "marks" in kept or "marks" in topic:
        kept["marks"] = max(kept.get("marks", 0), topic.get("marks", 0))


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


# ---------- the schedule: worked out from the results every time, so a new exam date or days off need no repair

def right_days(topic):
    """On how many days everything was right without help, three at most."""
    count, by_day = 0, {}
    for entry in topic["log"]:
        by_day.setdefault(entry[0], []).append(entry[1])
    for _, hows in sorted(by_day.items()):
        count = max(0, count - 1) if "wrong" in hows else min(count, STICKS - 1) if "help" in hows else min(STICKS, count + 1)
    return min(count, STICKS - 1) if by_day and (TODAY - read(max(by_day))).days > FORGOTTEN else count


def exam_of(subject):
    """None if there is no date, or if practice went on after it."""
    date = subject.get("exam")
    return read(date) if date and not any(e[0] > date for t in subject["topics"].values() for e in t["log"]) else None


def ahead(data):
    """The subjects whose exam is still to come or has no date."""
    return {n: s for n, s in data["subjects"].items() if exam_of(s) is None or exam_of(s) >= TODAY}


def last_rounds(data):
    """Subject -> first day of its last round. Fills the study days backwards from the last exam, so that several exams do not need the same ones."""
    used, start = {}, {}
    for exam, name in sorted(((exam_of(s), n) for n, s in ahead(data).items() if s.get("exam") and exam_of(s)), reverse=True):
        day, left = exam, len(data["subjects"][name]["topics"])
        while left > 0 and (exam - day).days < FORGOTTEN:
            day -= DAY
            if str(day) not in data["off"]:
                take = min(left, data["a_day"] - used.get(day, 0))
                used[day], left = used.get(day, 0) + take, left - take
        start[name] = day - DAY  # one to spare
    return start


def review_day(topic, exam, off, last_round):
    """After a mistake the next study day, then after about 10 % and 30 % of the time that was left, finally once more shortly before the exam."""
    last, days = read(topic["log"][-1][0]), right_days(topic)
    clean = all(e[1] == "alone" for e in topic["log"] if e[0] == str(last))
    if not clean:
        gap = 1
    elif exam is None:
        gap = GAPS[days]
    elif days == STICKS:
        gap = (last_round - last).days
        if gap <= 0:  # that was the last round
            return None
        most = max(GAPS[STICKS], round((exam - last).days * SHARE[2]))
        gap = gap if gap <= 1.5 * most else most  # an exam in three months: look in between
    else:
        gap = round((exam - last).days * SHARE[days])
    target = last + DAY * max(1, gap)
    if exam is None:
        while str(target) in off:
            target += DAY
        return target
    free = [d for d in (last + DAY * i for i in range(1, (exam - last).days)) if str(d) not in off]
    if free:
        return next((d for d in free if d >= target), free[-1])
    return None if topic["log"][-1][1] == "alone" else last  # a mistake with no day left: once more today


def reviews(name, data, rounds):
    """Topic -> day of its next review, None if there is none left before the exam."""
    subject = data["subjects"][name]
    return {k: review_day(t, exam_of(subject), data["off"], rounds.get(name)) for k, t in subject["topics"].items() if t["log"]}


def study_days(exam, on, off):
    return sum(str(on + DAY * i) not in off for i in range((exam - on).days))


def order(data, on, rounds):
    """What to do on a day. Reviews and new topics take turns. What went wrong last time comes first, then marks, how shaky it is and how near the exam is decide."""
    waiting = {False: [], True: []}  # new or not
    for name, s in data["subjects"].items():
        exam = exam_of(s)
        if exam and exam <= on:
            continue
        near = max(1, study_days(exam, on, data["off"])) if exam else NO_DATE
        size = sizes(s)
        back = reviews(name, data, rounds)
        for k, t in s["topics"].items():
            if not t["log"] or back[k] and back[k] <= on:
                worth = size[k] / sum(size.values()) * NEED[right_days(t) if t["log"] else "new"] / near
                wrong = t["log"] and any(e[1] == "wrong" for e in t["log"] if e[0] == t["log"][-1][0])
                waiting[not t["log"]].append((worth * (MISTAKE if wrong else 1), worth, name, k))
    for some in waiting.values():
        some.sort(key=lambda x: -x[0])  # equal ones stay in the order of the course
    turns, after_review = [], False
    while waiting[False] or waiting[True]:
        old, new = waiting[False], waiting[True]
        take_new = not old or after_review and bool(new) and 2 * new[0][1] >= old[0][1]  # a small new topic waits behind a big shaky one
        turns.append(waiting[take_new].pop(0)[2:])
        after_review = not take_new
    return turns


def sizes(subject):
    """Topic -> marks. Without marks it counts as an average one."""
    known = [t["marks"] for t in subject["topics"].values() if t.get("marks")]
    return {k: t.get("marks") or (sum(known) / len(known) if known else 1) for k, t in subject["topics"].items()}


def outlook(data):
    """If every task goes right: [(study day, [(subject, topic, new)])] until the last exam, and [(subject, marks that stick by then, all marks, topics never started)]."""
    data = json.loads(json.dumps(data))
    subjects, rounds = data["subjects"], last_rounds(data)
    exams = {n: exam_of(s) for n, s in ahead(data).items() if exam_of(s) and exam_of(s) <= TODAY + DAY * AHEAD}
    far = any(exam_of(s) and n not in exams for n, s in ahead(data).items())
    end = TODAY + DAY * AHEAD if far else max(exams.values(), default=TODAY + DAY * 14)
    days = []
    for on in (TODAY + DAY * i for i in range((end - TODAY).days + 1)):
        if str(on) in data["off"]:
            continue
        done = sum(any(e[0] == str(on) for e in t["log"]) for s in subjects.values() for t in s["topics"].values())
        tasks = [(n, k, not subjects[n]["topics"][k]["log"]) for n, k in order(data, on, rounds)[:max(0, data["a_day"] - done)]]
        for n, k, _ in tasks:
            subjects[n]["topics"][k]["log"].append([str(on), "alone", "", ""])
        if tasks or not done:  # enough for today
            days.append((on, tasks))
    result = []
    for n in exams:
        size, topics = sizes(subjects[n]), subjects[n]["topics"]
        result.append((n, sum(size[k] for k in topics if right_days(topics[k]) == STICKS), sum(size.values()), [k for k in topics if not topics[k]["log"]]))
    return days, result


def state(topic):
    return "not started" if not topic["log"] else "sticks" if right_days(topic) == STICKS else "shaky"


def noted(topic, column):
    """Mistakes (2) or tasks (3), newest first, each once."""
    return list(dict.fromkeys(e[column] for e in reversed(topic["log"]) if e[column]))


# ---------- the commands that change something. They return what to say, and that is said after it was saved

def find(names, wanted):
    """The existing name, whatever the capitals and spaces."""
    return next((n for n in names if n.casefold() == title(wanted).casefold()), None)


def named(names):
    return ", ".join('"%s"' % n for n in names) or "none"


def worth(name, topic):
    return '"%s" (%g marks)' % (name, topic["marks"]) if topic.get("marks") else '"%s"' % name


def new_name(text):
    return title(text) or sys.exit("Nothing was changed: a name needs letters or digits.")


def subject_for(data, a):
    """The subject by name. A second one for the same course is the most common slip, so a new one has to be wanted."""
    name = find(data["subjects"], a.subject)
    if name is None:
        name = new_name(a.subject)
        if data["subjects"] and not a.new_subject:
            sys.exit("Nothing was changed: \"%s\" is unknown. Known subjects: %s. Use the one that fits, or add --new-subject." % (name, named(data["subjects"])))
        data["subjects"][name] = {"topics": {}}
    return name, data["subjects"][name]


def record(data, a):
    name, subject = subject_for(data, a)
    topics = subject["topics"]
    topic = find(topics, a.topic) or new_name(a.topic)
    if topic not in topics and topics and not a.new:
        sys.exit("Not recorded: \"%s\" is unknown. Known topics: %s. Use the one that fits, or add --new." % (topic, named(topics)))
    t = topics.setdefault(topic, {"log": []})
    t["log"] = sorted(t["log"] + [[str(TODAY), a.how, note(a.note), note(a.task)]], key=lambda e: e[0])
    due = reviews(name, data, last_rounds(data))[topic]
    said = ["Remembered%s. \"%s\": %s, right without help on %d of %d days. %s" % (
        " in " + FILE if HERE else "", topic, a.how, right_days(t), STICKS, "No review left before the exam" if due is None else "Next review: %s" % ("today" if due <= TODAY else due))]
    if not t.get("marks") and any(x.get("marks") for x in topics.values()):
        said.append("\"%s\" has no marks. The same kind of task as a known one: merge %s %s KNOWN. Otherwise: topics %s \"%s=MARKS\"" % (topic, shlex.quote(name), shlex.quote(topic), shlex.quote(name), topic))
    if subject.get("exam", "9") < str(TODAY):
        said.append(about_exam(name, subject, data["off"]))
    return "\n".join(said)


def undo(data, a):
    name = find(data["subjects"], a.subject)
    topics = data["subjects"][name]["topics"] if name else {}
    topic = find(topics, a.topic)
    if not topic or not topics[topic]["log"]:
        sys.exit("Nothing was changed. Known topics: %s" % named(k for k, t in topics.items() if t["log"]))
    t = topics[topic]
    day, how, mistake, _ = t["log"].pop()
    if not t["log"] and "marks" not in t:  # it only existed because of this result
        del topics[topic]
    if not topics and "exam" not in data["subjects"][name]:
        del data["subjects"][name]
    return "Taken back: \"%s\", %s on %s%s. Now right without help on %d of %d days." % (topic, how, day, ' ("%s")' % mistake if mistake else "", right_days(t), STICKS)


def register(data, a):
    name, subject = subject_for(data, a)
    topics = subject["topics"]
    unknown = [k for k, _ in a.topics if find(topics, k) is None]
    if topics and unknown and not a.new:
        sys.exit("Nothing was changed. Not known yet: %s. Known topics: %s. Use the known name where it is the same kind of task. If the rest is really new, add --new." % (named(unknown), named(topics)))
    for topic, value in a.topics:
        t = topics.setdefault(find(topics, topic) or topic, {"log": []})
        t["marks"] = value if value is not None else t.get("marks", 0)  # 0: registered, but nobody knows
    whole = sum(t.get("marks", 0) for t in topics.values())
    without = [k for k, t in topics.items() if not t.get("marks")]
    said = "\"%s\": %d topic%s%s" % (name, len(topics), "s" * (len(topics) != 1), ", %g marks" % whole if whole else "")
    first = next(iter(order(data, TODAY, last_rounds(data))), ("", ""))
    if first[0] == name:
        said += ". Start with " + worth(first[1], topics[first[1]])
    if whole and without:
        said += "\nWithout marks: %s. If one is the same kind of task as a topic with marks: merge %s %s \"TOPIC WITH MARKS\"" % (named(without), shlex.quote(name), shlex.quote(without[0]))
    return said


def merge(data, a):
    *subject, old, new = a.names if 1 < len(a.names) < 4 else sys.exit("Nothing was changed. Write: merge SUBJECT FROM INTO, or for subjects: merge FROM INTO")
    name = find(data["subjects"], subject[0]) if subject else None
    where = (data["subjects"][name]["topics"] if name else {}) if subject else data["subjects"]
    old, new = find(where, old), find(where, new)
    if not old or not new or old == new:
        sys.exit("Nothing was changed. Known %s: %s" % ("topics" if subject else "subjects", named(where)))
    gone, kept = where.pop(old), where[new]
    if subject:
        join(where, new, gone)
        return "\"%s\" is now part of %s" % (old, worth(new, kept))
    for k, t in gone["topics"].items():
        join(kept["topics"], find(kept["topics"], k) or k, t)
    dates = kept.get("exam"), gone.get("exam")
    if any(dates):
        kept["exam"] = dates[0] or dates[1]
    return "\"%s\" is now part of \"%s\": %d topics%s" % (old, new, len(kept["topics"]), ". Exam on %s, the other date %s is gone" % dates if all(dates) and dates[0] != dates[1] else "")


def set_exam(data, a):
    if a.date < TODAY:
        sys.exit("Nothing was changed: %s is over, today is %s. Check the year." % (a.date, TODAY))
    if (a.date - TODAY).days > 730:
        sys.exit("Nothing was changed: %s is more than two years away. Check the year." % a.date)
    name, subject = subject_for(data, a)
    subject["exam"] = str(a.date)
    return "\"%s\": exam on %s, %d days left" % (name, a.date, (a.date - TODAY).days)


def days_off(data, a):
    if not 0 <= (a.end - a.start).days < 366:
        sys.exit("Nothing was changed. Write the first day, then the last one, at most a year.")
    if a.end < TODAY and not a.remove:
        sys.exit("Nothing was changed: %s is over, today is %s. Check the year." % (a.end, TODAY))
    days = {str(a.start + DAY * i) for i in range((a.end - a.start).days + 1)}
    data["off"] = sorted(set(data["off"]) - days if a.remove else set(data["off"]) | days)
    return "Days off: %d" % sum(d >= str(TODAY) for d in data["off"])


def pace(data, a):
    data["a_day"] = a.per_day
    return ""


# ---------- the commands that show something

def about_exam(name, subject, off):
    if not subject.get("exam"):
        return '"%s": no exam date yet' % name
    exam = read(subject["exam"])
    left = (exam - TODAY).days
    if left < 0:
        return '"%s": the exam was on %s, everything is kept. If there is another one: exam %s YYYY-MM-DD' % (name, exam, shlex.quote(name))
    free = study_days(exam, TODAY, off)
    return '"%s": exam %s%s' % (name, ("today", "tomorrow")[left] if left < 2 else "in %d days" % left, ", %d of them to study" % free if free < left else "")


def nothing(wanted=None):
    here = os.getcwd()
    below = [os.path.relpath(os.path.dirname(p), here) for depth in ("*", "*/*") for p in glob.glob(os.path.join(glob.escape(here), depth, NAME))
             if is_ours(p) and os.path.realpath(p) == os.path.join(os.path.realpath(here), os.path.relpath(p, here))] if HERE and here != os.path.dirname(HOME) else []
    if below:
        return "Nothing recorded in this folder, but there is a memory in %s. Go on in that folder." % (named(n for n in below[:3] if n == title(n)) if below[0] == title(below[0]) else "a folder below")
    return "Nothing recorded yet%s. What does the exam ask? From the past papers: topics SUBJECT \"TOPIC=MARKS\" ... Without past papers the chapters: topics SUBJECT \"TOPIC\" ..." % (" for " + named([title(wanted)]) if wanted else "")


def too_much(data, result, always=True):
    """What cannot stick any more until the exam, even if everything goes right."""
    short = [(n, sure, whole, never) for n, sure, whole, never in result if whole and (sure < whole if always else never or 3 * sure < 2 * whole)]
    if not short:
        return []
    said = ["Time is short. At %d tasks a day and if everything goes right, this much sticks by the exam:" % data["a_day"]]
    for n, sure, whole, never in short:
        topics = data["subjects"][n]["topics"]
        said.append('  "%s": %.4g of %.4g %s%s' % (n, sure, whole, "marks" if any(t.get("marks") for t in topics.values()) else "topics",
                    ". Never started: %s%s" % (", ".join(worth(k, topics[k]) for k in never[:5]), " and %d more" % (len(never) - 5) if len(never) > 5 else "") if never else ""))
    return said + ["Do more a day (plan --per-day N) or leave something out on purpose."]


def today(data, wanted):
    if wanted is not None:
        name = find(data["subjects"], wanted)
        data = {**data, "subjects": {name: data["subjects"][name]} if name else {}}
    subjects = data["subjects"]
    if not subjects:
        return nothing(wanted)
    said = ["Today is %s%s. Memory: %s" % (TODAY, ", a day off" if str(TODAY) in data["off"] else "", FILE)] + [about_exam(n, s, data["off"]) for n, s in subjects.items()]
    rounds = last_rounds(data)
    turns = order(data, TODAY, rounds)
    if turns:
        said.append("In this order:")
    for number, (n, k) in enumerate(turns[:SHOWN], 1):
        t = subjects[n]["topics"][k]
        said.append(" | ".join(['  %d. "%s": %s' % (number, n, worth(k, t)), "%d of %d days" % (right_days(t), STICKS) if t["log"] else "new"]
                               + ['last mistake: "%s"' % m for m in noted(t, 2)[:1]] + ["done: " + named(noted(t, 3)[:4])] * bool(noted(t, 3))))
    rest = [subjects[n]["topics"][k].get("marks", 0) for n, k in turns[SHOWN:]]
    if rest:
        said.append("  then %d more%s" % (len(rest), " (%g marks)" % sum(rest) if sum(rest) else ""))
    if not turns and any(s["topics"] for s in ahead(data).values()):
        coming = sorted((day, n, k) for n in ahead(data) for k, day in reviews(n, data, rounds).items() if day and day > TODAY)
        said.append("Nothing is due and nothing is new.%s Good time for a whole past paper against the clock." % (' It goes on with "%s": "%s" on %s.' % (coming[0][1], coming[0][2], coming[0][0]) if coming else ""))
    empty = [n for n, s in ahead(data).items() if not any(t.get("marks") or not t["log"] for t in s["topics"].values())]
    if empty:
        name = shlex.quote(empty[0]) if len(empty) == 1 else "SUBJECT"
        said.append('Nothing new is registered for %s. What do the past papers ask? topics %s "TOPIC=MARKS" ... Without past papers the chapters: topics %s "TOPIC" ...' % (named(empty), name, name))
    return "\n".join(said + too_much(data, outlook(data)[1], always=False))


def calendar(data):
    """[(first day, last day, subjects with an exam, [(subject, topic, new)])], free days in a row are one entry. And what sticks by the exams."""
    days, result = outlook(data)
    exams, rows = {}, []
    for n, s in ahead(data).items():
        if exam_of(s):
            exams.setdefault(exam_of(s), []).append(n)
    days = {**dict.fromkeys(exams, []), **dict(days)}
    for on in sorted(days):
        busy = bool(exams.get(on) or days[on])
        if rows and not busy and not rows[-1][2] and not rows[-1][3] and rows[-1][1] == on - DAY:
            rows[-1][1] = on
        else:
            rows.append([on, on, exams.get(on, []), days[on]])
    return rows, result


def plan(data):
    if not ahead(data):
        return "\n".join(about_exam(n, s, data["off"]) for n, s in data["subjects"].items()) or nothing()
    rows, result = calendar(data)
    said = ["%d tasks a day, if everything goes right. Worked out again after every result." % data["a_day"]]
    for first, last, exams, tasks in rows:
        items = ['exam "%s"' % n for n in exams] + ['"%s": "%s"%s' % (n, k, " (new)" if new else "") for n, k, new in tasks]
        said.append("  %s: %s" % (" to ".join(d.strftime("%a %Y-%m-%d") for d in dict.fromkeys((first, last))), ", ".join(items) or "free, for example for a whole past paper against the clock"))
    if any(exam_of(s) and exam_of(s) > TODAY + DAY * AHEAD for s in ahead(data).values()):
        said.append("  Only the next %d days are worked out." % AHEAD)
    return "\n".join(said + too_much(data, result))


def overview(data):
    said, rounds = [], last_rounds(data)
    for n, s in data["subjects"].items():
        if n not in ahead(data):
            said.append(about_exam(n, s, data["off"]))
            continue
        groups = {g: [(k, t) for k, t in s["topics"].items() if state(t) == g] for g in ("sticks", "shaky", "not started")}
        total = lambda some: sum(t.get("marks", 0) for _, t in some)
        whole = total(s["topics"].items())
        count, back = total if whole else len, reviews(n, data, rounds)
        without = sum(not t.get("marks") for t in s["topics"].values()) if whole else 0
        exam = exam_of(s)
        said.append('"%s": %s. %g of %g %s stick, %g shaky, %g not started%s' % (n, "exam on %s, %d days left" % (exam, (exam - TODAY).days) if exam else "the exam was on " + s["exam"] if s.get("exam") else "no exam date yet", count(groups["sticks"]), whole or len(s["topics"]),
                    "marks" if whole else "topics", count(groups["shaky"]), count(groups["not started"]), ", %d topic%s without marks" % (without, "s" * (without > 1)) if without else ""))
        for g, some in groups.items():
            for k, t in some:
                said.append("  %s: %s%s%s" % (g, worth(k, t), ", next review %s" % back[k] if back.get(k) else "", ', last mistake: "%s"' % noted(t, 2)[0] if noted(t, 2) and g == "shaky" else ""))
    return "\n".join(said) or nothing()


def show(data, lang):
    import page
    view, rounds = [], last_rounds(data)
    for n, s in ahead(data).items():
        back = reviews(n, data, rounds)
        view.append((n, s.get("exam"), [{"name": k, "marks": t.get("marks", 0), "state": state(t), "days": right_days(t), "due": back.get(k) and str(back[k]), "mistakes": noted(t, 2)[:3]} for k, t in s["topics"].items()]))
    target = os.path.splitext(FILE)[0] + ".html" * (1 + FILE.endswith(".html"))  # no choice: the skill runs this without asking
    write(target, page.render(view, TODAY, lang, calendar(data)[0] if view else (), data["a_day"], over=bool(data["subjects"])))
    return "Written: " + target


# ---------- the command line

def day(text):
    try:
        return read(text)
    except ValueError:
        raise argparse.ArgumentTypeError("write the date as YYYY-MM-DD, not %s" % text)


def marks(text):
    """"Bayes=20" -> ("Bayes", 20), "Bayes" -> ("Bayes", None)"""
    topic, given, number = text.rpartition("=") if "=" in text else (text, "", "")
    try:
        value = float(number.replace(",", ".")) if given else None
    except ValueError:
        value = -1
    if not title(topic) or value is not None and not 0 < value < 1000:
        raise argparse.ArgumentTypeError('write it as "TOPIC=MARKS", not "%s"' % text)
    return title(topic), int(value) if value is not None and value == int(value) else value


def tasks_a_day(text):
    if not text.isdigit() or not 0 < int(text) <= 20:
        raise argparse.ArgumentTypeError("write a number from 1 to 20")
    return int(text)


def arguments():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    s = p.add_subparsers(dest="cmd", required=True)

    def command(name, *options, new=()):
        q = s.add_parser(name, allow_abbrev=False)
        for option in options:
            q.add_argument(option)
        for option in new:
            q.add_argument(option, action="store_true")
        return q
    command("today", "--subject"), command("overview")
    command("page").add_argument("--lang", choices=["en", "de"], default="en")
    command("plan").add_argument("--per-day", type=tasks_a_day, metavar="N")
    q = command("result", "subject", "topic", new=("--new", "--new-subject"))
    q.add_argument("how", choices=HOW), q.add_argument("--note", default=""), q.add_argument("--task", default="")
    command("undo", "subject", "topic")
    command("topics", "subject", new=("--new", "--new-subject")).add_argument("topics", nargs="+", type=marks, metavar="TOPIC=MARKS")
    command("merge").add_argument("names", nargs="+", metavar="SUBJECT FROM INTO")
    command("exam", "subject", new=("--new-subject",)).add_argument("date", type=day)
    q = command("off", new=("--remove",))
    q.add_argument("start", type=day, metavar="FROM"), q.add_argument("end", type=day, metavar="TO")
    given = []
    for word in sys.argv[1:]:  # argparse takes a note like -1/2 for an option
        if given and given[-1] in ("--note", "--task", "--subject"):
            given[-1] += "=" + word
        else:
            given.append(word)
    return p.parse_args(given)


def main():
    a = arguments()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    change = {"result": record, "undo": undo, "topics": register, "merge": merge, "exam": set_exam, "off": days_off}.get(a.cmd) or (pace if a.cmd == "plan" and a.per_day else None)
    try:
        if change:
            with one_after_the_other():
                data = load()
                said = change(data, a)
                write(FILE, json.dumps(data, ensure_ascii=False, indent=1))
            if change is not pace:
                return print(said)
        data = load()
        data["subjects"] = dict(sorted(data["subjects"].items(), key=lambda x: x[1].get("exam", "9")))
        print(today(data, a.subject) if a.cmd == "today" else plan(data) if a.cmd == "plan" else show(data, a.lang) if a.cmd == "page" else overview(data))
    except OSError as e:
        sys.exit("Nothing was changed: %s" % e)


if __name__ == "__main__":
    main()
