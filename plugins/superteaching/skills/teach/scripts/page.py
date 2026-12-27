"""The study memory to look at. Squared paper: one box is one exam mark, blue ink sticks, pencil is shaky, empty is not started.

What went wrong stands in red in the margin, as on a graded exam. One file, no network, light and dark, can be printed.
"""
import datetime as dt
import html

WORDS = {
    "en": {"title": "What sticks", "marks": "marks", "topics": "topics", "until": "%s until the exam on %s", "none": "no exam date yet", "past": "the exam was on %s", "day": ("day", "days"),
           "sticks": "sticks", "shaky": "shaky", "open": "not started", "legend": ("One box is one mark.", "One box is one topic.", "One box is one mark, without marks one topic."),
           "right": "%d of 3 days right", "next": "back on %s", "now": "due now", "unknown": "no marks", "margin": "Mistakes", "topic": "Topic", "state": "State",
           "plan": "The next days", "pace": "%d tasks a day, if everything goes right", "new": "new", "rehearsal": "dress rehearsal", "paper": "whole past paper", "repair": "mistakes of the dress rehearsal", "look": "last look", "exam": "Exam: %s", "to": " to ", "free": "free", "week": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
           "empty": "Nothing recorded yet.", "over": "The exams are over. Everything is kept.", "from": "As of %s. A topic sticks when it was right without help on three different days.", "date": "%d %b"},
    "de": {"title": "Was sitzt", "marks": "Punkte", "topics": "Themen", "until": "%s bis zur Klausur am %s", "none": "noch kein Klausurtermin", "past": "die Klausur war am %s", "day": ("Tag", "Tage"),
           "sticks": "sitzt", "shaky": "wackelt", "open": "noch nicht angefangen", "legend": ("Ein Kästchen ist ein Punkt.", "Ein Kästchen ist ein Thema.", "Ein Kästchen ist ein Punkt, ohne Punkte ein Thema."),
           "right": "an %d von 3 Tagen richtig", "next": "wieder am %s", "now": "jetzt dran", "unknown": "ohne Punkte", "margin": "Fehler", "topic": "Thema", "state": "Stand",
           "plan": "Die nächsten Tage", "pace": "%d Aufgaben am Tag, wenn alles klappt", "new": "neu", "rehearsal": "Generalprobe", "paper": "ganze Altklausur", "repair": "Fehler der Generalprobe", "look": "letzter Blick", "exam": "Klausur: %s", "to": " bis ", "free": "frei", "week": ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"),
           "empty": "Noch nichts gemerkt.", "over": "Die Klausuren sind vorbei. Alles ist noch da.", "from": "Stand %s. Ein Thema sitzt, wenn es an drei verschiedenen Tagen ohne Hilfe richtig war.", "date": "%d.%m."},
}
DAYS = 7  # so many days of the plan are shown

STYLE = """
:root{color-scheme:light dark;--paper:#fcfbf7;--text:#22241f;--soft:#66675f;--line:#a9bccb;--ink:#1f4f8f;--pencil:#7d8288;--red:#b0281f;--rule:#e4e1d7}
@media (prefers-color-scheme:dark){:root{--paper:#16181b;--text:#e9e7e0;--soft:#a2a39c;--line:#4c5a67;--ink:#7db0f0;--pencil:#969ba2;--red:#f28b81;--rule:#2c3036}}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--text);font:17px/1.45 "Iowan Old Style","Palatino Linotype",Palatino,Charter,Georgia,serif;font-variant-numeric:lining-nums tabular-nums}
main{max-width:1080px;margin:0 auto;padding:56px 32px 72px}
h1{font-size:21px;font-weight:600;margin:0}
.legend{color:var(--soft);margin:8px 0 0;display:flex;flex-wrap:wrap;gap:4px 20px}
.legend span{display:inline-flex;align-items:center;gap:8px}
section{margin-top:56px;break-inside:avoid}
header{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:4px 32px;padding-bottom:12px;border-bottom:1px solid var(--text)}
h2{font-size:30px;line-height:1.15;font-weight:500;margin:0}
.score{font-size:46px;line-height:1;color:var(--ink);margin:0}
.score span{color:var(--soft);font-size:26px}
.score small{font-size:17px;color:var(--soft);margin-left:8px}
.until{flex-basis:100%;color:var(--soft);margin:0}
table{width:100%;border-collapse:collapse}
th,td{text-align:left;vertical-align:top;font-weight:400;padding:14px 24px 14px 0;border-bottom:1px solid var(--rule)}
thead th{color:var(--soft);font-size:15px;padding-top:10px;padding-bottom:6px}
tbody th{width:25%;font-size:18px;line-height:1.3}
.state{width:19%;font-size:15px;line-height:1.4}
.state span{display:block;color:var(--soft)}
.margin{width:24%;border-left:1px solid var(--red);padding:14px 0 14px 16px;color:var(--red);font-size:16px;line-height:1.35}
thead .margin{color:var(--red);padding-top:10px;padding-bottom:6px}
.margin p{margin:0 0 6px}
.boxes{display:grid;grid-template-columns:repeat(20,14px);padding:4px 1px 1px 0}
i{width:15px;height:15px;border:1px solid var(--line);margin:0 -1px -1px 0;display:block}
i.sticks{background:var(--ink);box-shadow:inset 0 0 0 1.5px var(--paper)}
i.shaky{background:repeating-linear-gradient(135deg,var(--pencil) 0 1.4px,transparent 1.4px 3.6px)}
.legend i{flex:none}
.unknown{color:var(--soft);font-size:15px}
.plan tbody th{width:25%;color:var(--soft)}
.plan ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(225px,1fr));gap:2px 20px}
.plan li span{color:var(--soft);font-size:15px;margin-left:6px}
.plan .exam{color:var(--red)}
.plan .free{color:var(--soft);grid-column:1/-1}
footer{margin-top:56px;color:var(--soft);font-size:15px}
@media screen and (max-width:760px){main{padding:32px 20px 48px}section{margin-top:44px}thead{display:none}tr{display:block;padding:14px 0;border-bottom:1px solid var(--rule)}
 th,td,tbody th,.state,.margin{display:block;width:auto;border-bottom:0;padding:2px 0}.margin{padding-left:12px;margin-top:8px}.margin:empty{display:none}.state span{display:inline}}
@media print{:root{--paper:#fff;--text:#000;--soft:#444;--line:#8aa;--ink:#1f4f8f;--pencil:#666;--red:#a00;--rule:#ccc}body{font-size:10.5pt}main{padding:0;max-width:none}i{width:11px;height:11px;print-color-adjust:exact;-webkit-print-color-adjust:exact}
 .boxes{grid-template-columns:repeat(20,10px)}section{margin-top:30px;break-inside:auto}header{break-after:avoid}tr{break-inside:avoid}th,td,.margin{padding-top:7px;padding-bottom:7px}h2{font-size:22px}.score{font-size:32px}.score span{font-size:19px}tbody th{font-size:15px}footer{margin-top:28px}}
"""


def render(subjects, today, lang="en", days=(), pace=3, over=False):
    """subjects: [(name, exam date or None, [{"name", "marks", "state", "days", "due", "mistakes"}])], nearest exam first. days: [(first day, last day, names of exams, [(subject, topic, kind)])], as calendar in progress.py gives them."""
    w, e = WORDS[lang], html.escape
    date = lambda day: ".".join(p.lstrip("0") for p in day.strftime(w["date"]).split(".")) if lang == "de" else day.strftime(w["date"]).lstrip("0")
    read = dt.date.fromisoformat
    look = {"sticks": "sticks", "shaky": "shaky", "not started": "open"}
    parts = []
    for name, exam, topics in subjects:
        topics = sorted(topics, key=lambda t: -t["marks"])
        whole = sum(t["marks"] for t in topics)
        size = lambda t: t["marks"] if whole else 1
        left = (read(exam) - today).days if exam else None
        rows = []
        for t in topics:
            css = look[t["state"]]
            when = "" if css == "open" else w["right"] % t["days"] + (", " + (w["now"] if t["due"] <= str(today) else w["next"] % date(read(t["due"]))) if t["due"] else "")
            boxes = '<td><div class="boxes">%s</div></td>' % ('<i class="%s"></i>' % css * max(1, round(size(t)))) if size(t) else '<td class="unknown">%s</td>' % w["unknown"]
            rows.append('<tr><th scope="row">%s</th>%s<td class="state">%s%s</td><td class="margin">%s</td></tr>' % (
                e(t["name"]), boxes, w[css], " <span>%s</span>" % when if when else "", "".join("<p>%s</p>" % e(m) for m in t["mistakes"]) if css == "shaky" else ""))
        parts.append('<section><header><h2>%s</h2><p class="score">%g<span>/%g</span><small>%s</small></p><p class="until">%s</p></header><table><thead><tr><th>%s</th><th>%s</th><th>%s</th><th class="margin">%s</th></tr></thead><tbody>%s</tbody></table></section>' % (
            e(name), sum(size(t) for t in topics if t["state"] == "sticks"), whole or len(topics), w["marks"] if whole else w["topics"],
            w["none"] if left is None else w["past"] % date(read(exam)) if left < 0 else w["until"] % ("%d %s" % (left, w["day"][left != 1]), date(read(exam))), w["topic"], (w["marks"] if whole else w["topics"]).capitalize(), w["state"], w["margin"], "\n".join(rows)))
    if days:
        rows = []
        for first, last, exams, tasks in days[:DAYS]:
            items = ['<li class="exam">%s</li>' % e(w["exam"] % n) for n in exams]
            items += ["<li>%s<span>%s</span></li>" % (e(k or w[kind]), ", ".join([e(n)] * (len(subjects) > 1) + [w["new"]] * (kind in ("new", "half")))) for n, k, kind in tasks]
            when = w["to"].join("%s %s" % (w["week"][d.weekday()], date(d)) for d in dict.fromkeys((first, last)))
            rows.append('<tr><th scope="row">%s</th><td><ul>%s</ul></td></tr>' % (when, "".join(items) or '<li class="free">%s</li>' % w["free"]))
        parts.append('<section class="plan"><header><h2>%s</h2><p class="until">%s</p></header><table><tbody>%s</tbody></table></section>' % (w["plan"], w["pace"] % pace, "\n".join(rows)))
    marked = [any(t["marks"] for t in topics) for _, _, topics in subjects]
    legend = '<p class="legend"><span>%s</span>%s</p>' % (w["legend"][0 if all(marked) and marked else 2 if any(marked) else 1], "".join('<span><i class="%s" aria-hidden="true"></i>%s</span>' % (c, w[c]) for c in ("sticks", "shaky", "open")))
    return '<!doctype html>\n<html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%s</title><style>%s</style></head>\n<body><main><h1>%s</h1>%s\n%s\n<footer>%s</footer></main></body></html>\n' % (
        lang, w["title"], STYLE, w["title"], legend, "\n".join(parts) or "<section><p>%s</p></section>" % w["over" if over else "empty"], w["from"] % (today.strftime("%d.%m.%Y") if lang == "de" else "%s %d" % (date(today), today.year)))
