#!/usr/bin/env python3
"""Study progress per subject and a review schedule up to the exam.

  progress.py today [--subject S]                    what to review today, eight topics at most
  progress.py result SUBJECT TOPIC alone|help|wrong [--note "first mistake"]
  progress.py overview                               all subjects with days left
  progress.py exam SUBJECT YYYY-MM-DD                set or change an exam date
  progress.py off FROM TO                            days without studying

File: ~/study-progress.json, change it with the environment variable STUDY_PROGRESS.
alone = correct without help. Counts once per day, and only if the first attempt of the day was right.
A topic sticks after three different days. The gaps are derived from spacing research,
they have not been tested as a complete schedule.
"""
import argparse, datetime as dt, json, os, sys

FILE = os.environ.get("STUDY_PROGRESS") or os.path.expanduser("~/study-progress.json")
LIMIT, DAY, read = 8, dt.timedelta(1), dt.date.fromisoformat
TODAY = read(os.environ["STUDY_TODAY"]) if os.environ.get("STUDY_TODAY") else dt.date.today()


def next_date(days, exam, off):
    """The gap grows with the time left: tomorrow, then about 10 %, then about 30 %, finally just before the exam."""
    left = (exam - TODAY).days
    if days >= 3:
        target = exam - 2 * DAY if left > 2 else TODAY + DAY
    else:
        target = TODAY + dt.timedelta(1 if days == 0 else max(1, round(left * (.10 if days == 1 else .30))))
    while str(target) in off:
        target += DAY
    return str(max(TODAY, min(target, exam - DAY)))


def words(text):
    return {w.strip(",.:()").lower() for w in text.split() if len(w.strip(",.:()")) > 2 and w.lower() not in ("and", "the", "with", "for")}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("today"); q.add_argument("--subject")
    s.add_parser("overview")
    q = s.add_parser("result"); q.add_argument("subject"); q.add_argument("topic"); q.add_argument("how", choices=["alone", "help", "wrong"]); q.add_argument("--note")
    q = s.add_parser("exam"); q.add_argument("name"); q.add_argument("date", type=read)
    q = s.add_parser("off"); q.add_argument("start", type=read); q.add_argument("end", type=read)
    a = p.parse_args()
    data = {"off": [], "subjects": {}}
    if os.path.isfile(FILE):
        with open(FILE, encoding="utf-8") as f:
            data = json.load(f)
    subjects = data["subjects"]
    if a.cmd in ("result", "today") and a.subject and a.subject not in subjects:
        sys.exit("Unknown subject: %s. Known: %s. New: progress.py exam NAME YYYY-MM-DD" % (a.subject, ", ".join(subjects) or "none"))

    if a.cmd == "exam":
        subjects.setdefault(a.name, {"topics": {}})["exam"] = str(a.date)
        print("%s: exam on %s" % (a.name, a.date))
        for t in subjects[a.name]["topics"].values():
            t["due"] = str(max(TODAY, min(read(t["due"]), a.date - DAY)))
    elif a.cmd == "off":
        data["off"] = sorted(set(data["off"]) | {str(a.start + DAY * i) for i in range((a.end - a.start).days + 1)})
        print("Days off: %d" % len(data["off"]))
    elif a.cmd == "result":
        topics = subjects[a.subject]["topics"]
        similar = [k for k in topics if a.topic not in topics and words(k) & words(a.topic)]
        if similar:
            print("New topic. Similar ones exist: %s. If you mean the same, reuse that name." % "; ".join(similar))
        t = topics.setdefault(a.topic, {"days": 0, "log": []})
        first = not any(d == str(TODAY) for d, _ in t["log"])
        if a.how == "wrong" and first:
            t["days"] = max(0, t["days"] - 1)
        elif a.how == "alone" and first:
            t["days"] += 1
        clean = a.how == "alone" and all(h == "alone" for d, h in t["log"] if d == str(TODAY))
        t["log"].append([str(TODAY), a.how])
        t["due"] = next_date(t["days"] if clean else 0, read(subjects[a.subject]["exam"]), data["off"])
        if a.note:
            t["note"] = a.note
        print("%s: %s. Correct without help on %d of 3 days. Next review: %s" % (a.topic, a.how, min(3, t["days"]), t["due"]))
    else:
        active = {n: x for n, x in subjects.items() if read(x["exam"]) >= TODAY}
        if a.cmd == "today":
            due = sorted((x["exam"], t["days"], t["due"], n, k, t.get("note", "")) for n, x in active.items() if not a.subject or n == a.subject for k, t in x["topics"].items() if t["due"] <= str(TODAY))
            print("Review today (%s):" % TODAY if due else "Nothing due. Start a new topic.")
            for _, days, _, n, k, note in due[:LIMIT]:
                print("  %s: %s | %d of 3 days%s" % (n, k, min(3, days), " | last mistake: " + note if note else ""))
            if len(due) > LIMIT:
                print("  … spread %d more over the next days" % (len(due) - LIMIT))
        else:
            for n, x in sorted(active.items(), key=lambda i: i[1]["exam"]):
                t = x["topics"].values()
                print("%s: exam %s, %d days left. Sticks: %d, shaky: %d" % (n, x["exam"], (read(x["exam"]) - TODAY).days, sum(i["days"] >= 3 for i in t), sum(i["days"] < 3 for i in t)))
        return
    with open(FILE + ".new", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(FILE + ".new", FILE)


if __name__ == "__main__":
    main()
