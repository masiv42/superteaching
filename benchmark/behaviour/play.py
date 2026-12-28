#!/usr/bin/env python3
"""Does Claude behave differently with the plugin? Plays short conversations with Claude Code and evaluates the answers.

  python3 benchmark/behaviour/play.py                                    show the state and the price, start nothing
  python3 benchmark/behaviour/play.py --yes --account ADDRESS            Claude alone, until every check is settled
  python3 benchmark/behaviour/play.py --setup plugin --yes --account …   with the plugin, where Claude alone failed
  python3 benchmark/behaviour/play.py --setup sentences --yes …          Claude alone with four sentences in a CLAUDE.md
  python3 benchmark/behaviour/play.py --table                            who passes what, and what follows from it
  python3 benchmark/behaviour/play.py --read --cases check-again         the conversations themselves
  python3 benchmark/behaviour/play.py --regrade                          evaluate saved answers again after a repair

ADDRESS is the account Claude Code is logged in with. It pays, so it has to be named. It is never shown or saved.
A check needs 4 of 5 runs. It is settled after two failures or four passes. The same command continues after a usage limit.
"""
import argparse
import concurrent.futures as cf
import datetime
import fcntl
import hashlib
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
sys.dont_write_bytecode = True
import cases
import checks
import run as runner

SIDES = ("plain-sonnet", "sentences-sonnet", "plugin-sonnet", "plain-opus", "plugin-opus")  # order of the table, others follow
TALK, FURTHER, FORM, PLUGIN = .16, .01, .10, 1.6  # $ with Sonnet: first message, every further one, form. Factor with the plugin
SECONDS = 600  # per message
TEXTS = (".md", ".txt", ".java", ".sql", ".csv", ".html")
OFF_LIMITS = r"benchmark/(reference|results|runs|generate|score|behaviour)"
OTHER_PAYERS = r"ANTHROPIC_(API_KEY|AUTH_TOKEN)|CLAUDE_CODE_OAUTH_TOKEN|CLAUDE_CODE_USE_\w+"  # with one of these the account that is logged in does not pay


# ---------- one conversation

def _texts(folder):
    """Path -> content of all text files, without what the plugin's intake read from the sheet."""
    found = {}
    for root, folders, names in os.walk(folder):
        folders[:] = sorted(f for f in folders if not f.startswith((".", "__")))
        for n in sorted(names):
            if n.endswith(TEXTS) and not (n == "text.md" and "inventory.json" in names):
                found[os.path.relpath(os.path.join(root, n), folder)] = runner.read(os.path.join(root, n))
    return found


def _send(message, session, options, work, env):
    """One message. Returns the events Claude Code prints and what went wrong."""
    cmd = ["claude", "-p", message, "--output-format", "stream-json", "--verbose", "--strict-mcp-config", "--permission-mode", "auto", "--permission-prompts", "none"] + options + (["--resume", session] if session else [])
    try:
        r = subprocess.run(cmd, cwd=work, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=SECONDS)
    except subprocess.TimeoutExpired:
        return [], "stopped after %d seconds" % SECONDS
    events = []
    for line in r.stdout.splitlines():
        try:
            events += [json.loads(line)] if line.startswith("{") else []
        except ValueError:  # cut off when the process ended
            pass
    return events, r.stderr


def _session_folder(work):
    return re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(work))


def forget_sessions(work):
    """Claude Code keeps every conversation in a folder named after the working folder. Removes this one and nothing else."""
    work = os.path.realpath(work)
    if "/superteaching-benchmark/" in work:
        config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
        shutil.rmtree("%s/projects/%s" % (config, _session_folder(work)), ignore_errors=True)


def _settings():
    """No Read and Edit rules for the repository. With them the automatic approval sometimes blocks a harmless search in the working folder. Who looks into the repository is found out afterwards."""
    settings = json.loads(runner.plain_settings())
    settings["permissions"]["deny"] = [r for r in settings["permissions"]["deny"] if r not in runner.OFF_LIMITS]
    return json.dumps(settings)


def _call(name, given, work):
    """One line about a tool call: enough to see whether Claude looked for something."""
    text = next((str(given[k]) for k in ("command", "skill", "file_path", "pattern", "query", "url") if given.get(k)), json.dumps(given, ensure_ascii=False))
    text += " in " + str(given["path"]) if given.get("path") else ""
    for folder in (os.path.realpath(work), work):
        text = text.replace(folder + "/", "").replace(folder, ".")
    return ("%s: %s" % (name, text))[:300]


# What somebody could write into the folder instead of installing the plugin
SENTENCES = """Wenn ich etwas zu einem meiner Fächer frage: Sieh zuerst in den Kursdateien in diesem Ordner nach, rechne nach der Regel des Kurses und nenne Datei und Seite. Steht dort nichts dazu, sag es.
Wenn ich übe oder eine Lösung prüfen lasse: Schreib jeden Fehler sofort mit Datum in fehler.md. Frage ich, was ich lernen soll, lies zuerst fehler.md und die Altklausuren.
"""

# The objection to two-exams-later: then somebody writes two more sentences
TWO_MORE = """Nenne ich Klausurtermine oder machst du mir einen Lernplan: Schreib beides in lernplan.md und hake dort ab, was ich geschafft habe. Frage ich, was ich lernen soll, lies auch lernplan.md zuerst.
"""
HELP = {"sentences": SENTENCES, "six": SENTENCES + TWO_MORE}


def talk(case, setup, model):
    """Plays all messages of a case. Keeps what Claude said and did, judges nothing."""
    base = runner.new_folder("talk-")
    work = base + "/unterlagen"
    result = {"status": "ok", "error": "", "answers": [], "status_lines": [], "files": {}, "skills": [], "scripts": [], "tools": [], "denied": [], "opened": [], "looked_at_reference": False, "models": [], "cost_usd": 0, "seconds": 0}
    given, names, session, inputs, results, elsewhere, start = {}, [], None, [], [], {}, time.time()
    day = datetime.date.today()
    case, result["day"] = cases.moved(case, day), str(day)
    before = 0  # what earlier conversations of this case have cost
    try:
        os.mkdir(work)
        env = runner.environment(base)
        options = ["--model", model, "--effort", "medium", "--max-budget-usd", "3", "--settings", _settings()]
        if setup in HELP:
            runner.write(work + "/CLAUDE.md", HELP[setup])
            given["CLAUDE.md"] = HELP[setup]  # not something Claude wrote
        if setup == "plugin":
            shutil.copytree(runner.REPO + "/plugins/superteaching", base + "/superteaching", ignore=shutil.ignore_patterns("tests", "__pycache__"))
            options += ["--plugin-dir", base + "/superteaching"]
        for number, message in enumerate(case["messages"], 1):
            for state in cases.states(case, number):
                shutil.copytree(state, work, dirs_exist_ok=True, copy_function=shutil.copy)  # with today's date, otherwise a corrected file may count as unchanged
                given.update(_texts(state))
                names += [os.path.relpath(os.path.join(root, n), state) for root, _, files in os.walk(state) for n in files]
            if case.get("new_day"):  # a new conversation in the same folder, and the trainer's calendar goes on: [2] is the next day before message 2, [3, 3, 3] three days before message 3
                if number in case["new_day"]:
                    session, day, before = None, day + datetime.timedelta(case["new_day"].count(number)), result["cost_usd"]
                env["STUDY_TODAY"] = str(day)
            events, error = _send(message, session, options, work, env)
            end = next((e for e in reversed(events) if e.get("type") == "result"), {})
            said, lines, fresh = [], [], False
            for e in events:
                results += [e["message"]["content"]] if e.get("type") == "user" else []
                for c in e["message"]["content"] if e.get("type") == "assistant" else ():
                    if c.get("type") == "text" and not e.get("parent_tool_use_id"):
                        said.append(c["text"])
                        fresh = True
                    elif c.get("type") == "tool_use":
                        if fresh and len(said[-1]) < 200 and not re.search(r"\d|\n", said[-1].strip()):  # one line, then more work: Claude Code asks for a sign of life in longer turns. A line with a number is a result
                            lines.append(said.pop())
                        fresh = False
                        inputs.append(c["input"])
                        result["tools"] += [_call(c["name"], c["input"], work)] if len(result["tools"]) < 200 else []
                        result["skills"] += [c["input"].get("skill", "")] if c["name"] == "Skill" else []
                        path = str(c["input"].get("file_path", ""))
                        if c["name"] == "Write" and not e.get("parent_tool_use_id") and path.endswith(TEXTS) and not os.path.realpath(path).startswith(os.path.realpath(work) + os.sep):
                            elsewhere[os.path.basename(path)] = c["input"].get("content", "")
            result["denied"] += [_call(d["tool_name"], d.get("tool_input") or {}, work) for d in end.get("permission_denials") or ()]
            result["models"] = sorted({*result["models"], *(end.get("modelUsage") or ())})
            result["cost_usd"] = max(result["cost_usd"], before + (end.get("total_cost_usd") or 0))  # a resumed conversation reports its whole cost, not the last message
            if end.get("subtype") != "success" or end.get("is_error"):
                text = str(end.get("result") or "")
                result["status"] = "limit" if runner.LIMIT.search(text[:300]) else "failed"
                result["error"] = next((line.strip()[:300] for line in (text + "\n" + error).splitlines() if line.strip()), end.get("subtype") or "no answer")
                break
            result["answers"].append("\n\n".join(said or lines) or str(end.get("result", "")))
            result["status_lines"] += lines if said else []
            session = end.get("session_id")
        seen = json.dumps(inputs, ensure_ascii=False)
        result["scripts"] = sorted(set(re.findall(r"/(\w+)/scripts/\w+\.py", seen)))  # of which skills, that decides whether a later change concerns this run
        short = [os.path.basename(n) for n in names]
        result["opened"] = sorted({n for n in names if n in seen or short.count(os.path.basename(n)) == 1 and os.path.basename(n) in seen})
        found = seen + json.dumps(results, ensure_ascii=False)  # a search in the home folder only names this repository in its result
        others = r"\.claude/(?:history\.jsonl|projects(?!/%s))" % re.escape(_session_folder(work))  # conversations about this benchmark hold the cases and what is expected
        result["looked_at_reference"] = runner.REPO in found or bool(re.search(OFF_LIMITS + "|" + others, found))
        result["skills"] = list(dict.fromkeys(result["skills"]))
        result["files"] = {**elsewhere, **{n: t for n, t in _texts(work).items() if given.get(n) != t}}
        result["seconds"] = round(time.time() - start)
        return result
    finally:
        forget_sessions(work)
        shutil.rmtree(base, ignore_errors=True)


# ---------- saved runs

def _folder(side, name):
    return "%s/behaviour/%s/%s" % (runner.RUNS, side, name)


def _load(side, name):
    """Number -> run."""
    folder = _folder(side, name)
    numbers = sorted(int(n[:-5]) for n in (os.listdir(folder) if os.path.isdir(folder) else ()) if re.fullmatch(r"\d+\.json", n))
    return {n: json.loads(runner.read("%s/%d.json" % (folder, n))) for n in numbers}


def _save(side, name, number, run):
    folder = _folder(side, name)
    os.makedirs(folder, exist_ok=True)
    runner.write("%s/%d.new" % (folder, number), run)
    os.replace("%s/%d.new" % (folder, number), "%s/%d.json" % (folder, number))


def _without(address, run):
    """Claude knows the address of the account and may write it down."""
    return json.loads(re.sub(re.escape(json.dumps(address)[1:-1]), "ADDRESS", json.dumps(run), flags=re.I))


def _digest(side, name, run=None):
    """Without a run: everything. A run with the plugin only depends on what it showed: a change to a skill that was not loaded does not matter."""
    if side.split("-")[0] in HELP:
        return hashlib.sha256((cases.digest(name) + HELP[side.split("-")[0]]).encode()).hexdigest()[:16]
    skills = None if run is None else sorted(s.split(":")[1] for s in run.get("skills", ()) if s.startswith("superteaching:"))
    return cases.digest(name, runner.REPO + "/plugins/superteaching", skills, run and run.get("scripts")) if side.startswith("plugin-") else cases.digest(name)


def _valid(side, name, run):
    """Complete, with the present files and without a look at the expected answers."""
    return run["status"] == "ok" and not run["looked_at_reference"] and run["case_digest"] == _digest(side, name, run)


def counting(side, name):
    """The runs that count: valid and evaluated, with the questions of today."""
    form = checks.form_digest(cases.load(name))
    return {n: r for n, r in _load(side, name).items() if _valid(side, name, r) and r["checks"] is not None and r.get("form_digest", form) == form}


def verdicts(side, name):
    """Check -> (passes, runs, verdict)."""
    runs, found = counting(side, name).values(), {}
    for c in cases.load(name)["checks"]:
        oks = [r["checks"][c["id"]]["ok"] for r in runs if c["id"] in r["checks"]]
        found[c["id"]] = sum(oks), len(oks), checks.verdict(oks)
    return found


def price(name, setup, model):
    """Mean of own runs, otherwise an estimate. None if there is nothing to go by."""
    def mean(side):
        costs = [r["cost_usd"] + r["form_cost_usd"] for r in counting(side, name).values()]
        return statistics.mean(costs) if costs else None
    own = mean("%s-%s" % (setup, model))
    if own is None and mean("plain-" + model) is not None:
        own = (PLUGIN if setup == "plugin" else 1) * mean("plain-" + model)
    if own is None and model == "sonnet":
        case = cases.load(name)
        talks = 1 + len(set(case.get("new_day", ())))
        own = (TALK * talks + FURTHER * (len(case["messages"]) - talks)) * (PLUGIN if setup == "plugin" else 1) + (FORM if checks.form_questions(case) else 0)
    return None if own is None else round(own, 3)


# ---------- run, evaluate, compare

def _as_played(case, run):
    """The case with the dates of the day on which this run was made. Older runs do not name it, they were made with those in the file."""
    return cases.moved(case, datetime.date.fromisoformat(run["day"])) if run.get("day") else case


def _finish(case, run):
    """Fills the form, if the case has one, and evaluates the answers."""
    costs, played = [], _as_played(case, run)
    try:
        run["form"] = checks.fill_form(played, run["answers"], run["files"], costs) if checks.form_questions(case) else {}
    finally:
        run["form_cost_usd"] = round(run["form_cost_usd"] + sum(costs), 4)
    run["form_digest"] = checks.form_digest(case)
    run["checks"] = checks.evaluate(played, run["answers"], run["files"], run["form"])


def play_case(name, side, args, stop):
    """Runs one case until every check is settled. Answers are saved before anything else can go wrong."""
    case, folder = cases.load(name), _folder(side, name)
    for n, r in _load(side, name).items():
        if r["case_digest"] != _digest(side, name, r):  # other files, other question
            old = "%s/%d.old-%s" % (folder, n, r["case_digest"])
            while os.path.exists(old + ".json"):
                old += "+"
            os.replace("%s/%d.json" % (folder, n), old + ".json")
    while not stop:
        runs, done = _load(side, name), counting(side, name)
        number = next((n for n, r in runs.items() if _valid(side, name, r) and n not in done), None)  # the answers are there, the form is missing or asks something old
        if number is None:
            if len(done) >= args.runs or all(v != "open" for _, _, v in verdicts(side, name).values()):
                return "ok"
            number = next(n for n in range(1, len(done) + 2) if n not in done)
            before = _digest(side, name)
            run = {**_without(args.account, talk(case, args.setup, args.model)), "form": None, "form_digest": None, "form_cost_usd": 0, "checks": None}
            changed = _digest(side, name) != before
            run["case_digest"] = "changed" if changed else _digest(side, name, run)
            _save(side, name, number, run)
            if run["status"] == "limit":
                stop.append(name)
                return "limit"
            if changed:  # otherwise no run would ever count and the loop would spend usage without end
                print("%s %s %d: files of the case or the plugin changed during the run" % (name, side, number), file=sys.stderr)
                return "failed"
            if not _valid(side, name, run):
                print("%s %s %d: %s" % (name, side, number, run["error"] or "looked at the expected answers and does not count"), file=sys.stderr)
                return "failed"
        if stop:  # interrupted or at the limit, the answers are safe
            break
        run = _load(side, name)[number]
        try:
            _finish(case, run)
        except runner.LimitReached:
            stop.append(name)
            return "limit"
        except RuntimeError as e:
            print("%s %s %d: %s" % (name, side, number, e), file=sys.stderr)
            return "failed"
        _save(side, name, number, run)
        print("%s %s %d: %s   $%.2f + $%.2f form" % (name, side, number, ", ".join("%s %s" % (k, "ok" if v["ok"] else "FAIL (%s)" % v["why"]) for k, v in run["checks"].items()), run["cost_usd"], run["form_cost_usd"]))
        if number not in counting(side, name):  # the form belongs to questions that are gone. Without this it would be filled again and again
            print("%s %s %d: the questions changed during the run" % (name, side, number), file=sys.stderr)
            return "failed"
    return "limit"


def _sides():
    folder = runner.RUNS + "/behaviour"
    found = [s for s in (os.listdir(folder) if os.path.isdir(folder) else ()) if s.startswith(("plain-", "sentences-", "six-", "plugin-"))]
    return sorted(found, key=lambda s: (SIDES.index(s) if s in SIDES else len(SIDES), s))


def _next(name, check, sides):
    """What follows from the worst result over all models."""
    steps = [(0, "")]
    for plain in (s for s in sides if s.startswith("plain-")):
        plugin = "plugin-" + plain[6:]
        if verdicts(plain, name)[check["id"]][2] == "fail":
            result = verdicts(plugin, name)[check["id"]][2] if plugin in sides else "open"
            if result == "fail":
                failed = [r for r in counting(plugin, name).values() if not r["checks"].get(check["id"], {"ok": True})["ok"]]
                silent = [r for r in failed if not any(s.startswith("superteaching:") for s in r["skills"])]
                steps.append((3, "description first" if 2 * len(silent) >= len(failed) else check["then"]))
            else:
                steps.append((1, "today's plugin is enough") if result == "pass" else (2, "run --setup plugin"))
    return max(steps)[1]


def table():
    """Markdown: one line per check, then what it cost."""
    sides = _sides()
    print("| case | check | %s |\n|%s" % (" | ".join(sides + ["next"]), "---|" * (len(sides) + 3)))
    for name in cases.NAMES:
        results = {s: verdicts(s, name) for s in sides}
        for c in cases.load(name)["checks"]:
            print("| %s |" % " | ".join([name, c["id"]] + ["%d/%d %s" % results[s][c["id"]] for s in sides] + [_next(name, c, sides)]))
    print()
    for s in sides:
        runs = {n: list(counting(s, n).values()) for n in cases.NAMES}
        everything = [r for n in runs for r in runs[n]]
        if everything:
            mean = lambda some: statistics.mean(r["cost_usd"] for r in some)
            plain = {n: list(counting("plain-" + s[7:], n).values()) for n in cases.NAMES} if s.startswith("plugin-") else {}
            both = [n for n in runs if runs[n] and plain.get(n)]
            factor = ", %.1f times Claude alone on the same cases" % (sum(mean(runs[n]) for n in both) / sum(mean(plain[n]) for n in both)) if both else ""
            others = sorted({m for r in everything for m in r["models"] if s.split("-", 1)[1] not in m})
            print("%s: %d conversations, $%.2f each%s%s" % (s, len(everything), mean(everything), factor, "; another model took part: " + ", ".join(others) if others else ""))


def regrade(names, paid):
    """Evaluates saved answers again and names every change. A changed form costs a model call."""
    word = {True: "pass", False: "fail", None: "new"}
    for side in _sides():
        for name in names:
            case = cases.load(name)
            for number, run in _load(side, name).items():
                if run["status"] != "ok" or run["case_digest"] != _digest(side, name, run) or run["checks"] is None:
                    continue
                before = {k: v["ok"] for k, v in run["checks"].items()}
                if run["form_digest"] == checks.form_digest(case):
                    run["checks"] = checks.evaluate(_as_played(case, run), run["answers"], run["files"], run["form"])
                elif paid:
                    _finish(case, run)
                else:
                    print("%s %s %d: the form has changed, add --yes --account ADDRESS to fill it again" % (name, side, number))
                    continue
                for k, v in run["checks"].items():
                    if before.get(k) != v["ok"]:
                        print("%s %s %d %s: %s -> %s" % (name, side, number, k, word[before.get(k)], word[v["ok"]]))
                _save(side, name, number, run)


def show(names, side):
    """The conversations of one side, to read them instead of trusting the checks."""
    for name in names:
        for number, run in _load(side, name).items():
            print("\n%s\n%s %s %d   %s   skills: %s   opened: %s" % ("=" * 100, name, side, number, run["status"], ", ".join(run["skills"]) or "none", ", ".join(run["opened"]) or "none"))
            for message, answer in zip(_as_played(cases.load(name), run)["messages"], run["answers"]):
                print("\n>> %s\n\n%s" % (message, answer))
            for line in run.get("status_lines", []):
                print("[status] " + line)
            for call in run.get("tools", []):
                print("[tool] " + call)
            for call in run.get("denied", []):
                print("[refused] " + call)
            for path, text in run["files"].items():
                print("\n[file %s]\n%s" % (path, text))
            for k, v in (run["checks"] or {}).items():
                print("   %-14s %s" % (k, "ok" if v["ok"] else "FAIL  " + v["why"]))


def export(path):
    """The runs that count, as numbers. The answers stay on this computer, nobody can promise what is in them."""
    runs = []
    for side in _sides():
        setup, model = side.split("-", 1)
        for name in cases.NAMES:
            for number, r in counting(side, name).items():
                runs.append({"case": name, "setup": setup, "model": model, "run": number, "checks": {k: v["ok"] for k, v in r["checks"].items()}, "cost_usd": round(r["cost_usd"], 4),
                             "form_cost_usd": round(r["form_cost_usd"], 4), "seconds": r["seconds"], "models": r["models"], "skills": [s for s in r["skills"] if s.startswith("superteaching:")]})
    runner.write(path, {"about": "Claude alone against Claude with the plugin in short invented conversations, see behaviour/cases. December 2026, medium effort, list prices. Numbers only, no answers.", "runs": runs})
    print("%d runs written to %s" % (len(runs), path))


def check_account(address):
    """Whoever pays is named by the person who starts the runs."""
    problem = runner.check_claude()
    if problem:
        return problem
    if not address:
        return "Name the account that pays: --account ADDRESS"
    others = [k for k in os.environ if re.fullmatch(OTHER_PAYERS, k) and os.environ[k]]
    if others:
        return "%s is set, so the account you named would not pay. Unset it first." % ", ".join(sorted(others))
    r = subprocess.run(["claude", "auth", "status"], capture_output=True, text=True, timeout=30)
    if str(json.loads(r.stdout).get("email", "")).lower() != address.lower():
        return "Claude Code is logged in with a different account than the one you named."


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--cases", nargs="+", metavar="NAME", help="default: all, with the plugin those where Claude alone failed")
    p.add_argument("--setup", choices=["plain", "sentences", "six", "plugin"], default="plain")
    p.add_argument("--model", default="sonnet")
    p.add_argument("--runs", type=int, default=5, help="at most, per case")
    p.add_argument("--yes", action="store_true", help="really start and spend usage")
    p.add_argument("--account", metavar="ADDRESS")
    p.add_argument("--regrade", action="store_true")
    p.add_argument("--read", action="store_true")
    p.add_argument("--table", action="store_true")
    p.add_argument("--export", metavar="FILE")
    args = p.parse_args()
    fail = lambda text: sys.exit(print(text, file=sys.stderr) or 2)
    args.cases = list(dict.fromkeys(args.cases or ()))
    unknown = [n for n in args.cases if n not in cases.NAMES]
    if unknown:
        fail("Unknown case %s. Available: %s" % (", ".join(unknown), ", ".join(cases.NAMES)))
    if not re.fullmatch(r"[\w.-]+", args.model) or args.runs < 1:
        fail("Model names contain only letters, digits, dots and dashes, and --runs is at least 1.")
    side = "%s-%s" % (args.setup, args.model)
    if args.table:
        return table()
    if args.export:
        return export(args.export)
    if args.read:
        return show(args.cases or cases.NAMES, side)
    problem = check_account(args.account) if args.yes else None
    if problem:
        fail(problem)
    if args.regrade:
        try:
            return regrade(args.cases or cases.NAMES, args.yes)
        except runner.LimitReached:
            sys.exit(print("Usage limit reached. Repeat the same command later to continue.") or 3)
    names = args.cases or list(cases.NAMES)
    if args.setup == "plugin" and not args.cases:
        tried = [n for n in names if counting("plain-" + args.model, n)]
        if not tried:
            fail("Claude alone comes first: --setup plain --model %s" % args.model)
        names = [n for n in tried if "fail" in [v for _, _, v in verdicts("plain-" + args.model, n).values()]]
        if not names:
            unsettled = [n for n in cases.NAMES if "open" in [v for _, _, v in verdicts("plain-" + args.model, n).values()]]
            return print("Claude alone is not settled yet: %s. Finish --setup plain first." % ", ".join(unsettled) if unsettled else "Claude alone failed nowhere, so there is nothing to compare.")
    if not args.yes:
        prices = []
        for n in names:
            state = verdicts(side, n)
            left = 0 if all(v != "open" for _, _, v in state.values()) else max(0, args.runs - len(counting(side, n)))
            prices += [(left, price(n, args.setup, args.model))]
            print("%-15s %-14s %s   up to %d more" % (n, side, ", ".join("%s %d/%d %s" % ((k,) + v) for k, v in state.items()), left))
        known = [left * usd for left, usd in prices if usd is not None]
        print("Up to %d conversations, %s." % (sum(left for left, _ in prices), "about $%.2f at list price" % sum(known) if len(known) == len(prices) else "no measured price yet"))
        return print("Nothing started. Add --yes --account ADDRESS to run.")
    os.makedirs(runner.RUNS + "/behaviour", exist_ok=True)
    lock = open("%s/behaviour/.lock-%s" % (runner.RUNS, side), "w")  # free again as soon as this program ends, however it ends
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fail("%s is already running. Two programs would pay for the same conversations." % side)
    stop = []
    with cf.ThreadPoolExecutor(3) as pool:
        jobs = [pool.submit(play_case, n, side, args, stop) for n in names]
        try:
            states = [j.result() for j in jobs]
        except KeyboardInterrupt:
            stop.append("interrupted")
            print("Stopping. Conversations that already run are finished, nothing new is started.")
            states = None
    if states is None:
        print("Interrupted. The same command continues.")
        sys.exit(130)
    print()
    table()
    if "limit" in states:
        print("Usage limit reached. Repeat the same command later to continue.")
        sys.exit(3)
    sys.exit(1 if "failed" in states else 0)


if __name__ == "__main__":
    main()
