"""Decide what to practise on which day.

One idea carries everything. A practice day that is still missing has a latest possible day: 3 missing days
with 10 study days left must happen by study day 8, 9 and 10. All topics can be finished exactly when, for
every x, at most x * per_day missing days have their latest day within the next x study days. So we

1. pick the topics worth the most marks that can still all be finished, every exam to 60 % before one to 100 %,
2. each day take what must not wait first, and fill the other places by a plain order of preference (rank).

The gaps (about 10 %, then 30 % of the time left, a last round before the exam) are derived from spacing research, the
order of preference is a rule of thumb. Neither has been tested on learners. topics: [{"id", "subject", "share" of its
exam, "exam": date or None, "log": [(date, "alone" | "help" | "wrong")], "place": 1, 2, ... in the order in which
somebody who starts from zero can learn them, "papers": how many past papers there are, "paper_days": when a whole one was done, "clean": those of
them without a mistake, "two": are its pages and sheet spread over two days?, "slip": the day on which it went wrong in a whole paper, if nobody has explained it yet, "morning": log, two and slip as of this morning, "exams": the days of all exams, "over": is this practice after the last exam?}] in the order of the course. In a list for a day, (subject, None) is
a whole past paper against the clock. Three tasks fit into two hours: a new topic takes an hour, what comes back 20 minutes.
"""
import datetime as dt
from bisect import bisect_left
from itertools import accumulate, count

DAY = dt.timedelta(1)
STICKS = 3        # right days until a topic sticks
PASS = .6         # passing every exam comes before a perfect mark in one: marks beyond this part of an exam count half
RESCUE = 3        # so many days before an exam that would stay below PASS, it comes before the others in any case
PAPER = 3         # a whole past paper with its mistakes takes the places of so many tasks
PLACES = {"look": 3, "repair": 2}  # so many belong to a subject on its last study day, and on the day after a whole paper
CALM = 7          # with more than so many days to spare there is no hurry with new topics
WEEK = 6          # after so many days in a row one is free, as long as everything fits
LAST = 14         # in so many days before an exam no other day stays empty, but nothing comes back within REST days
REST = 3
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
    if last is None and topic.get("slip"):
        return (0,) + order
    if last is None and short:
        return (2,) + order  # short of time, marks decide between a first look and a repeat
    if last is None:  # marks for each day that is left: the nearer exam starts first, then a lost day does less harm
        return 3, exam is None, -topic["share"] / ((exam - on).days if exam else 1)
    if stuck:  # again tomorrow, but what never works waits a day longer each time, so it cannot block the rest
        gap = max(1, stuck - 2)
    elif half_done(topic):
        gap = 1
    elif exam:
        gap = max((1, 1, 7)[right - 1], round((exam - last).days * (.1, .3, .3)[right - 1]))
    else:
        gap = (3, 7, 21)[right - 1]
    if on >= last + min(gap, LONGEST_GAP) * DAY or exam and last + 2 * DAY < last_round <= on:
        return (-1 if final else 0 if mistake else 2 if right < 3 else 5,) + order
    if stuck and last < on:
        return (6,) + order  # it steps back for others, but does not leave a place empty
    return (4,) + order if short and exam and right < STICKS else None


def in_order(topic, topics, goal):
    """What has to be learned first goes right before the best later topic that waits for it and can still stick (goal). In the
    last days before an exam nothing can, then the marks decide, or the first ones would take the places of what they are for."""
    place = topic.get("place") or 1000
    waiting = [t["share"] for t in topics if not topic["log"] and not t["log"] and t["subject"] == topic["subject"]
               and (t.get("place") or 1000) > place and (t["exam"] is None or t["id"] in goal)]
    return {**topic, "share": max([topic["share"]] + [share + (1000 - place) * 1e-9 for share in waiting])}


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


def slack(topics, on, per_day, study, days=CALM):
    """Can so many study days after this one be lost, and everything still sticks?"""
    later = [d for d in study if d > on]
    return len(later) > days and fits(jobs(topics, later[days], study), per_day)


def half_done(topic):
    """Is only the first half of its pages and sheet done? The second one takes the places of two tasks."""
    return bool(topic.get("two")) and len({d for d, _ in topic["log"]}) == 1


def too_early(topics, on):
    """New topics that wait although there is a place. With more than a week to spare, marks decide how many days a topic has
    before the next one of its subject begins: all of them have begun by half of the time between its first day and its exam. And
    none begins before the last one is finished."""
    wait = set()
    for subject in {t["subject"] for t in topics if t["exam"] and not t["log"]}:
        some = [t for t in topics if t["subject"] == subject]
        first = min((t["log"][0][0] for t in some if t["log"]), default=on)
        if (on - first).days < round((some[0]["exam"] - first).days / 2 * sum(t["share"] for t in some if t["log"])) or any(map(half_done, some)):
            wait |= {t["id"] for t in some if not t["log"] and not t.get("slip")}
    return wait


def prepare(topics, on, per_day, off):
    """What stays the same for a whole plan: study days, topics to finish, is time short?, last rounds."""
    study = [d for d in (on - n * DAY for n in range(LAST, 0, -1)) if d not in off] + study_days(topics, on, off)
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
    starting, relaxed = per_day if short else starts(topics, on, study, per_day), not short and slack(topics, on, per_day, study)
    work = [job for job in jobs(topics, on, study) if job[3] in goal]
    urgent, exams, logs = pressure(work, per_day), {t["id"]: t["exam"] for t in topics}, {t["id"]: t["log"] for t in topics}
    # The next latest day of each topic. A final day more than FRESH days before the exam would not count.
    latest = {name: left - need + 1 for left, need, _, name in work
              if need > 1 or need and (exams[name] - on).days <= FRESH}
    final = {t["id"] for t in topics if t["exam"] and bisect_left(study, t["exam"]) - bisect_left(study, on) == 1}
    ranks = {t["id"]: rank(in_order(t, topics, goal), on, short, rounds.get(t["id"]), t["id"] in final) for t in topics}
    early = too_early(topics, on) if relaxed else set()
    over = {t["id"] for t in topics if t.get("over")}  # an exam that is over waits behind those still to come
    wishes = sorted((i for i in ranks if ranks[i]), key=lambda i: (i in over, ranks[i]))
    fresh = next((i for i in wishes if not logs[i] and i not in over and i not in early), None)
    second, worth = {t["id"] for t in topics if half_done(t)}, {t["id"]: t["share"] for t in topics}
    sure, subject = covered(topics, goal), {t["id"]: t["subject"] for t in topics}
    slot = max(0, per_day - 1 - sum(i in second for i in wishes[:per_day - 1]), sum(ranks[i][0] <= 0 and worth[i] >= worth.get(fresh, 0) for i in wishes))
    if fresh and (per_day > 1 or on.toordinal() % 2) and wishes.index(fresh) > slot:
        wishes.remove(fresh)  # however much is waiting to be repeated, one place a day goes to something new. Only what went wrong and brings as many marks comes before it
        wishes.insert(slot, fresh)
    if per_day >= PAPER and wishes and not short and not relaxed and not any(logs[i] for i in wishes):
        starting, best = max(starting, 2), wishes[0]  # nothing comes back: two hours for new topics, best from two subjects
        wishes = sorted(wishes, key=lambda i: (i != best, i in over, subject[i] == subject[best]))
    order, today = wishes + sorted((i for i in latest if not ranks[i]), key=latest.get), []
    room = per_day
    while len(today) < per_day:
        def pressing(n):
            """Topics that help with the first stretch of days where at least n missing days cannot wait."""
            limit = next((x for x, owed in enumerate(urgent, 1) if owed >= n), 0)
            return [i for i in order if latest.get(i, limit + 1) <= limit and i not in today]
        places = per_day - len(today)
        tomorrow = [i for i in wishes if ranks[i][0] < 0 and logs[i] and standing(logs[i])[0] < STICKS and i not in today]
        calm = [i for i in wishes if room > 0 and i not in today and (logs[i] or i not in early and sum(not logs[x] for x in today) < starting)]
        waits = pressing(places)  # what can no longer stick comes the evening before its exam, but does not take a place another exam needs, unless its own would be failed
        pick = ([i for i in tomorrow if i in goal or not waits or sure[subject[i]] < PASS - 1e-9] or waits or calm or pressing(1))[:1]
        if not pick:
            break
        today, room = today + pick, room - 1 - (pick[0] in second)
        urgent = [n - (latest.get(pick[0], x + 1) <= x) for x, n in enumerate(urgent, 1)]
    first = sorted((i for i in order if i in today), key=lambda i: (i in over, ranks[i] or (9,)))  # the place is kept for something new, but what went wrong is done before it
    return first, [i for i in wishes if i not in today], latest


def enough_of_it(came):
    """Was the whole paper done? At least half of the topics, and as many as it takes places. A paper seldom has all of them."""
    return 2 * sum(came) >= len(came) and sum(came) >= min(PAPER, len(came))


def by_subject(topics):
    """{subject: its topics} for all with an exam and past papers"""
    some = {}
    for t in topics:
        if t["exam"] and t.get("papers"):
            some.setdefault(t["subject"], []).append(t)
    return some


def left(study, on, exam):
    """Study days from this one to the exam, this one included."""
    return bisect_left(study, exam) - bisect_left(study, on)


def rehearsals(topics, per_day, study, short=False):
    """{subject: first day for its dress rehearsal}: the third study day from the end, so that one is left for the mistakes and one
    for a last look, or the second. If other exams take both and there is time, the last one before that is free."""
    taken, found = [], {}
    for subject, some in sorted(by_subject(topics).items(), key=lambda x: x[1][0]["exam"]):
        exam, exams = some[0]["exam"], set(some[0].get("exams", ()))
        end = bisect_left(study, exam)
        slots = [i for i in (end - 3, end - 2) if i >= 0 and taken.count(study[i]) < per_day // PAPER and not (i == end - 3 and study[i] in exams) and not any(left(study, study[i], x) == 1 for x in exams)]
        slots += [] if short else [i for i in range(end - 4, -1, -1) if taken.count(study[i]) < per_day // PAPER and study[i] not in exams and not any(left(study, study[i], x) == 1 for x in exams)]
        if slots and (exam - study[slots[0]]).days <= LAST:
            found[subject] = study[slots[0]]
            taken.append(study[slots[0]])
    return found


def papers_due(topics, on, per_day, study, short=False):
    """Subjects with their dress rehearsal on this day, or on one before if it was missed. Only if two hours fit into a day, every
    topic has come up, a paper is left, and none was done just before."""
    due, first = [], rehearsals(topics, per_day, study, short)
    for subject, some in by_subject(topics).items():
        exam, papers, day = some[0]["exam"], [d for d in some[0].get("paper_days", ()) if d < on], first.get(subject)
        days = left(study, on, exam)
        in_time = days in (2, 3) and (exam - on).days <= LAST and not (days == 3 and on in some[0].get("exams", ())) or day and day <= on and days >= 2
        if in_time and all(any(d < on for d, _ in t["log"]) for t in some) and len(papers) < some[0]["papers"] \
                and not any(left(study, d, exam) <= max(4, left(study, day or on, exam) + 1) for d in papers) and PAPER * (len(due) + 1) <= per_day:
            due.append(subject)
    return due


def another_paper(topics, on, per_day, plan, today):
    """The subject that gets this day for one of its other past papers, or None. Everything has begun, no second half is missing,
    today brings nothing new, and the others lose nothing. If there are several, they are spread over the time until the dress rehearsal. It waits, if it
    can, while something is due that went wrong the last time, and on the day after the paper of another subject: that day is for the mistakes."""
    study, goal, short, _ = plan
    logs, repair = {t["id"]: t["log"] for t in topics}, {s for s, kind in belongs(topics, on, study).items() if kind == "repair"}
    slips = any(standing(logs[i])[2] for i in today)
    if per_day < PAPER or any(not logs[i] for i in today):
        return None
    planned = rehearsals(topics, per_day, study, short)
    for subject, some in sorted(by_subject(topics).items(), key=lambda x: (len(x[1][0].get("paper_days", ())), x[1][0]["exam"])):  # one for every subject before a second one
        exam, papers = some[0]["exam"], some[0].get("paper_days", ())
        more, last, end = some[0]["papers"] - 1 - len(papers), max(papers, default=None), planned.get(subject, exam - 3 * DAY)
        early = left(study, on, end) >= 2
        if more > 0 and early and all(len({d for d, _ in t["log"]}) >= 1 + bool(t.get("two")) for t in some) and (not last or (on - last).days >= max(3, (end - last).days // (more + 1))):
            others = [t for t in topics if t["subject"] != subject]
            exams = {x for x in some[0].get("exams", ()) if x != exam}
            if (slips or repair - {subject}) and any(on < d and left(study, d, end) >= 2 and not any(0 <= (x - d).days <= 3 for x in exams) for d in study):
                continue
            if fits([job for job in jobs(others, on + DAY, study) if job[3] in goal], per_day):
                return subject
    return None


def belongs(topics, on, study):
    """{subject: "look" or "repair"}: the last study day before an exam is for a last look at all mistakes and rules, the day after
    a whole paper for what went wrong in it, if anything did."""
    found, before = {}, max((d for d in study if d < on), default=None)
    for t in topics:
        if t["exam"] and t["exam"] > on:
            last = max((d for d in t.get("paper_days", ()) if d < on), default=None)
            if left(study, on, t["exam"]) == 1:
                found[t["subject"]] = "look"
            elif last and last not in t.get("clean", ()) and last >= (before or on - DAY):
                found[t["subject"]] = "repair"
    return found


def free_day(topics, on, per_day, plan):
    """The day of another exam, and one after six days in a row, as long as a few more could be lost."""
    study, _, short, _ = plan
    busy = {d for t in topics for d, _ in t["log"]}
    exam, week = any(on in t.get("exams", ()) for t in topics), all(on - n * DAY in busy for n in range(1, WEEK + 1))
    return not short and (exam or week) and slack(topics, on, per_day, study, 1 if exam else 3)


def after(topics, on, done):
    """The topics on the next morning, if the ones in done went right."""
    return [{**t, "log": t["log"] + [(on, "alone" if t["log"] else "help")]} if t["id"] in done else t for t in topics if t["exam"] is None or t["exam"] > on + DAY]


def costs_an_exam(topics, on, paper, tasks, per_day, study, short):
    """Does an exam lose marks if a whole paper takes this day instead of the tasks? When time is short only those below PASS
    count: in an invented model of learning this is the one case in which a dress rehearsal does harm then."""
    share = []
    for done in (paper, tasks):
        morning = after(topics, on, done)
        share.append(covered(morning, finishable(jobs(morning, on + DAY, study), per_day)))
    return any(share[0][s] < min(x, PASS if short else 1) - 1e-9 for s, x in share[1].items())


def with_papers(topics, on, per_day, plan):
    """agenda, but a whole past paper comes first and practises all topics of its subject, some days belong to one subject, and
    some are free. (papers, now, more, latest, places)"""
    study, goal, short, _ = plan
    papers, kept = papers_due(topics, on, per_day, study, short), {} if short else {s: PLACES[kind] for s, kind in belongs(topics, on, study).items()}
    evening = {t["subject"] for t in topics if t["exam"] and left(study, on, t["exam"]) == 1}
    open_ = {s: max(2, sum(t["subject"] == s and standing(t["log"])[0] < STICKS for t in topics)) for s in evening}  # a last look takes two places
    while papers and PAPER * len(papers) + sum(n for s, n in open_.items() if s not in papers) > per_day:
        papers.pop()  # on the last study day before another exam its open topics keep their places
    now, more, latest = agenda(topics, on, per_day, plan)

    def with_these(papers):
        others, places = [t for t in topics if t["subject"] not in papers], per_day - PAPER * len(papers)
        first, rest, late = agenda(others, on, places or per_day, plan)
        return papers, first * bool(places), first * (not places) + rest, late, places
    while papers and costs_an_exam(topics, on, {*with_these(papers)[1], *(t["id"] for t in topics if t["subject"] in papers)}, set(now), per_day, study, short):
        papers.pop()
    if not papers and not evening:
        if free_day(topics, on, per_day, plan):
            return [], [], now + more, latest, 0
        extra = another_paper(topics, on, per_day, plan, now)
        papers = [extra] if extra else []
    if papers:
        return with_these(papers)
    if not now and not kept:  # nothing is due: one task more, where the marks are and the last time is long ago
        new = {t["subject"] for t in topics if not t["log"]}
        ago = {t["id"]: (on - standing(t["log"])[1]).days for t in topics if t["exam"] and (t["exam"] - on).days <= LAST and t["subject"] not in new}
        idle = {t["id"]: t["share"] * ago[t["id"]] for t in topics if ago.get(t["id"], 0) >= REST}
        now = [max(idle, key=idle.get)] if idle else []
        return papers, now, [i for i in more if i not in now], latest, per_day
    own = {t["id"] for t in topics if t["subject"] in kept}
    stay = [i for i in now if i in own or i in [x for x in now if x not in own][:max(0, per_day - sum(kept.values()))]]
    if kept and len(stay) < len(now) and fits([job for job in jobs(after(topics, on, stay), on + DAY, study) if job[3] in goal], per_day):
        now, more = stay, [i for i in now if i not in stay] + more
    return papers, now, more, latest, per_day


def rest_of_today(topics, today, per_day, off):
    """(still to do today, worth doing with more time). Planned as of this morning, so finishing a task or
    getting it wrong leaves the rest of the list alone."""
    if today in off:
        return [], []
    topics = alive(topics, today)
    morning = [{**t, "log": [entry for entry in t["log"] if entry[0] < today], **t.get("morning", {}), "paper_days": [d for d in t.get("paper_days", ()) if d < today]} for t in topics]
    plan = prepare(morning, today, per_day, off)
    papers, now, more, latest, places = with_papers(morning, today, per_day, plan)
    done = {t["id"] for t in topics if t["log"] and t["log"][-1][0] == today or t.get("slip") == today}
    parts = {s: [t["id"] in done for t in topics if t["subject"] == s] for s in papers}
    entered = {t["subject"] for t in topics if today in t.get("paper_days", ())}
    whole = [(s, None) for s in papers if s not in entered and not enough_of_it(parts[s])]  # done if at least half of its topics came up
    done -= {t["id"] for t in topics if t["subject"] in papers}
    other, places = done - set(now), max(0, places - len(done))
    now = [i for i in now if i not in done]
    if other:  # something that was not on the list took a place: what cannot wait keeps its own
        first = sorted(now, key=lambda i: latest.get(i, len(plan[0]) + 1))[:places]
        now = [i for i in now if i in first] + [i for i in now if i not in first]
    # No study day left before an exam: first its topics that were not done yet, then once more what went wrong today, then other subjects.
    last = {t["id"]: t for t in topics if t["exam"] and left(plan[0], today, t["exam"]) == 1}
    again = sorted((i for i in last if still_wrong(last[i]["log"], today)), key=lambda i: -last[i]["share"])
    must = [i for i in now[:places] if i in last] + again + [i for i in now[:places] if i not in last]
    before = [i for i in must if i in last and last[i]["subject"] not in papers]  # and before two hours for a later exam
    return before + whole + [i for i in must if i not in before], now[places:] + [i for i in more if i not in done]


def still_wrong(log, today):
    """A mistake of today that no task done alone has followed. Finishing it together repairs nothing."""
    hows = [how for on, how in log if on == today and how != "help"]
    return hows[-1:] == ["wrong"]


def forecast(topics, today, per_day, off, rest=True):
    """What to do on each study day if everything goes right, and what sticks by the exams. Without the rest of today it
    says what comes when somebody stops now."""
    topics = [{**t, "log": list(t["log"]), "paper_days": list(t.get("paper_days", ()))} for t in topics]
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
            if (t["subject"], None) in ids:
                t["paper_days"].append(on)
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
