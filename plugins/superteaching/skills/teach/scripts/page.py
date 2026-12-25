"""The study memory to look at. Squared paper: one box is one exam mark, blue ink sticks, pencil is shaky, empty is not started.

What went wrong stands in red in the margin, as on a graded exam. One file, no network, light and dark, can be printed.
"""
import datetime as dt
import html
import math

WORDS = {
    "en": {"title": "What sticks", "marks": "marks", "topics": "topics", "until": "%s until the exam on %s", "none": "no exam date yet", "day": ("day", "days"),
           "sticks": "sticks", "shaky": "shaky", "open": "not started", "legend": ("One box is one mark.", "One box is one topic."), "right": "%d of 3 days right", "next": "back on %s", "now": "due now",
           "margin": "Last mistake", "topic": "Topic", "state": "State", "empty": "Nothing recorded yet.", "from": "As of %s. A topic sticks when it was right without help on three different days.", "date": "%d %b"},
    "de": {"title": "Was sitzt", "marks": "Punkte", "topics": "Themen", "until": "%s bis zur Klausur am %s", "none": "noch kein Klausurtermin", "day": ("Tag", "Tage"),
           "sticks": "sitzt", "shaky": "wackelt", "open": "noch nicht angefangen", "legend": ("Ein Kästchen ist ein Punkt.", "Ein Kästchen ist ein Thema."), "right": "an %d von 3 Tagen richtig", "next": "wieder am %s", "now": "jetzt dran",
           "margin": "Letzter Fehler", "topic": "Thema", "state": "Stand", "empty": "Noch nichts gemerkt.", "from": "Stand %s. Ein Thema sitzt, wenn es an drei verschiedenen Tagen ohne Hilfe richtig war.", "date": "%d.%m."},
}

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
.boxes{display:grid;grid-template-columns:repeat(20,14px);padding:4px 1px 1px 0}
i{width:15px;height:15px;border:1px solid var(--line);margin:0 -1px -1px 0;display:block}
i.sticks{background:var(--ink);box-shadow:inset 0 0 0 1.5px var(--paper)}
i.shaky{background:repeating-linear-gradient(135deg,var(--pencil) 0 1.4px,transparent 1.4px 3.6px)}
.legend i{flex:none}
footer{margin-top:56px;color:var(--soft);font-size:15px}
@media (max-width:760px){main{padding:32px 20px 48px}section{margin-top:44px}thead{display:none}tr{display:block;padding:14px 0;border-bottom:1px solid var(--rule)}
 th,td,tbody th,.state,.margin{display:block;width:auto;border-bottom:0;padding:2px 0}.margin{padding-left:12px;margin-top:8px}.margin:empty{display:none}.state span{display:inline}}
@media print{:root{--paper:#fff;--text:#000;--soft:#444;--line:#8aa;--ink:#1f4f8f;--pencil:#666;--red:#a00;--rule:#ccc}body{font-size:11pt}main{padding:0;max-width:none}i{print-color-adjust:exact;-webkit-print-color-adjust:exact}}
"""


def render(subjects, today, lang="en"):
    """subjects: [(name, {"topics": ..., "exam": ...})], nearest exam first."""
    w, e = WORDS[lang], html.escape
    date = lambda text: dt.date.fromisoformat(text).strftime(w["date"]).lstrip("0")
    state = lambda t: "sticks" if t["days"] >= 3 else "shaky" if t["log"] else "open"
    parts = []
    for name, subject in subjects:
        topics = sorted(subject["topics"].items(), key=lambda x: (-x[1].get("marks", 0), x[0]))
        whole = sum(t.get("marks", 0) for _, t in topics)
        size = lambda t: t.get("marks", 0) if whole else 1
        left = (dt.date.fromisoformat(subject["exam"]) - today).days if subject.get("exam") else None
        rows = []
        for topic, t in topics:
            when = "%s%s" % (w["right"] % min(3, t["days"]), ", " + (w["now"] if t["due"] <= str(today) else w["next"] % date(t["due"])) if t.get("due") else "") if t["log"] else ""
            rows.append('<tr><th scope="row">%s</th><td><div class="boxes">%s</div></td><td class="state">%s%s</td><td class="margin">%s</td></tr>' % (
                e(topic), '<i class="%s"></i>' % state(t) * math.ceil(size(t)), w[state(t)], " <span>%s</span>" % when if when else "", e(t.get("note", "")) if state(t) == "shaky" else ""))
        parts.append('<section><header><h2>%s</h2><p class="score">%g<span>/%g</span><small>%s</small></p><p class="until">%s</p></header><table><thead><tr><th>%s</th><th>%s</th><th>%s</th><th class="margin">%s</th></tr></thead><tbody>%s</tbody></table></section>' % (
            e(name), sum(size(t) for _, t in topics if state(t) == "sticks"), whole or len(topics), w["marks"] if whole else w["topics"],
            w["none"] if left is None else w["until"] % ("%d %s" % (left, w["day"][left != 1]), date(subject["exam"])), w["topic"], (w["marks"] if whole else w["topics"]).capitalize(), w["state"], w["margin"], "\n".join(rows)))
    marked = any(t.get("marks") for _, s in subjects for t in s["topics"].values())
    legend = '<p class="legend"><span>%s</span>%s</p>' % (w["legend"][not marked], "".join('<span><i class="%s" aria-hidden="true"></i>%s</span>' % (c, w[c]) for c in ("sticks", "shaky", "open")))
    return '<!doctype html>\n<html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%s</title><style>%s</style></head>\n<body><main><h1>%s</h1>%s\n%s\n<footer>%s</footer></main></body></html>\n' % (
        lang, w["title"], STYLE, w["title"], legend, "\n".join(parts) or "<section><p>%s</p></section>" % w["empty"], w["from"] % date(str(today)))
