"""Decide what to practise on which day.

One idea carries everything. A practice day that is still missing has a latest possible day: 3 missing days
with 10 study days left must happen by study day 8, 9 and 10. All topics can be finished exactly when, for
every x, at most x * per_day missing days have their latest day within the next x study days. So we

1. pick the topics worth the most marks that can still all be finished, every exam to 60 % before one to 100 %,
2. each day take what must not wait first, and fill the other places by a plain order of preference (rank).

The gaps (about 10 %, then 30 % of the time left, a last round before the exam) are derived from spacing research, the
order of preference is a rule of thumb. Neither has been tested on learners. topics: [{"id", "subject", "share" of its
exam, "exam": date or None, "log": [(date, "alone" | "help" | "wrong")], "basic": 1, 2, ... if the other topics of the
subject build on it, "papers": are there past papers?, "over": is this practice after the last exam?}] in the order of the course. In a list for a day, (subject, None)
is a whole past paper against the clock, the dress rehearsal.
"""
import datetime as dt
from bisect import bisect_left
from itertools import accumulate, count

DAY = dt.timedelta(1)
STICKS = 3        # right days until a topic sticks
PASS = .6         # passing every exam comes before a perfect mark in one: marks beyond this part of an exam count half
RESCUE = 3        # so many days before an exam that would stay below PASS, it comes before the others in any case
PAPER = 3         # a whole past paper takes the places of so many tasks
FRESH = 60        # a topic only counts on exam day if it was practised in the 60 days before
LONGEST_GAP = 42  # however far the exam is, look at a topic at least this often
LOADS = 2000      # most ways to fill the days that finishable follows at once; only huge timetables reach this


def standing(log):
    """(right days 0-3, last day, mistake on the last day?, times stuck since the last right day)"""
    days = {}
    for on, how in log:
        days.setdefault(on, set()).add(how)
    right, streak = 0, []
    for on in sorted(days):
        streak = [] if days[on] == {"alone"} else streak + ["wrong" in days[on]]
        right = max(0, right - 1) if "wrong" in days[on] else min(right, 2) if streak else min(3, right + 1)
    last = max(days, default=None)
    mistake = "wrong" in days.get(last, ())
    return right, last, mistake, sum(streak) if mistake else len(streak)


def right_days(log, today):
    """0 to 3. What nobody has touched for two months no longer sticks."""
    right, last = standing(log)[:2]
    return min(right, STICKS - 1) if last and (today - last).days > FRESH else right


def missing(topic):
    """Practice days until the topic sits on exam day, if all goes right. The first day of a new topic is with help."""
    right, last = standing(topic["log"])[:2]
    return 4 if last is None else 3 - right or int((topic["exam"] - last).days > FRESH)


def jobs(topics, on, study):
    """[(study days left, missing days, what it is worth, id)] for all topics with an exam."""
    sure, worth = {}, {}
    for t in sorted((t for t in topics if t["exam"]), key=lambda t: (missing(t) > 0, -t["share"])):
        before = sure.get(t["subject"], 0)
        worth[t["id"]] = t["share"] * (1 if before < PASS else .5)
        sure[t["subject"]] = before + t["share"]
    return [(bisect_left(study, t["exam"]) - bisect_left(study, on), missing(t), worth[t["id"]], t["id"])
            for t in topics if t["exam"]]


def pressure(work, per_day):
    """For x = 1, 2, ...: how many missing days have to be done today, or those due within x days no longer fit."""
    due = [0] * (max((left for left, *_ in work), default=0) + 1)
    for left, need, *_ in work:
        for latest in range(left - need + 1, left + 1):
            due[max(0, latest)] += 1
    return [total - per_day * (x - 1) for x, total in enumerate(accumulate(due))][1:]


def fits(work, per_day):
    return all(not need or need <= left for left, need, *_ in work) and all(n <= per_day for n in pressure(work, per_day))


def finishable(work, per_day):
    """The ids worth the most marks that can all still be finished.

    Goes through the topics exam by exam and keeps the best value for each load: the missing days taken so far,
    and how many of them can be over 1, 2 and 3 days before the exam at hand. A topic misses at most 4 days, so
    these four numbers decide what still fits. Counting beyond 3 * per_day changes nothing and is cut off.
    Loads that can no longer reach the value of a first simple answer are dropped, which keeps this fast.
    """
    if fits(work, per_day):
        return {job[3] for job in work}
    chosen = {name for _, need, _, name in work if not need}
    # Of equally good answers the last one tried stays, so go backwards: earlier topics of the course win.
    work = sorted((job for job in work[::-1] if 0 < job[1] <= job[0]), key=lambda job: (job[0], -job[1], -job[2]))
    # The first simple answer: best marks per missing day first.
    good, taken, places, price = [], 0, per_day * max((job[0] for job in work), default=0), 0
    for job in sorted(work, key=lambda job: -job[2] / job[1]):
        good += [job] if fits(good + [job], per_day) else []
        taken += job[1]
        price = price or (taken > places) * job[2] / job[1]  # what one more place would be worth
    goal = sum(job[2] for job in good) - 1e-9
    hope = sum(max(0, share - price * need) for _, need, share, _ in work) + price * places
    best, exam = {(0, 0, 0, 0): (0, ())}, 0
    for left, need, share, name in work:
        hope -= max(0, share - price * need)
        step, exam, old, best = left - exam, left, best, {}
        for (total, *late), (value, names) in old.items():
            late = [late[i - step] if i >= step else 0 for i in range(3)]  # 3 days before this exam, seen from the last
            more = [min(3 * per_day, n + min(need, i)) for i, n in enumerate(late, 1)]
            options = [((total, *late), (value, names))]
            if all(total + need - n <= per_day * (left - i) for i, n in enumerate([0] + more) if i < left):
                options.append(((total + need, *more), (value + share, (name, names))))
            for load, found in options:
                if found[0] + hope - price * load[0] >= goal and (load not in best or best[load][0] < found[0]):
                    best[load] = found
        if len(best) > LOADS:
            promising = sorted(best.items(), key=lambda b: (price * b[0][0] - b[1][0], -sum(b[0][1:])))
            best = dict(promising[:LOADS])
    if not best:
        return chosen | {job[3] for job in good}
    names = min(best.items(), key=lambda b: (-round(b[1][0], 9), b[0]))[1][1]
    while names:
        name, names = names
        chosen.add(name)
    return chosen


def last_rounds(topics, per_day, off):
    """{id: day from which the topic is due one last time}. Counted back from each exam, the last exam first, so
    no place is given away twice. The very last study day stays free to repair what went wrong."""
    rounds, used = {}, {}
    for t in sorted((t for t in topics if t["exam"]), key=lambda t: (t["exam"], t["share"]), reverse=True):
        on = last_day = next(t["exam"] - n * DAY for n in count(1) if t["exam"] - n * DAY not in off)
        while on in off or on == last_day or used.get(on, 0) == per_day:
            on -= DAY
        rounds[t["id"]], used[on] = on, used.get(on, 0) + 1
    return rounds


def rank(topic, on, short, last_round, final=False):
    """Order of preference for this day, smallest first. None: the topic can wait. Before everything else what does not
    stick for an exam that has no study day after this one (final), then what went wrong last time."""
    right, last, mistake, stuck = standing(topic["log"])
    exam, order = topic["exam"], (topic["exam"] is None, -topic["share"])
    if final and right < STICKS and (last is None or last < on):
        return (-1,) + order
    if last is None and short:
        return (2,) + order  # short of time, marks decide between a first look and a repeat
    if last is None:  # marks for each day that is left: the nearer exam starts first, then a lost day does less harm
        return 3, exam is None, -topic["share"] / ((exam - on).days if exam else 1)
    if stuck:  # again tomorrow, but what never works waits a day longer each time, so it cannot block the rest
        gap = max(1, stuck - 2)
    elif exam:
        gap = max((1, 1, 7)[right - 1], round((exam - last).days * (.1, .3, .3)[right - 1]))
    else:
        gap = (3, 7, 21)[right - 1]
    if on >= last + min(gap, LONGEST_GAP) * DAY or exam and last + 2 * DAY < last_round <= on:
        return (-1 if final else 0 if mistake else 2 if right < 3 else 5,) + order
    if stuck and last < on:
        return (6,) + order  # it steps back for others, but does not leave a place empty
    return (4,) + order if short and exam and right < STICKS else None


def with_basics(topic, topics, goal):
    """What others build on goes right before the best topic that waits for it and can still stick (goal). In the last days
    before an exam nothing can, then the marks decide, or the basics would take the places of what they are for."""
    place = topic.get("basic") or 100
    waiting = [t["share"] for t in topics if not topic["log"] and not t["log"] and t["subject"] == topic["subject"]
               and (t.get("basic") or 100) > place and (t["exam"] is None or t["id"] in goal)]
    return {**topic, "share": max([topic["share"]] + [share + (100 - place) * 1e-9 for share in waiting])}


def study_days(topics, today, off):
    """All study days before the last exam. For topics without an exam at least the next four weeks."""
    end = max([t["exam"] for t in topics if t["exam"]] + [today + 28 * DAY] * any(t["exam"] is None for t in topics), default=today)
    return [d for d in (today + n * DAY for n in range((end - today).days)) if d not in off]


def alive(topics, on):
    return [t for t in topics if t["exam"] is None or t["exam"] > on]


def starts(topics, on, study, per_day):
    """How many new topics a day are enough. All of them have begun by half of the time that is left before their exam, the
    second half is for repeating and for what goes wrong. One new topic is an hour, so not more than needed on one day."""
    left = sorted(bisect_left(study, t["exam"] or on + 28 * DAY) - bisect_left(study, on) for t in topics if not t["log"] and not t.get("over"))
    return min(per_day, max([1] + [-(-2 * n // max(days, 1)) for n, days in enumerate(left, 1)]))


def prepare(topics, on, per_day, off):
    """What stays the same for a whole plan: study days, topics to finish, is time short?, last rounds."""
    study = study_days(topics, on, off)
    work = jobs(topics, on, study)
    goal = finishable(work, per_day)
    return study, goal, len(goal) < len(work), last_rounds(topics, per_day, off)


def covered(topics, goal):
    """{subject: share of its exam that can still stick or already does}"""
    share = {}
    for t in topics:
        if t["exam"]:
            share[t["subject"]] = share.get(t["subject"], 0) + t["share"] * (t["id"] in goal or not missing(t))
    return share


def near_first(topics, on, per_day, study, goal):
    """Subjects of the next exam, if the whole day belongs to it: not everything can stick there any more, and the later exams
    lose nothing by waiting. If it would be failed, they may lose something in its last days, as long as they can be passed."""
    day = min((t["exam"] for t in topics if t["exam"]), default=None)
    near, later = {t["subject"] for t in topics if day and t["exam"] == day}, [t for t in topics if t["exam"] and t["exam"] != day]
    now = covered(topics, goal)
    if not later or all(now[s] > 1 - 1e-9 for s in near):
        return set()
    then = covered(later, finishable(jobs(later, day, study), per_day))
    unharmed = lambda level: all(then[s] >= min(now[s], level) - 1e-9 for s in then)
    failing = (day - on).days <= RESCUE and any(now[s] < PASS - 1e-9 for s in near)
    return near if unharmed(1) or failing and unharmed(PASS) else set()


def agenda(topics, on, per_day, plan):
    """(what to do on this day, what else would be worth doing, latest day of each topic), most useful first."""
    study, goal, short, rounds = plan
    near = near_first(topics, on, per_day, study, goal)
    others = [t for t in topics if t["subject"] not in near]
    if near and others:
        now, more, latest = agenda([t for t in topics if t["subject"] in near], on, per_day, plan)
        left = per_day - len(now)
        too, wait, late = agenda(others, on, left or per_day, plan)
        return now + too * bool(left), more + too * (not left) + wait, {**latest, **late}
    starting = per_day if short else starts(topics, on, study, per_day)
    work = [job for job in jobs(topics, on, study) if job[3] in goal]
    urgent, exams, logs = pressure(work, per_day), {t["id"]: t["exam"] for t in topics}, {t["id"]: t["log"] for t in topics}
    # The next latest day of each topic. A final day more than FRESH days before the exam would not count.
    latest = {name: left - need + 1 for left, need, _, name in work
              if need > 1 or need and (exams[name] - on).days <= FRESH}
    final = {t["id"] for t in topics if t["exam"] and bisect_left(study, t["exam"]) - bisect_left(study, on) == 1}
    ranks = {t["id"]: rank(with_basics(t, topics, goal), on, short, rounds.get(t["id"]), t["id"] in final) for t in topics}
    over = {t["id"] for t in topics if t.get("over")}  # an exam that is over waits behind those still to come
    wishes = sorted((i for i in ranks if ranks[i]), key=lambda i: (i in over, ranks[i]))
    fresh = next((i for i in wishes if not logs[i] and i not in over), None)
    if fresh and (per_day > 1 or on.toordinal() % 2) and wishes.index(fresh) >= per_day:
        wishes.remove(fresh)  # however much is waiting to be repeated, one place a day goes to something new
        wishes.insert(per_day - 1, fresh)
    order, today = wishes + sorted((i for i in latest if not ranks[i]), key=latest.get), []
    for places in range(per_day, 0, -1):
        def pressing(n):
            """Topics that help with the first stretch of days where at least n missing days cannot wait."""
            limit = next((x for x, owed in enumerate(urgent, 1) if owed >= n), 0)
            return [i for i in order if latest.get(i, limit + 1) <= limit and i not in today]
        tomorrow = [i for i in wishes if ranks[i][0] < 0 and logs[i] and standing(logs[i])[0] < STICKS and i not in today]
        calm = [i for i in wishes if i not in today and (logs[i] or sum(not logs[x] for x in today) < starting)]
        pick = (tomorrow or pressing(places) or calm or pressing(1))[:1]
        if not pick:
            break
        today += pick
        urgent = [n - (latest.get(pick[0], x + 1) <= x) for x, n in enumerate(urgent, 1)]
    return [i for i in order if i in today], [i for i in wishes if i not in today], latest


def enough_of_it(came):
    """Was the whole paper done? At least half of the topics, and as many as it takes places. A paper seldom has all of them."""
    return 2 * sum(came) >= len(came) and sum(came) >= min(PAPER, len(came))


def papers_due(topics, on, per_day, study=()):
    """Subjects for which a whole past paper is due on this day: three days before the exam, or two if that day was missed. Late
    enough to know everything, early enough to repair something. Only if two hours fit into a day, every topic has come up,
    and no day of the last week had all of them already."""
    due, exams = [], {t["subject"]: t["exam"] for t in topics}
    for subject in dict.fromkeys(t["subject"] for t in topics if t["exam"] and t.get("papers") and (2 <= (t["exam"] - on).days <= 3
                                 or 3 < (t["exam"] - on).days <= 7 and bisect_left(study, t["exam"] - DAY) - bisect_left(study, on) == 1)):  # both days off: the last study day before them
        logs = [{day for day, _ in t["log"] if day < on} for t in topics if t["subject"] == subject]
        whole = set.intersection(*logs)
        if (exams[subject] - on).days == 2 and enough_of_it([on - DAY in days for days in logs]) and subject in papers_due(topics, on - DAY, per_day):
            continue  # done yesterday, as rest_of_today says it: a paper seldom has every topic
        if all(logs) and not any(day >= on - 6 * DAY for day in whole) and PAPER * (len(due) + 1) <= per_day:
            due.append(subject)
    return due


def with_papers(topics, on, per_day, plan):
    """agenda, but a whole past paper comes first and practises all topics of its subject. (papers, now, more, latest, places)"""
    study, papers = plan[0], papers_due(topics, on, per_day, plan[0])
    evening = [t["subject"] for t in topics if t["exam"] and bisect_left(study, t["exam"]) - bisect_left(study, on) == 1 and standing(t["log"])[0] < STICKS]
    while papers and PAPER * len(papers) + sum(s not in papers for s in evening) > per_day:
        papers.pop()  # on the last study day before another exam its open topics keep their places
    others, places = [t for t in topics if t["subject"] not in papers], per_day - PAPER * len(papers)
    now, more, latest = agenda(others, on, places or per_day, plan)
    return papers, now * bool(places), now * (not places) + more, latest, places


def rest_of_today(topics, today, per_day, off):
    """(still to do today, worth doing with more time). Planned as of this morning, so finishing a task or
    getting it wrong leaves the rest of the list alone."""
    if today in off:
        return [], []
    topics = alive(topics, today)
    morning = [{**t, "log": [entry for entry in t["log"] if entry[0] < today]} for t in topics]
    plan = prepare(morning, today, per_day, off)
    papers, now, more, latest, places = with_papers(morning, today, per_day, plan)
    done = {t["id"] for t in topics if t["log"] and t["log"][-1][0] == today}
    parts = {s: [t["id"] in done for t in topics if t["subject"] == s] for s in papers}
    whole = [(s, None) for s in papers if not enough_of_it(parts[s])]  # done if at least half of its topics came up
    done -= {t["id"] for t in topics if t["subject"] in papers}
    other, places = done - set(now), max(0, places - len(done))
    now = [i for i in now if i not in done]
    if other:  # something that was not on the list took a place: what cannot wait keeps its own
        first = sorted(now, key=lambda i: latest.get(i, len(plan[0]) + 1))[:places]
        now = [i for i in now if i in first] + [i for i in now if i not in first]
    # No study day left before an exam: first its topics that were not done yet, then once more what went wrong today, then other subjects.
    last = {t["id"]: t for t in topics if t["exam"] and bisect_left(plan[0], t["exam"]) == 1}
    again = sorted((i for i in last if still_wrong(last[i]["log"], today)), key=lambda i: -last[i]["share"])
    must = [i for i in now[:places] if i in last] + again + [i for i in now[:places] if i not in last]
    return whole + must, now[places:] + [i for i in more if i not in done]


def still_wrong(log, today):
    """A mistake of today that no task done alone has followed. Finishing it together repairs nothing."""
    hows = [how for on, how in log if on == today and how != "help"]
    return hows[-1:] == ["wrong"]


def forecast(topics, today, per_day, off, rest=True):
    """What to do on each study day if everything goes right, and what sticks by the exams. Without the rest of today it
    says what comes when somebody stops now."""
    topics = [{**t, "log": list(t["log"])} for t in topics]
    days = []
    for on in study_days(topics, today, off):
        live = alive(topics, on)
        if on == today:
            ids = rest_of_today(topics, today, per_day, off)[0] if rest else []
        else:
            papers, now, *_ = with_papers(live, on, per_day, prepare(live, on, per_day, off))  # every morning anew, as today does it
            ids = [(s, None) for s in papers] + now
        days.append((on, ids))
        for t in topics:
            if t["id"] in ids or (t["subject"], None) in ids:
                t["log"].append((on, "alone" if t["log"] else "help"))
    return days, {t["id"] for t in topics if t["exam"] and not missing(t)}


def possible(topic, today, off):
    """Are there enough study days left for this topic, if it had them all to itself?"""
    return missing(topic) <= len(study_days([topic], today, off))


def enough(topics, today, per_day, off):
    """The smallest number of tasks a day, more than now, with which everything can still stick. None: not even 20."""
    work = jobs(topics, today, study_days(topics, today, off))
    return next((n for n in range(per_day + 1, 21) if fits(work, n)), None)


def spare(topics, today, per_day, off):
    """How many study days after today can be lost in a row, and everything can still stick."""
    study = study_days([t for t in topics if t["exam"]], today, off)
    after = [on for on in study if on > today]
    return max([n for n, on in enumerate(after) if fits(jobs(topics, on, study), per_day)], default=0)


def todo(topics, today, per_day, off):
    """The whole list for today, most useful first."""
    now, more = rest_of_today(topics, today, per_day, off)
    return now + more
