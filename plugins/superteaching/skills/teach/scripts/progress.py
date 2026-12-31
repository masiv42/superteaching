#!/usr/bin/env python3
"""Study memory: what was practised, which mistakes were made, what comes next.

  progress.py today [--subject S]                 what to do now, in this order
  progress.py result SUBJECT TOPIC alone|help|wrong [--note 'the mistake'] [--task 'FILE NUMBER'] [--new] [--new-subject]
  progress.py checked SUBJECT 'TOPIC=wrong=MISTAKE' 'TOPIC=alone' ... [--task 'FILE']   a whole solution that was checked,
                                                  --whole if it was a whole past paper in one go
  progress.py undo SUBJECT TOPIC                  takes back the last result of a topic, or the mistake in the same task
  progress.py topics SUBJECT 'TOPIC=MARKS' ...    what the exam asks, with the marks per paper. Only 'TOPIC' if nobody knows them.
                                                  --papers N: how many past papers there are
                                                  --order 'TOPIC' ...: all of them as somebody can learn them who starts from zero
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
worked out from them. How it plans stands in schedule.py.
"""
import argparse, contextlib, datetime as dt, glob, json, os, re, shlex, sys, tempfile, time, unicodedata

sys.dont_write_bytecode = True
import schedule  # what to do on which day, next to this file

NAME, HOW, DAY, read = "study-progress.json", ("alone", "help", "wrong"), dt.timedelta(1), dt.date.fromisoformat
STICKS, SHOWN, PER_DAY, AHEAD = schedule.STICKS, 8, 3, 200  # right days until a topic sticks, topics listed at once, tasks a day unless told otherwise, days a plan shows
WHOLE = {"rehearsal": '"%s": dress rehearsal, a whole past paper against the clock, the newest', "paper": '"%s": whole past paper against the clock, not the newest',  # for (subject, None) in a list of the schedule
         "repair": '"%s": what went wrong in the whole paper', "look": '"%s": last look, your own mistakes and the rules of the course'}  # what the last days before an exam are for
KINDS = "pdf|docx?|docm|pptx?|pptm|xlsx?|xlsm|csv|md|txt|tex|rtf|odt|odp|html?|jpe?g|png|heic|webp|gif|tiff?|java|py|sql|ipynb|zip"  # how the name of a file ends in what was noted as the task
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


def lock_on_windows():
    """Windows cannot lock a folder, so an empty file next to the memory is locked there. None if that does not work within five seconds."""
    file = None
    try:
        import msvcrt
        file = os.open(os.path.join(os.path.dirname(FILE), ".%s.lock" % os.path.basename(FILE)), os.O_RDWR | os.O_CREAT)
        for attempt in range(100):
            try:
                msvcrt.locking(file, msvcrt.LK_NBLCK, 1)
                return file
            except OSError:  # somebody else is writing
                time.sleep(.05)
    except (ImportError, OSError):
        pass
    if file is not None:
        os.close(file)


@contextlib.contextmanager
def one_after_the_other():
    """Two windows or two calls at once would overwrite each other's entry."""
    folder = locked = None
    try:
        import fcntl
        folder = os.open(os.path.dirname(FILE), os.O_RDONLY)
        fcntl.flock(folder, fcntl.LOCK_EX)
    except ImportError:
        locked = lock_on_windows()
    except OSError:  # a mounted folder without locks
        pass
    try:
        yield
    finally:
        if locked is not None:
            with contextlib.suppress(OSError):
                import msvcrt
                msvcrt.locking(locked, msvcrt.LK_UNLCK, 1)
            os.close(locked)
        if folder is not None:
            os.close(folder)


def patiently(action):
    """Windows neither replaces a file that somebody reads at this moment nor opens one that is being replaced. Two seconds are enough for that."""
    for attempt in range(40):
        try:
            return action()
        except PermissionError:
            if os.name != "nt" or attempt == 39:
                raise
            time.sleep(.05)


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
        with patiently(lambda: open(path, encoding="utf-8")) as f:
            raw = json.load(f)
        data["off"] = sorted(str(read(d)) for d in raw.get("off", []))
        data["a_day"] = min(20, max(1, int(raw.get("a_day", PER_DAY))))
        for name, subject in raw["subjects"].items():
            topics = {}
            for topic, t in subject["topics"].items():
                log = sorted(([str(read(e[0])), HOW[HOW.index(e[1])]] + [note(n) for n in (e[2:4] + ["", ""])[:2]] for e in t["log"]), key=lambda e: e[0])
                if log and (read(log[-1][0]) - TODAY).days > 730:  # leaving it out would delete it with the next result
                    sys.exit("Nothing was changed: there is a result of %s, but today is %s on this computer. Correct the date of the computer, or the one in %s." % (log[-1][0], TODAY, path))
                if t.get("note") and log and not any(e[2] for e in log):  # the first version kept only the last one
                    log[-1][2] = note(t["note"])
                join(topics, title(topic), {**({"marks": t["marks"]} if 0 <= t.get("marks", -1) < 1000 else {}), **({"place": t["place"]} if t.get("place") in range(1, 1000) else {}), **({"half": str(read(t["half"]))} if t.get("half") and log else {}), "log": log})
            exam = read(subject["exam"]) if subject.get("exam") else None  # one far away would keep the plan busy for ever
            kept = data["subjects"].setdefault(title(name), {"topics": {}})  # two names can become one when they are cleaned
            for topic, t in topics.items():
                join(kept["topics"], topic, t)
            kept.update({"exam": str(exam)} if exam and (exam - TODAY).days <= 730 else {})
            kept.update({"papers": subject["papers"]} if subject.get("papers") in range(31) else {})
            whole = {**{str(read(d)): line(x) for d, x in subject.get("whole", {}).items()}, **kept.get("whole", {})}
            kept.update({"whole": whole} if whole else {})
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError, RecursionError):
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
    if kept["log"] and topic["log"]:
        kept.pop("half", None)  # practised under two names, so more than the first half
    elif "half" in topic:
        kept["half"] = topic["half"]
    kept["log"] = sorted(kept["log"] + topic["log"], key=lambda e: e[0])
    if "marks" in kept or "marks" in topic:
        kept["marks"] = max(kept.get("marks", 0), topic.get("marks", 0))
    if "place" in kept or "place" in topic:
        kept["place"] = min(kept.get("place", 1000), topic.get("place", 1000))


def write(path, text):
    """A new file takes the place of the old one. Nothing is written through a link."""
    number, new = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".study-progress-")
    try:
        with os.fdopen(number, "w", encoding="utf-8") as f:
            f.write(text)
        patiently(lambda: os.replace(new, path))
    except BaseException:
        os.unlink(new)
        raise


# ---------- what the schedule makes of it. Only results are stored, so a new exam date or days off need no repair

def exam_of(subject):
    """None if there is no date, or if practice went on after it."""
    date = subject.get("exam")
    return read(date) if date and not any(e[0] > date for t in subject["topics"].values() for e in t["log"]) else None


def ahead(data):
    """The subjects whose exam is still to come or has no date."""
    return {n: s for n, s in data["subjects"].items() if exam_of(s) is None or exam_of(s) >= TODAY}


def right_days(topic):
    return schedule.right_days(history(topic), TODAY)


def history(topic):
    return [(read(e[0]), e[1]) for e in topic["log"]]


SHEET = r"(?i)blatt|blätter|sheet|(übung|uebung)(?!sklausur)|exercise|homework|hausaufgabe|tutorial|tutorium"
PAPER = r"(?i)klausur|exam|prüfung|pruefung|past paper"


def paper_of(task):
    """Which past paper a task is from, or nothing. One year is one paper, whatever stands around it. A sheet is none."""
    task = re.sub(r"(?i)(lösungs|loesungs|antwort)blatt", "", unicodedata.normalize("NFC", task))
    if not re.search(PAPER, task) or re.search(SHEET, task):
        return ""
    year = re.search(r"(?:19|20)\d\d", task)
    return year[0] if year else file_of(task)


def paper_days(subject):
    """The days on which a whole past paper was done, and those of them without a mistake."""
    days = sorted(read(d) for d in subject.get("whole", {}))
    return days, {d for d in days if {e[1] for t in subject["topics"].values() for e in t["log"] if e[0] == str(d)} == {"alone"}}


def opened(subject):
    """How many past papers were used for single tasks. None of them can be a whole paper any more."""
    names = ({}, {})
    for t in subject["topics"].values():
        for on, _, _, task in t["log"]:
            if paper_of(task):
                names[on in subject.get("whole", {})][paper_of(task)] = True
    return len(set(names[0]) - set(names[1]))


def begun(topic):
    """Only the first half of its pages and sheet was done so far."""
    return bool(topic.get("half")) and all(e[0] <= topic["half"] for e in topic["log"])


def unexplained(subject, topic):
    """It only came up in a whole paper and went wrong there, like most of that paper: still to be learned. Whoever had half of the
    paper right has learned the topics somewhere, then it is a mistake like any other."""
    if not topic["log"] or topic.get("half") or any(e[0] not in subject.get("whole", {}) or e[1] != "wrong" for e in topic["log"]):
        return False
    came = [{e[1] for e in t["log"] if e[0] == topic["log"][0][0]} for t in subject["topics"].values()]
    return 2 * sum("wrong" in how for how in came) > sum(map(bool, came))


def practised(subject, topic):
    """The results as the schedule needs them."""
    return [] if unexplained(subject, topic) else history(topic)


def whole_paper_today(data, name):
    """Is one planned for today and not done yet?"""
    return (name, None) in todo(data)[:enough(data)]


def note_paper(subject, task="", planned=False, whole=False, at_once=1):
    """Was it a whole past paper? If somebody says so, or if enough of today comes from one: on the day it was planned for three
    topics, or all if there are fewer, on any other nearly three quarters of the marks, handed in at once. A task may be left out.
    Before anybody said what the exam asks, nothing counts as three quarters of it."""
    topics = subject["topics"]
    came = {k for k, t in topics.items() if any(e[0] == str(TODAY) and (paper_of(e[3]) == paper_of(task) if paper_of(task) else not e[3]) for e in t["log"])}
    marks = {k: t["marks"] or 1 for k, t in topics.items() if "marks" in t}
    if whole or (paper_of(task) or not task) and (planned and len(came) >= min(schedule.PAPER, len(topics)) or
                                                 paper_of(task) and min(at_once, len(came)) >= schedule.PAPER and 10 * sum(marks.get(k, 0) for k in came) >= 7 * sum(marks.values()) > 0):
        subject.setdefault("whole", {})[str(TODAY)] = paper_of(task)


def situation(data, calm=None):
    """The topics as the schedule wants them. On the day of its exam a subject is done. Without marks a topic counts as an average one."""
    found, exams, early = [], {exam_of(s) for s in ahead(data).values()} - {None}, this_morning(data)
    two, begins = halves(data, calm), halves(early, calm)

    def so_far(two, data, n, k):
        s, t = data["subjects"][n], data["subjects"][n]["topics"][k]
        return {"log": practised(s, t), "two": (n, k) in two and (begun(t) or not practised(s, t)), "slip": history(t)[-1][0] if unexplained(s, t) else None}
    for n, s in sorted(ahead(data).items(), key=lambda x: x[1].get("exam", "9")):  # for every command the same order, or equal topics get different days
        known, (done, clean) = [t["marks"] for t in s["topics"].values() if t.get("marks")], paper_days(s)  # marks come from past papers: if nobody said how many, there is one more
        papers = max(len(done), s["papers"] - opened(s)) if "papers" in s else bool(known) * (len(done) + 1)
        size = {k: t.get("marks") or (1 if known and t.get("place") else sum(known) / len(known) if known else 1) for k, t in s["topics"].items()}  # what has to be learned but no paper asks for is small
        found += [{"id": (n, k), "subject": n, "share": size[k] / sum(size.values()), "exam": exam_of(s), "place": t.get("place"), "papers": papers, "paper_days": done, "clean": clean, **so_far(two, data, n, k), "morning": so_far(begins, early, n, k), "exams": exams, "over": bool(s.get("exam")) and exam_of(s) is None} for k, t in s["topics"].items() if exam_of(s) != TODAY]
    return found


def forecast(data, a_day=None, rest=True):
    """[(study day, [(subject, topic)])] if everything goes right, and what sticks by the exams."""
    return schedule.forecast(situation(data), TODAY, a_day or data["a_day"], {read(d) for d in data["off"]}, rest)


def todo(data):
    """Everything for today, most useful first. Who asks on a day off wants to do something."""
    return schedule.todo(situation(data), TODAY, data["a_day"], {read(d) for d in data["off"]} - {TODAY})


def enough(data):
    """How many of todo are enough for today."""
    return len(schedule.rest_of_today(situation(data), TODAY, data["a_day"], {read(d) for d in data["off"]} - {TODAY})[0])


def next_days(data, rest=True):
    """(subject, topic) -> the next day it comes up in the plan. Today, if it went wrong today and no other day is left."""
    done = {(n, k) for n, s in data["subjects"].items() for k, t in s["topics"].items() if any(e[0] == str(TODAY) for e in t["log"])}
    found = {x: TODAY for x in todo(data)[:enough(data)] if x in done}
    for on, some in forecast(data, rest=rest)[0]:
        for topic in every(data, some):
            if on > TODAY or topic not in done:
                found.setdefault(topic, on)
    return found


def every(data, some):
    """A whole past paper practises all topics of its subject."""
    return [(n, x) for n, k in some for x in (data["subjects"][n]["topics"] if k is None else [k])]


def promised(data):
    """(subject, topic) -> (day, what belongs behind it). After a result some close the window, others finish the list of
    today first. What the learner is told has to come true for both. For some topics only one of the two leaves a place."""
    stopping, going_on = next_days(data, rest=False), next_days({**data, "off": [d for d in data["off"] if d != str(TODAY)]})  # somebody may finish the list on a day off, too
    sure = {x: (max(on, stopping[x]), " at the latest" * (on != stopping[x])) for x, on in going_on.items() if x in stopping}
    found = {**{x: (on, " if there is time") for x, on in {**stopping, **going_on}.items()}, **sure}
    for (n, k), (on, _) in found.items():  # what never works steps back for the others and only fills an empty place sooner
        last, stuck = schedule.standing(history(data["subjects"][n]["topics"][k]))[1::2]
        if last and on < last + DAY * max(1, stuck - 2):
            found[n, k] = on, " if there is time"
    return found


def told(data):
    """{(subject, topic): day}: the date somebody has been given for each topic that went wrong the last time"""
    wrong = {(n, k) for n, s in ahead(data).items() for k, t in s["topics"].items() if t["log"] and schedule.still_wrong(history(t), history(t)[-1][0])}
    return {x: on for x, (on, behind) in promised(data).items() if x in wrong and "if there is time" not in behind} if wrong else {}


def moved(before, now, but):
    """A result can push back what was promised for another mistake, also for one of an earlier day. Then it is said."""
    later = [x for x, on in before.items() if x not in but and (x not in now or now[x][0] > on)]
    return ['Moved by this: "%s": "%s" %s' % (*x, "now comes back on %s%s" % now[x] if x in now else "has no place any more before the exam") for x in later]


def this_morning(data):
    """Without the results of today. What was announced for today does not change while it is being done."""
    now = str(TODAY)
    topic = lambda t: {**{key: x for key, x in t.items() if key != "half" or x < now}, "log": [e for e in t["log"] if e[0] < now]}
    earlier = lambda s: {**s, "topics": {k: topic(t) for k, t in s["topics"].items()}, "whole": {d: x for d, x in s.get("whole", {}).items() if d < now}}
    return {**data, "subjects": {n: earlier(s) for n, s in data["subjects"].items()}}


def coming(due):
    """What is said about a topic after a result, from promised."""
    return "not planned again" if due is None else "once more today" if due[0] <= TODAY else "back on %s%s" % due


def study_days(exam, on, off):
    return sum(str(on + DAY * i) not in off for i in range((exam - on).days))


def state(topic):
    return "not started" if not topic["log"] else "sticks" if right_days(topic) == STICKS else "shaky"


def noted(topic, column):
    """Mistakes (2) or tasks (3), newest first, each once."""
    return list(dict.fromkeys(e[column] for e in reversed(topic["log"]) if e[column]))


def file_of(task):
    return re.match(r"(?i).*\.(?:%s)\b|.*" % KINDS, task)[0]


def worked_on(subject):
    """The files of all tasks so far, newest first. A past paper somebody has handed in is no dress rehearsal any more."""
    tasks = [e[3] for e in sorted((e for t in subject["topics"].values() for e in t["log"]), key=lambda e: e[0])[::-1] if e[3]]
    files = list(dict.fromkeys(map(file_of, tasks)))
    return ". Worked on so far: %s" % named(files) if files else ""  # all of them: a past paper that is missing here would become the dress rehearsal again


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
    t, planned, half, before = topics.setdefault(topic, {"log": []}), whole_paper_today(data, name), (name, topic) in halves(this_morning(data)), told(data)
    if half and not practised(subject, t):  # today says "first half", so the second one is still to come
        t["half"] = str(TODAY)
    t["log"] = sorted(t["log"] + [[str(TODAY), a.how, note(a.note), note(a.task)]], key=lambda e: e[0])
    note_paper(subject, a.task, planned, a.whole)
    now = promised(data)
    due = now.get((name, topic))
    none = "No review left before the exam" if exam_of(subject) else "At %d tasks a day there is no place for it in the next four weeks" % data["a_day"]
    said = ["Remembered%s. \"%s\": %s, right without help on %d of %d days. %s" % (
        " in " + FILE if HERE else "", topic, a.how, right_days(t), STICKS, none if due is None else "Next review: " + ("today" if due[0] <= TODAY else "%s%s" % due))]
    if not t.get("marks") and not t.get("place") and any(x.get("marks") for x in topics.values()):
        said.append("\"%s\" has no marks. The same kind of task as a known one: merge %s %s KNOWN. Otherwise: topics %s '%s=MARKS'" % (topic, shlex.quote(name), shlex.quote(topic), shlex.quote(name), topic))
    if subject.get("exam", "9") < str(TODAY):
        said.append(about_exam(name, subject, data["off"]))
    return "\n".join(said + moved(before, now, [(name, topic)]))


def checked(data, a):
    """A whole solution somebody had checked: several results at once. Two parts of one topic count as one, a mistake in either stays."""
    name, subject = subject_for(data, a)
    topics = subject["topics"]
    unknown = [k for k, *_ in a.parts if find(topics, k) is None]
    if topics and unknown and not a.new:
        sys.exit("Nothing was recorded. Not known yet: %s. Known topics: %s. Use the known name where it is the same kind of task. If it is really new, add --new." % (named(dict.fromkeys(unknown)), named(topics)))
    planned, before = whole_paper_today(data, name), told(data)
    for k, how, mistake in sorted(a.parts, key=lambda part: part[1] == "wrong"):  # the mistakes last, a right part does not repair them
        t = topics.setdefault(find(topics, k) or k, {"log": []})
        t["log"] = sorted(t["log"] + [[str(TODAY), how, note(mistake), note(a.task)]], key=lambda e: e[0])
    note_paper(subject, a.task, planned, a.whole, len(a.parts))
    back, said = promised(data), ["Remembered%s:" % (" in " + FILE if HERE else "")]
    for k in dict.fromkeys(find(topics, k) for k, *_ in a.parts):
        how = {e[1] for e in topics[k]["log"] if e[0] == str(TODAY)}
        said.append('  "%s": %s, %s' % (k, "wrong" if "wrong" in how else "with help" if "help" in how else "right", coming(back.get((name, k)))))
    return "\n".join(said + moved(before, back, [(name, find(topics, k)) for k, *_ in a.parts]))


def undo(data, a):
    name = find(data["subjects"], a.subject)
    topics = data["subjects"][name]["topics"] if name else {}
    topic = find(topics, a.topic)
    if not topic or not topics[topic]["log"]:
        sys.exit("Nothing was changed. Known topics: %s" % named(k for k, t in topics.items() if t["log"]))
    t = topics[topic]
    day, _, _, task = t["log"][-1]
    slips = [i for i, e in enumerate(t["log"]) if task and e[0] == day and e[3] == task and e[1] == "wrong"]  # finished together after the mistake: they were right after all, so the mistake goes
    day, how, mistake, _ = t["log"].pop(slips[-1] if slips else -1)
    if t.get("half") and not any(e[0] == t["half"] for e in t["log"]):
        del t["half"]
    whole = {d: x for d, x in data["subjects"][name].pop("whole", {}).items() if any(e[0] == d and paper_of(e[3]) == x for t in topics.values() for e in t["log"])}
    data["subjects"][name].update({"whole": whole} if whole else {})
    if not t["log"] and "marks" not in t and "place" not in t:  # it only existed because of this result
        del topics[topic]
    if not topics and "exam" not in data["subjects"][name]:
        del data["subjects"][name]
    return "Taken back: \"%s\", %s on %s%s. Now right without help on %d of %d days." % (topic, how, day, ' ("%s")' % mistake if mistake else "", right_days(t), STICKS)


def register(data, a):
    name, subject = subject_for(data, a)
    topics = subject["topics"]
    given = [k.casefold() for k, _ in a.topics]
    twice = [k for k, _ in a.topics if given.count(k.casefold()) > 1]
    if twice:
        sys.exit("Nothing was changed. The same name twice: %s. Use names that differ within the first 100 characters." % named(dict.fromkeys(twice)))
    unknown = [k for k, _ in a.topics if find(topics, k) is None]
    if unknown and not a.new and any(k.casefold() not in given for k in topics):  # one of these may be meant. If all known ones are named, the others are new
        sys.exit("Nothing was changed. Not known yet: %s. Known topics: %s. Use the known name where it is the same kind of task. If the rest is really new, add --new." % (named(unknown), named(topics)))
    for topic, value in a.topics:
        t = topics.setdefault(find(topics, topic) or topic, {"log": []})
        t["marks"] = value if value is not None else t.get("marks", 0)  # 0: registered, but nobody knows
    order = [find(topics, k) for k in a.order or ()]  # given without a name: none any more
    if None in order:
        sys.exit("Nothing was changed. Not among the topics: %s. Topics: %s" % (named(k for k, there in zip(a.order, order) if not there), named(topics)))
    if a.papers is not None:
        subject["papers"] = a.papers
    for t in topics.values() if a.order is not None else ():
        t.pop("place", None)
    for place, k in enumerate(dict.fromkeys(order), 1):
        topics[k]["place"] = place
    whole = sum(t.get("marks", 0) for t in topics.values())
    without = [k for k, t in topics.items() if not t.get("marks") and not t.get("place")]
    said = "\"%s\": %d topic%s%s" % (name, len(topics), "s" * (len(topics) != 1), ", %g marks" % whole if whole else "")
    first = next(iter(todo(data)), ("", ""))
    if first[0] == name and first[1]:  # not on the day of the dress rehearsal
        said += ". Start with " + worth(first[1], topics[first[1]])
    if any("place" in t for t in topics.values()):
        said += ". Learned in this order while there is time: " + named(sorted((k for k in topics if "place" in topics[k]), key=lambda k: topics[k]["place"]))
    if len(topics) > 2 and not any(t["log"] or "place" in t for t in topics.values()):
        said += "\nIf they start from zero: the same once more with --order 'TOPIC' ..., first what the others need. Otherwise the most marks come first."
    if whole and without:
        said += "\nWithout marks: %s. If one is the same kind of task as a topic with marks: merge %s %s 'TOPIC WITH MARKS'" % (named(without), shlex.quote(name), shlex.quote(without[0]))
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
    dates = sorted(filter(None, (kept.get("exam"), gone.get("exam"))), key=lambda d: (d < str(TODAY), d != kept.get("exam")))  # one that is still ahead goes first
    if "papers" in kept or "papers" in gone:
        kept["papers"] = max(kept.get("papers", 0), gone.get("papers", 0))
    if "whole" in kept or "whole" in gone:
        kept["whole"] = {**gone.get("whole", {}), **kept.get("whole", {})}
    if dates:
        kept["exam"] = dates[0]
    return "\"%s\" is now part of \"%s\": %d topics%s" % (old, new, len(kept["topics"]), ". Exam on %s, the other date %s is gone" % tuple(dates) if len(set(dates)) > 1 else "")


def set_exam(data, a):
    if a.date < TODAY:
        sys.exit("Nothing was changed: %s is over, today is %s. Check the year." % (a.date, TODAY))
    if (a.date - TODAY).days > 730:
        sys.exit("Nothing was changed: %s is more than two years away. Check the year." % a.date)
    name, subject = subject_for(data, a)
    subject["exam"] = str(a.date)
    return "\"%s\": exam on %s, %d days left%s" % (name, a.date, (a.date - TODAY).days, ". That is a Sunday, is the date right?" * (a.date.weekday() == 6))


def days_off(data, a):
    if not 0 <= (a.end - a.start).days < 366:
        sys.exit("Nothing was changed. Write the first day, then the last one, at most a year.")
    if a.end < TODAY and not a.remove:
        sys.exit("Nothing to enter: %s is over, and the plan always starts from today, %s. Days off are for the days ahead." % (a.end, TODAY))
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


def about_papers(name, subject, days, a_day):
    """Which past papers the plan needs for whole days, and which are free for single tasks."""
    whole, remain = [on for on, some in days if (name, None) in some], subject.get("papers", 0) - len(subject.get("whole", {}))
    if subject.get("papers") and remain <= opened(subject):
        return ". No past paper left for a whole day"
    if remain >= 1 and not whole and exam_of(subject) and exam_of(subject) > TODAY:
        if subject.get("whole"):
            return ". Past papers: %d for single tasks" % remain
        if a_day < schedule.PAPER:
            return ". No day for a whole past paper, that takes %d tasks a day. Use them for single tasks" % schedule.PAPER
        return ". No day for a whole past paper so far, %s" % ("keep the newest closed all the same" if (exam_of(subject) - TODAY).days > 3 else "use them for single tasks")
    if remain < 1 or not whole and subject.get("exam"):
        return ""
    single = remain - max(len(whole), 1)
    return ". Past papers: %s, %s" % ("the newest for the dress rehearsal" if len(whole) < 2 else "the newest %d for whole days" % len(whole), "%d for single tasks" % single if single > 0 else "single tasks from the sheets")


def nothing(wanted=None):
    here = os.getcwd()
    below = [os.path.relpath(os.path.dirname(p), here).replace(os.sep, "/") for depth in ("*", "*/*") for p in glob.glob(os.path.join(glob.escape(here), depth, NAME))
             if is_ours(p) and os.path.realpath(p) == os.path.join(os.path.realpath(here), os.path.relpath(p, here))] if HERE and here != os.path.dirname(HOME) else []
    if below:
        return "Nothing recorded in this folder, but there is a memory in %s. Go on in that folder." % (named(n for n in below[:3] if n == title(n)) if below[0] == title(below[0]) else "a folder below")
    return "Nothing recorded yet%s. What does the exam ask? From the past papers: topics SUBJECT 'TOPIC=MARKS' ... Without past papers the chapters: topics SUBJECT 'TOPIC' ..." % (" for " + named([title(wanted)]) if wanted else "")


def nothing_new(data):
    """Subjects still ahead for which nobody has said what the exam asks."""
    return [n for n, s in ahead(data).items() if exam_of(s) != TODAY and not any("marks" in t or not t["log"] for t in s["topics"].values())]


def does_it_fit(data, days, sticks, only=None, lost=True):
    """Whether everything can still stick by the exams. If not: what cannot, even if everything goes right, and whether more a day would help."""
    off = {read(d) for d in data["off"]}
    could = {t["id"]: schedule.possible(t, TODAY, off) for t in situation(data) if t["exam"]}
    topics = list(could)
    if all(x in sticks for x in topics):
        known = topics and not any(n == only or not only for n in nothing_new(data))  # an exam without topics takes time, too
        dateless = [n for n, s in ahead(data).items() if s["topics"] and not s.get("exam") and (not only or n == only)]
        spare = schedule.spare(situation(data), TODAY, data["a_day"], off)  # more than a week is no number to tell, it would only invite to put it off
        return ["Time is enough: at %d tasks a day every topic sticks by its exam, if everything goes right.%s%s" % (data["a_day"], " Days to spare after today: at most %d." % spare if lost and spare <= schedule.CALM else "", " Not counted, no exam date yet: %s." % named(dateless) if dateless else "")] * bool(known)
    touched, said = set(every(data, [x for _, some in days for x in some] + todo(data)[:enough(data)])), []  # who asks on a day off has a list for today, too
    for n in dict.fromkeys(n for n, k in topics if not only or n == only):
        some = data["subjects"][n]["topics"]
        marked = any(t.get("marks") for t in some.values())
        size = {k: t.get("marks", 0) if marked else 1 for k, t in some.items()}
        left = [k for k in some if (n, k) not in sticks]
        if not any(could[n, k] or (n, k) in sticks for k in some):
            said.append('  "%s": three right days are no longer possible for any topic. What you practise now still counts in the exam, most marks first' % n)
        elif left:
            said.append('  "%s": %.4g of %.4g %s' % (n, sum(size[k] for k in some if k not in left), sum(size.values()), "marks" if marked else "topics"))
        never = [k for k in left if (n, k) not in touched and (not some[k]["log"] or some[k]["log"][-1][0] < str(TODAY))]
        if never:
            said[-1] += ". No time left for %s%s" % (", ".join(worth(k, some[k]) for k in never[:5]), " and %d more" % (len(never) - 5) if len(never) > 5 else "")
    if not said:
        return []
    said.insert(0, "Time is short. At %d tasks a day and if everything goes right, this much sticks by the exam:" % data["a_day"])
    more = schedule.enough(situation(data), TODAY, data["a_day"], off)
    while more and more <= 20 and not set(topics) <= forecast(data, more)[1]:  # something was already done today
        more += 1
    if more and more <= 20:
        said.append("With %d tasks a day everything would stick (plan --per-day %d)." % (more, more))
    return said + ["The plan already takes what brings the most marks."]


def today(data, wanted):
    name = find(data["subjects"], wanted) if wanted is not None else None
    subjects = data["subjects"] if wanted is None else {name: data["subjects"][name]} if name else {}
    if not subjects:
        return nothing(wanted)
    turns, (days, sticks) = [x for x in todo(data) if x[0] in subjects], forecast(data)
    said = ["Today is %s%s. Memory: %s" % (TODAY, ", a day off" if str(TODAY) in data["off"] else "", FILE)] + [about_exam(n, s, data["off"]) + about_papers(n, s, days, data["a_day"]) + worked_on(s) for n, s in subjects.items()]
    done = {(n, k) for n, s in data["subjects"].items() for k, t in s["topics"].items() if any(e[0] == str(TODAY) for e in t["log"])}
    places = enough(data) if wanted is None else len(turns)
    first = []
    for n, kind in schedule.belongs([t for t in situation(data) if t["subject"] in subjects], TODAY, schedule.study_days(situation(data), TODAY - schedule.LAST * DAY, {read(d) for d in data["off"]})).items():
        wrong = [k for k in to_repair(data, n, max(subjects[n]["whole"])) if (n, k) in turns[:places]] if kind == "repair" else ()
        if kind == "look" or wrong:
            first.append(n)
            said.append("First " + WHOLE[kind] % n + (": " + named(wrong)) * bool(wrong))
        if kind == "look":  # all of them, also where everything is right by now
            slips = sorted(((e[0], k, e[2], e[3]) for k, t in subjects[n]["topics"].items() for e in t["log"] if e[2]), reverse=True)
            said += ['    "%s": "%s"%s' % (k, slip, " (%s)" % task if task else "") for k, slip, task in list(dict.fromkeys(x[1:] for x in slips))[:12]]
    if turns:
        said.append("In this order:" if places else "With more time, in this order:" if first else "The tasks for today are done. With more time, in this order:" if done else "Today is free, everything fits. With more time, in this order:")
    shown, two, calm, called = max(SHOWN, places * (wanted is None)), halves(data), much_time(data), whole_papers(data)
    for number, (n, k) in enumerate(turns[:shown], 1):
        t = subjects[n]["topics"][k] if k else {}
        said.append("  %d. %s" % (number, WHOLE[called(n, TODAY)] % n) if k is None else " | ".join(['  %d. "%s": %s' % (number, n, worth(k, t)), "%d of %d days" % (right_days(t), STICKS) if practised(subjects[n], t) else "new" + ", first half, an hour" * ((n, k) in two)] + ["second half of it, " + ("an hour" if calm else "40 minutes")] * begun(t)
                               + ['last mistake: "%s"' % m for m in noted(t, 2)[:1]] + ["done: " + named(noted(t, 3))] * bool(noted(t, 3))))
        if number == places < len(turns):
            said.append("  (that is enough for today, the rest only with more time)")
    time, usual = next((minutes(tasks, calm) for on, *_, tasks in calendar(data, days) if on == TODAY), 0), max(60, 40 * data["a_day"])
    if places and wanted is None and time > usual:
        said.append("  Together about %g hours today, more than the usual %g" % (round(time / 60, 1), round(usual / 60, 1)))
    rest = [subjects[n]["topics"][k].get("marks", 0) for n, k in turns[shown:]]
    if rest:
        said.append("  then %d more%s" % (len(rest), " (%g marks)" % sum(rest) if sum(rest) else ""))
    for n, k in sorted(done - set(turns)):
        slips = [e[2] for e in data["subjects"][n]["topics"][k]["log"] if e[0] == str(TODAY) and e[1] == "wrong"]
        if slips and n in subjects:
            said.append('Went wrong today: "%s": "%s"%s, %s' % (n, k, ' ("%s")' % slips[-1] if slips[-1] else "", coming(promised(data).get((n, k)))))
    if not turns and any(t["subject"] in subjects for t in situation(data)):
        ahead_of = [(on, x) for on, some in days for x in every(data, some) if on > TODAY and x[0] in subjects]
        said.append("Nothing%s is due and nothing is new.%s" % (" else" * bool(first), ' It goes on with "%s": "%s" on %s.' % (*ahead_of[0][1], ahead_of[0][0]) if ahead_of else ""))
    empty = [n for n in nothing_new(data) if n in subjects]
    if empty:
        which = shlex.quote(empty[0]) if len(empty) == 1 else "SUBJECT"
        said.append("Nothing new is registered for %s. What do the past papers ask? topics %s 'TOPIC=MARKS' ... Without past papers the chapters: topics %s 'TOPIC' ..." % (named(empty), which, which))
    return "\n".join(said + does_it_fit(data, days, sticks, name))


def whole_papers(data):
    """What a whole paper is called on a day: the last one before an exam is the dress rehearsal."""
    last = {n: on for on, some in forecast(data)[0] for n, k in some if k is None}
    return lambda name, on: "rehearsal" if on >= last.get(name, on) else "paper"


def much_time(data):
    """Can more than a week be lost before the exams, and everything still sticks?"""
    topics, off = [t for t in situation(data, False) if t["exam"]], {read(d) for d in data["off"]}
    return bool(topics) and schedule.slack(topics, TODAY, data["a_day"], schedule.study_days(topics, TODAY, off))


def halves(data, calm=None):
    """The topics whose pages and sheet are spread over their first two days: those with nearly a third of the marks, and with much
    time all that bring a tenth of them or have none."""
    calm, found = much_time(data) if calm is None else calm, set()
    for n, s in data["subjects"].items():
        whole = sum(t.get("marks", 0) for t in s["topics"].values())
        found |= {(n, k) for k, t in s["topics"].items() if calm and exam_of(s) and 10 * t.get("marks", 0) >= whole or 10 * t.get("marks", 0) >= 3 * whole > 0}
    return found


def to_repair(data, name, day):
    """The topics that went wrong in a whole paper on this day and were not practised since."""
    return [k for k, t in sorted(data["subjects"][name]["topics"].items(), key=lambda x: -x[1].get("marks", 0)) if any(e[0] == str(day) and e[1] == "wrong" for e in t["log"]) and not any(e[0] > str(day) for e in t["log"])]


def notes(data, days):
    """{day: [(subject, "repair" or "look")]} for all days of the plan: after a whole paper what went wrong in it, before an exam a last look."""
    topics, found = situation(data), {}
    study = schedule.study_days(topics, TODAY - schedule.LAST * DAY, {read(d) for d in data["off"]})
    for on, some in days:
        if on in study:
            found[on] = [(n, kind) for n, kind in schedule.belongs(topics, on, study).items() if kind == "look" or not any(k is None for _, k in some)]
            real = {n: max(data["subjects"][n].get("whole", {"": ""})) for n, kind in found[on] if kind == "repair" and on == TODAY}  # what really went wrong comes back as a task, that is the repair
            found[on] = [(n, kind) for n, kind in found[on] if n not in real or on == TODAY and set(to_repair(data, n, real[n])) - {k for m, k in some if m == n}]
        topics = [{**t, "paper_days": t["paper_days"] + [on]} if (t["subject"], None) in some else t for t in topics]
    return found


def calendar(data, days):
    """[(first day, last day, subjects with an exam, [(subject, topic, kind)])], free days in a row are one entry. kind: "new", "" for what
    comes back, "half" and "rest" for the two halves of a big topic, without a topic one of WHOLE."""
    two, called = halves(data), whole_papers(data)
    exams, rows, started = {}, [], {(n, k): "rest" if begun(t) else "" for n, s in data["subjects"].items() for k, t in s["topics"].items() if practised(s, t)}
    for n, s in ahead(data).items():
        if exam_of(s):
            exams.setdefault(exam_of(s), []).append(n)
    done = any(e[0] == str(TODAY) for s in data["subjects"].values() for t in s["topics"].values() for e in t["log"])
    belong, days = notes(data, days), {**dict.fromkeys(exams, []), **{on: some for on, some in days if some or on != TODAY or not done}}  # enough for today
    for on in sorted(d for d in days if d <= TODAY + DAY * AHEAD):
        tasks = [(n, None, kind) for n, kind in belong.get(on, ())] + [(n, k, called(n, on) if k is None else started.get((n, k), "half" if (n, k) in two else "new")) for n, k in days[on]]
        started.update({x: "rest" if (*x, "half") in tasks else "" for x in every(data, days[on])})
        if rows and not tasks and on not in exams and not rows[-1][2] and not rows[-1][3] and rows[-1][1] == on - DAY:
            rows[-1][1] = on
        else:
            rows.append([on, on, exams.get(on, []), tasks])
    return rows


NEW, BACK, MINUTES = {"new": "new", "half": "new, first half"}, {"": "", "rest": " (second half)"}, {"new": 60, "half": 60, "rest": 40, "": 20, "repair": 40, "look": 40}  # a whole paper takes 120


def minutes(tasks, calm):
    return sum(60 if calm and kind == "rest" else MINUTES.get(kind, 120) for _, _, kind in tasks)


def stages(rows):
    """[[first day, last day, exams, tasks, free days in it]]: the same in stages. Each begins with something new, a whole paper or
    an exam and lasts until the next one. A free day at its end stands alone, so that the spare time can be seen."""
    found, plain = [], lambda row: not row[2] and all(kind in BACK for _, _, kind in row[3])
    for i, (first, last, exams, tasks) in enumerate(rows):
        before, inside = found[-1] if found else None, tasks or i + 1 < len(rows) and rows[i + 1][3] and plain(rows[i + 1])
        if before and plain(rows[i]) and inside and not before[2] and before[3] and before[1] == first - DAY and all(k for _, k, _ in before[3]):
            known, rest = [x[:2] for x in before[3]], [x[:2] for x in tasks if x[2] == "rest"]
            before[1], before[3] = last, [(*x[:2], "new" if x[2] == "half" and x[:2] in rest else x[2]) for x in before[3]] + [x for x in tasks if x[:2] not in known]
            before[4] += [] if tasks else [first + DAY * n for n in range((last - first).days + 1)]
        else:
            found.append([first, last, exams, tasks, []])
    return found


def plan(data):
    if not ahead(data):
        return "\n".join(about_exam(n, s, data["off"]) for n, s in data["subjects"].items()) or nothing()
    days, sticks = forecast(data)
    rows, most = calendar(data, days), max(60, 40 * data["a_day"])  # minutes on one day
    study = [on for on, _ in days if not any(exam_of(s) == on for s in ahead(data).values())]
    calm = much_time(data)
    spent = [(minutes(tasks, calm), first) for first, *_, tasks in rows]
    more = ["%g on %s" % (round(m / 60, 1), on.strftime("%a %Y-%m-%d")) for m, on in spent if m > most]
    said = ["%s %g hours a day%s, if everything goes right: a new topic takes an hour%s, what comes back 20 minutes, a whole paper with its mistakes two hours. Together about %d hours%s. Worked out again after every result and every day without studying."
            % ("About" if more else "At most", round(most / 60, 1), ", but " + ", ".join(more[:3]) + " and more on %d other days" % (len(more) - 3) * (len(more) > 3) if more else "", " on each of its first two days" if calm else ", a second half 40 minutes", round(sum(m for m, _ in spent) / 60), ", %d would be possible" % round(len(study) * most / 60) if len(study) * most >= sum(m for m, _ in spent) else "")]
    said += [about_exam(n, s, data["off"]) + about_papers(n, s, days, data["a_day"]) for n, s in ahead(data).items()]
    for first, last, exams, tasks, free in stages(rows):
        items = ['exam "%s"' % n for n in exams] + [WHOLE[kind] % n if k is None else '"%s": "%s" (%s)' % (n, k, NEW[kind]) for n, k, kind in tasks if kind not in BACK]
        back = ['"%s": "%s"%s' % (n, k, BACK[kind]) for n, k, kind in tasks if kind in BACK]
        said.append("  %s: %s" % (" to ".join(d.strftime("%a %Y-%m-%d") for d in dict.fromkeys((first, last))), "; ".join(items + ["comes back: " + ", ".join(back)] * bool(back) + ["free: " + ", ".join(d.strftime("%a %Y-%m-%d") for d in free)] * bool(free)) or "free"))
    if any(exam_of(s) and exam_of(s) > TODAY + DAY * AHEAD for s in ahead(data).values()):
        said.append("  Only the next %d days are shown." % AHEAD)
    return "\n".join(said + does_it_fit(data, days, sticks, lost=False))


def overview(data):
    said, back = [], next_days(data)
    for n, s in data["subjects"].items():
        if n not in ahead(data):
            said.append(about_exam(n, s, data["off"]))
            continue
        groups = {g: [(k, t) for k, t in s["topics"].items() if state(t) == g] for g in ("sticks", "shaky", "not started")}
        total = lambda some: sum(t.get("marks", 0) for _, t in some)
        whole = total(s["topics"].items())
        count = total if whole else len
        without = sum(not t.get("marks") for t in s["topics"].values()) if whole else 0
        exam = exam_of(s)
        said.append('"%s": %s. %g of %g %s stick, %g shaky, %g not started%s' % (n, "exam on %s, %d days left" % (exam, (exam - TODAY).days) if exam else "the exam was on " + s["exam"] if s.get("exam") else "no exam date yet", count(groups["sticks"]), whole or len(s["topics"]),
                    "marks" if whole else "topics", count(groups["shaky"]), count(groups["not started"]), ", %d topic%s without marks" % (without, "s" * (without > 1)) if without else ""))
        for g, some in groups.items():
            for k, t in some:
                said.append("  %s: %s%s%s%s" % (g, worth(k, t), ", right on %d of %d days" % (right_days(t), STICKS) if g == "shaky" else "", ", next review %s" % back[n, k] if t["log"] and (n, k) in back else "", ', last mistake: "%s"' % noted(t, 2)[0] if noted(t, 2) and g == "shaky" else ""))
    return "\n".join(said + does_it_fit(data, *forecast(data))) or nothing()


def show(data, lang):
    import page
    view, back, days = [], next_days(data), forecast(data)[0]
    for n, s in ahead(data).items():
        view.append((n, s.get("exam"), [{"name": k, "marks": t.get("marks", 0), "state": state(t), "days": right_days(t), "due": str(back[n, k]) if (n, k) in back else None, "mistakes": noted(t, 2)[:3]} for k, t in s["topics"].items()]))
    target = os.path.splitext(FILE)[0] + ".html" * (1 + FILE.endswith(".html"))  # no choice: the skill runs this without asking
    write(target, page.render(view, TODAY, lang, calendar(data, days) if view else (), data["a_day"], over=bool(data["subjects"])))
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
        raise argparse.ArgumentTypeError("write it as 'TOPIC=MARKS', not '%s'" % text)
    return title(topic), int(value) if value is not None and value == int(value) else value


def part(text):
    """"Bayes=wrong=forgot the 95 %" -> ("Bayes", "wrong", "forgot the 95 %")"""
    m = re.fullmatch(r"(?s)(.+?)=(alone|help|wrong)(?:=(.*))?", text)
    if not m or not title(m[1]):
        raise argparse.ArgumentTypeError("write it as 'TOPIC=alone' or 'TOPIC=wrong=MISTAKE', not '%s'" % text)
    return title(m[1]), m[2], m[3] or ""


def tasks_a_day(text):
    if not text.isdigit() or not 0 < int(text) <= 20:
        raise argparse.ArgumentTypeError("write a number from 1 to 20")
    return int(text)


def number_of_papers(text):
    if not text.isdigit() or int(text) > 30:
        raise argparse.ArgumentTypeError("write a number from 0 to 30")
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
    q.add_argument("how", choices=HOW), q.add_argument("--note", default=""), q.add_argument("--task", default=""), q.add_argument("--whole", action="store_true")
    q = command("checked", "subject", new=("--new", "--new-subject"))
    q.add_argument("parts", nargs="+", type=part, metavar='TOPIC=wrong=MISTAKE'), q.add_argument("--task", default=""), q.add_argument("--whole", action="store_true")
    command("undo", "subject", "topic")
    q = command("topics", "subject", new=("--new", "--new-subject"))
    q.add_argument("topics", nargs="+", type=marks, metavar='TOPIC=MARKS'), q.add_argument("--order", nargs="*", type=lambda text: marks(text)[0], metavar='TOPIC'), q.add_argument("--papers", type=number_of_papers, metavar="N")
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
    if os.name == "nt":  # its code page has no place for many signs, and Claude Code reads UTF-8
        for stream in (sys.stdout, sys.stderr):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = arguments()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    change = {"result": record, "checked": checked, "undo": undo, "topics": register, "merge": merge, "exam": set_exam, "off": days_off}.get(a.cmd) or (pace if a.cmd == "plan" and a.per_day else None)
    try:
        if change:
            with one_after_the_other():
                data = load()
                before = told(data) if change in (register, set_exam, days_off) else {}
                said = "\n".join([change(data, a)] + (moved(before, promised(data), ()) if before else []))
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
