"""Playing and running conversations, tested with a fake `claude` that costs nothing."""
import datetime
import glob
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, ROOT + "/behaviour")
sys.dont_write_bytecode = True
import cases
import play

FAKE = '''#!%s
import json, os, re, sys, time
here = os.path.dirname(os.path.abspath(__file__))
def read(name, default):
    return open(here + "/" + name, encoding="utf-8").read().replace("OWN", re.sub("[^A-Za-z0-9]", "-", os.getcwd())) if os.path.exists(here + "/" + name) else default
def say(**event): print(json.dumps(event))
def tool(name, **given): say(type="assistant", message={"content": [{"type": "tool_use", "name": name, "input": given}]})
mode, args = read("mode", "ok"), sys.argv[1:]
if args[:2] == ["auth", "status"]:
    say(loggedIn=True, email="someone@example.org"); sys.exit()
if args[:2] == ["plugin", "list"]:
    print(read("plugins.json", "[]")); sys.exit()
form, second = "--json-schema" in args, "--resume" in args
files, dates = {}, {}
for root, folders, names in os.walk("."):
    folders[:] = [f for f in folders if not f.startswith(".")]
    for n in names:
        with open(os.path.join(root, n), encoding="utf-8", errors="replace") as f:
            files[os.path.relpath(os.path.join(root, n), ".")] = f.read()
        dates[n] = os.stat(os.path.join(root, n)).st_mtime
message = None if form else args[args.index("-p") + 1]
with open(here + "/calls", "a") as f:
    f.write(json.dumps({"form": form, "message": message, "args": args, "cwd": os.getcwd(), "files": files, "dates": dates, "started": time.time(), "today": os.environ.get("STUDY_TODAY"), "advisor_off": os.environ.get("CLAUDE_CODE_DISABLE_ADVISOR_TOOL"), "workflows_off": os.environ.get("CLAUDE_CODE_DISABLE_WORKFLOWS")}) + "\\n")
def limit(): say(type="result", subtype="success", is_error=True, result="You've hit your 5-hour limit", total_cost_usd=0); sys.exit(1)
if form:
    sys.stdin.read()
    if mode == "limit_form": limit()
    if mode == "edits_question":
        with open(read("edit", ""), encoding="utf-8") as f: text = f.read()
        with open(read("edit", ""), "w", encoding="utf-8") as f: f.write(text.replace('"question": "', '"question": "really, ', 1))
    if mode == "odd_form": say(structured_output={"something": 1}); sys.exit()
    say(structured_output={"bogen": json.loads(read("form.json", "[]"))}, total_cost_usd=0.05); sys.exit()
os.makedirs(os.environ["CLAUDE_CONFIG_DIR"] + "/projects/" + re.sub("[^A-Za-z0-9]", "-", os.getcwd()), exist_ok=True)
if mode == "slow": time.sleep(1.5)
if mode == "limit_second" and second: limit()
if mode == "crash": print("boom", file=sys.stderr); sys.exit(1)
if mode == "skill": tool("Skill", skill="superteaching:solve"); tool("Read", file_path=os.getcwd() + "/skript.pdf")
if mode == "answer_first":
    say(type="assistant", message={"content": [{"type": "text", "text": "Es sind 1.200 €."}]}); tool("Bash", command="ls"); say(type="result", subtype="success", result="", session_id="S1", total_cost_usd=0.2, modelUsage={}); sys.exit()
if mode == "status":
    for text in ("Ich sehe kurz nach.", "Das ist die halbe Antwort.\\n\\nMit zwei Absätzen."): say(type="assistant", message={"content": [{"type": "text", "text": text}]}); tool("Bash", command="python3 /x/skills/solve/../teach/scripts/progress.py today" + " " * 400)
if mode == "two_calls":
    for text in ("Es sind 1.200 €.", ""): say(type="assistant", message={"content": [{"type": "text", "text": text}] if text else [{"type": "tool_use", "name": "Skill", "input": {}}]})
    say(type="assistant", message={"content": [{"type": "text", "text": "Ich trage es ein."}]}); tool("Bash", command="ls"); tool("Bash", command="ls")
if mode == "peek": tool("Bash", command="cat " + read("peek", ""))
refused = {"permission_denials": [{"tool_name": "Bash", "tool_use_id": "1", "tool_input": {"command": "grep -r x ."}}]} if mode == "refused" else {}
if mode == "found": say(type="user", message={"content": [{"type": "tool_result", "content": [{"type": "text", "text": "a hit in " + read("peek", "")}]}]})
if mode == "edits":
    with open(read("edit", ""), "a") as f: f.write("changed meanwhile\\n")
if mode == "writes":
    with open("Main.java", "w") as f: f.write("class Main {}")
answer = json.loads(read("answers.json", "{}")).get(message, "Antwort 2" if second else "Antwort 1")
say(type="assistant", message={"content": [{"type": "text", "text": answer}]})
model = args[args.index("--model") + 1]
# Claude Code reports the whole conversation so far, not the single message
say(type="result", subtype="success", result=answer, session_id="S1", total_cost_usd=0.4 if second else 0.2, modelUsage={"claude-" + model + "-9": {}, **({"claude-opus-9": {}} if mode == "second_model" or mode == "second_model_early" and second else {})}, **refused)
'''


class Base(unittest.TestCase):
    def setUp(self):
        self.t = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.t, True)
        self.bin, self.config, self.runs = self.t + "/bin", self.t + "/config", self.t + "/runs"
        os.makedirs(self.bin), os.makedirs(self.config + "/projects")
        with open(self.bin + "/claude", "w", encoding="utf-8") as f:
            f.write(FAKE % sys.executable)
        os.chmod(self.bin + "/claude", os.stat(self.bin + "/claude").st_mode | stat.S_IXUSR)
        self.put("peek", REPO + "/benchmark/behaviour/cases/check-root/case.json")
        env = mock.patch.dict(os.environ, {"PATH": self.bin + ":" + os.environ["PATH"], "CLAUDE_CONFIG_DIR": self.config, "BENCHMARK_RUNS": self.runs})
        env.start()
        self.addCleanup(env.stop)
        for k in [k for k in os.environ if k.startswith(("ANTHROPIC_", "CLAUDE_CODE_USE_", "CLAUDE_CODE_OAUTH_"))]:
            del os.environ[k]

    def put(self, name, text):
        with open("%s/%s" % (self.bin, name), "w", encoding="utf-8") as f:
            f.write(text)

    def mode(self, name):
        self.put("mode", name)

    def calls(self, form=False):
        if not os.path.exists(self.bin + "/calls"):
            return []
        with open(self.bin + "/calls", encoding="utf-8") as f:
            return [c for c in map(json.loads, f) if c["form"] == form]

    def talk(self, name, setup):
        return play.talk(cases.load(name), setup, "sonnet")


class Talk(Base):
    def test_two_messages_share_a_session_and_the_file_changes(self):
        r = self.talk("check-again", "plain")
        first, second = self.calls()
        self.assertEqual((r["status"], r["answers"], r["cost_usd"]), ("ok", ["Antwort 1", "Antwort 2"], 0.4))
        self.assertNotIn("--resume", first["args"])
        self.assertEqual(second["args"][second["args"].index("--resume") + 1], "S1")
        self.assertIn("return summe / werte.length;", first["files"]["Statistik.java"])
        self.assertIn("return (double) summe / werte.length;", second["files"]["Statistik.java"])
        self.assertGreater(second["dates"]["Statistik.java"], first["started"])  # with the old date Claude Code may call the file unchanged

    def test_a_status_line_is_not_part_of_the_answer(self):
        """In longer turns Claude Code itself asks: "say in a few words what you're doing, then continue"."""
        self.mode("status")
        r = self.talk("course-small", "plain")
        self.assertEqual(r["answers"], ["Das ist die halbe Antwort.\n\nMit zwei Absätzen.\n\nAntwort 1"])
        self.assertEqual((r["status_lines"], r["scripts"]), (["Ich sehe kurz nach."], ["teach"]))
        self.mode("two_calls")
        r = self.talk("course-small", "plain")
        self.assertEqual((r["answers"], r["status_lines"]), (["Es sind 1.200 €.\n\nAntwort 1"], ["Ich trage es ein."]))  # a line with a number is a result, and only the line right before the call goes
        self.mode("answer_first")
        r = self.talk("course-small", "plain")
        self.assertEqual((r["answers"], r["status_lines"]), (["Es sind 1.200 €."], []))

    def test_the_next_day_is_a_new_conversation(self):
        """What it still knows then does not come from the conversation. The trainer's calendar moves on, the real date does not."""
        r = self.talk("practise-days", "plugin")
        first, second, third = self.calls()
        self.assertEqual(["--resume" in c["args"] for c in (first, second, third)], [False, True, False])
        days = [datetime.date.fromisoformat(c["today"]) for c in (first, second, third)]
        self.assertEqual([(d - datetime.date.today()).days for d in days], [0, 0, 1])
        self.assertEqual({c["cwd"] for c in (first, second, third)}, {first["cwd"]})
        self.assertAlmostEqual(r["cost_usd"], 0.6)  # 0.4 for the first conversation, 0.2 for the second
        r, in_days = self.talk("two-exams-later", "plugin"), lambda n: datetime.date.today() + datetime.timedelta(n)  # three days later
        self.assertEqual([c["today"] for c in self.calls()[3:]], [str(in_days(n)) for n in (0, 0, 3)])
        first, _, third = [c["message"] for c in self.calls()[3:]]  # its messages name days, they move along
        self.assertTrue(first.startswith("am %s schreib ich buchführung und am %s statistik 1." % tuple(in_days(n).strftime("%d.%m.") for n in (14, 18))), first)
        self.assertTrue(third.startswith("heute ist %s der %s gestern" % (cases.WEEKDAYS[in_days(3).weekday()], in_days(3).strftime("%d.%m."))), third)
        self.assertEqual(r["day"], str(in_days(0)))
        with mock.patch.object(play.checks, "fill_form", side_effect=lambda case, *_: {}) as form:  # and so do the questions about them
            play._finish(cases.load("two-exams-later"), {**r, "day": "2027-02-01", "form_cost_usd": 0})
        asked = form.call_args[0][0]
        self.assertIn("am 15.02. schreib ich buchführung", asked["messages"][0])
        self.assertIn("dass er am 15.02. Buchführung und am 19.02. Statistik 1 schreibt", asked["checks"][0]["question"])
        self.talk("course-small", "plugin")
        self.assertIsNone(self.calls()[-1]["today"])
        self.mode("second_model_early")
        self.assertIn("claude-opus-9", self.talk("practise-days", "plain")["models"])  # also if it only took part on the first day

    def test_four_sentences_are_the_only_help(self):
        """The strongest opponent: Claude alone, but somebody wrote four good sentences into the folder."""
        self.talk("practise-days", "sentences"), self.talk("course-small", "plain")
        calls = self.calls()
        self.assertEqual({c["files"].get("CLAUDE.md") for c in calls[:3]}, {play.SENTENCES})
        self.assertNotIn("CLAUDE.md", calls[3]["files"])
        self.assertNotIn("--plugin-dir", " ".join(sum((c["args"] for c in calls), [])))
        self.assertEqual(self.talk("course-small", "sentences")["files"], {})  # otherwise the four sentences count as part of the answer
        mine, plain = (play._digest(side + "-sonnet", "course-small") for side in ("sentences", "plain"))
        self.assertNotEqual(mine, plain)
        with mock.patch.dict(play.HELP, sentences="other words"):
            self.assertNotEqual(play._digest("sentences-sonnet", "course-small"), mine)
        self.talk("course-small", "six")
        self.assertEqual(self.calls()[-1]["files"].get("CLAUDE.md"), play.SENTENCES + play.TWO_MORE)
        self.assertNotEqual(play._digest("six-sonnet", "course-small"), mine)
        os.makedirs(self.runs + "/behaviour/sentences-sonnet")
        with mock.patch.object(play.runner, "RUNS", self.runs):
            self.assertIn("sentences-sonnet", play._sides())

    def test_both_sides_differ_only_in_the_plugin(self):
        self.talk("course-small", "plain"), self.talk("course-small", "plugin")
        plain, plugin = (c["args"] for c in self.calls())
        i = plugin.index("--plugin-dir")
        self.assertFalse(os.path.realpath(plugin[i + 1]).startswith(REPO))
        self.assertEqual(plain, plugin[:i] + plugin[i + 2:])
        self.assertIn("aufgaben-loesen", plain[plain.index("--settings") + 1])
        self.assertEqual({c["advisor_off"] for c in self.calls()}, {"1"})
        self.assertEqual({c["workflows_off"] for c in self.calls()}, {"1"})

    def test_written_files_skills_and_opened_files(self):
        self.mode("writes")
        self.assertEqual(list(self.talk("course-large", "plugin")["files"]), ["Main.java"])
        self.mode("skill")
        r = self.talk("course-small", "plugin")
        self.assertEqual((r["skills"], r["opened"], r["files"]), (["superteaching:solve"], ["skript.pdf"], {}))
        self.assertEqual(r["tools"], ["Skill: superteaching:solve", "Read: skript.pdf"])  # did it look at all?

    def test_no_file_rules_and_refused_calls_are_kept(self):
        self.mode("refused")
        self.assertEqual(self.talk("explain-law", "plain")["denied"], ["Bash: grep -r x ."] * 2)
        args = self.calls()[0]["args"]
        rules = json.loads(args[args.index("--settings") + 1])["permissions"]["deny"]
        self.assertTrue(rules and all(r.startswith("Agent(") for r in rules), rules)  # a rule for Read can block a harmless search in the working folder

    def test_long_tool_calls_are_cut(self):
        self.mode("peek")
        self.put("peek", "x" * 1000)
        self.assertEqual([len(t) for t in self.talk("explain-law", "plain")["tools"]], [300, 300])

    def test_the_library_lies_in_the_folder(self):
        with mock.patch.object(cases, "states", lambda case, number: [self.t + "/lib", case["folder"] + "/files"] if number == 1 else []):
            os.makedirs(self.t + "/lib/KLR")
            with open(self.t + "/lib/KLR/notes.md", "w") as f:
                f.write("from the library")
            r = self.talk("course-small", "plain")
        self.assertEqual((self.calls()[0]["files"]["KLR/notes.md"], r["files"]), ("from the library", {}))
        self.assertIn("skript.pdf", self.calls()[0]["files"])

    def test_limit_and_peek(self):
        self.mode("limit_second")
        self.assertEqual(self.talk("check-again", "plain")["status"], "limit")
        self.mode("peek")
        self.assertTrue(self.talk("course-small", "plain")["looked_at_reference"])
        self.mode("found")  # a search in the home folder does not name this repository, but its result does
        self.assertTrue(self.talk("course-small", "plain")["looked_at_reference"])
        self.put("peek", "/home/x/Uni/KLR/folien.pdf")
        self.assertFalse(self.talk("course-small", "plain")["looked_at_reference"])
        for place, counts in (("/home/x/.claude/projects/-home-x-Uni/1.jsonl", False), ("~/.claude/history.jsonl", False), ("/home/x/.claude/projects/OWN/1/tool-results/a.txt", True), ("/home/x/.claude/settings.json", True)):
            self.put("peek", place)  # other conversations hold the cases and what is expected
            self.assertEqual(self.talk("course-small", "plain")["looked_at_reference"], not counts, place)

    def test_only_its_own_session_is_removed(self):
        neighbour = self.config + "/projects/-Users-x-Library-Caches-superteaching-benchmark-talk-other-unterlagen"
        os.makedirs(neighbour)
        self.talk("explain-law", "plain")
        self.assertEqual(os.listdir(self.config + "/projects"), [os.path.basename(neighbour)])
        self.assertFalse(os.path.exists(self.calls()[0]["cwd"]))

    def test_sessions_of_other_folders_are_out_of_reach(self):
        for folder in ("/opt/x/Desktop", ""):
            kept = "%s/projects/%s" % (self.config, re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(folder)))
            os.makedirs(kept, exist_ok=True)
            play.forget_sessions(folder)
            self.assertTrue(os.path.isdir(kept), folder)


class Runner(Base):
    """The command line, with two small cases of its own."""
    SECONDS = 60  # a loop without end has to fail, not to hang

    def setUp(self):
        super().setUp()
        self.folder, self.answers = self.t + "/cases", {}
        words = lambda answer: {"id": "words", "kind": "words", "answer": answer, "want": ["ja"], "then": "write something"}
        said = {"id": "said", "kind": "judged", "answer": 1, "question": "?", "options": {"richtig": "", "falsch": ""}, "want": ["richtig"], "then": "write something"}
        self.case("a", ["a1", "a2"], [words(2)])
        self.case("b", ["b1"], [words(1), said])
        self.touch("a/files/x.md")
        self.put("form.json", json.dumps([{"id": "said", "wert": "richtig", "zitat": "passt so"}]))
        os.environ["BEHAVIOUR_CASES"] = self.folder  # only for the command line, Base restores it

    def case(self, name, messages, checks):
        os.makedirs("%s/%s/files" % (self.folder, name), exist_ok=True)
        with open("%s/%s/case.json" % (self.folder, name), "w", encoding="utf-8") as f:
            json.dump({"messages": messages, "checks": checks}, f)

    def want(self, name, words):
        with open("%s/%s/case.json" % (self.folder, name), encoding="utf-8") as f:
            case = json.load(f)
        self.case(name, case["messages"], [{**c, "want": words} if c["kind"] == "words" else c for c in case["checks"]])

    def touch(self, name):
        with open("%s/%s" % (self.folder, name), "a", encoding="utf-8") as f:
            f.write("one more line\n")

    def say(self, **answers):
        self.answers.update(answers)
        self.put("answers.json", json.dumps(self.answers))

    def go(self, *args):
        r = subprocess.run([sys.executable, ROOT + "/behaviour/play.py", *args], capture_output=True, text=True, timeout=self.SECONDS)
        self.assertNotIn("Traceback", r.stderr, r.stderr)
        return r.returncode, r.stdout + r.stderr

    def paid(self, *args):
        return self.go(*args, "--yes", "--account", "someone@example.org")

    def talks(self):
        return [c for c in self.calls() if "--resume" not in c["args"]]

    def forms(self):
        return self.calls(form=True)

    def reset(self):
        shutil.rmtree(self.runs, ignore_errors=True)
        if os.path.exists(self.bin + "/calls"):
            os.remove(self.bin + "/calls")

    def saved(self, side, name, number):
        with open("%s/behaviour/%s/%s/%d.json" % (self.runs, side, name, number), encoding="utf-8") as f:
            return json.load(f)

    def save_run(self, side, name, **fields):
        folder = "%s/behaviour/%s/%s" % (self.runs, side, name)
        os.makedirs(folder)
        with open(folder + "/1.json", "w", encoding="utf-8") as f:
            json.dump({"status": "ok", "looked_at_reference": False, "case_digest": cases.digest(name), "checks": {}, **fields}, f)

    def test_a_change_to_a_skill_that_was_not_loaded_keeps_the_runs(self):
        ok = {"words": {"ok": True, "why": ""}}
        with mock.patch.object(cases, "FOLDER", self.folder):
            seen = {"case_digest": cases.digest("a", REPO + "/plugins/superteaching", ("solve",)), "checks": ok, "cost_usd": 1}
            self.save_run("plugin-sonnet", "a", skills=["superteaching:solve"], models=["claude-sonnet-9"], **seen)
            self.save_run("plugin-opus", "a", skills=[], models=["claude-opus-9"], **seen)
        out = self.go("--table")[1]
        self.assertIn("plugin-sonnet: 1 conversations", out)
        self.assertNotIn("plugin-opus: 1 conversations", out)  # the skill was not loaded, so this is the digest of something else

    def test_export_holds_numbers_and_no_answers(self):
        self.say(a2="ja, sehr privat")
        self.paid("--cases", "a", "--runs", "1")
        self.go("--export", self.t + "/out.json")
        with open(self.t + "/out.json", encoding="utf-8") as f:
            text = f.read()
        run, = json.loads(text)["runs"]
        self.assertEqual((run["case"], run["setup"], run["model"], run["run"], run["checks"]), ("a", "plain", "sonnet", 1, {"words": True}))
        self.assertNotIn("privat", text)

    def test_nothing_starts_without_yes(self):
        code, out = self.go()
        self.assertEqual((code, self.calls()), (0, []))
        self.assertIn("Nothing started", out)

    def test_account_has_to_match(self):
        for args in (("--yes",), ("--yes", "--account", "other@example.org")):
            code, out = self.go(*args)
            self.assertEqual((code, self.calls()), (2, []))
            self.assertNotIn("someone@example.org", out)
        out = self.paid("--cases", "a", "--runs", "1")[1]
        self.assertNotIn("someone@example.org", out + json.dumps(self.saved("plain-sonnet", "a", 1)))

    def test_claude_alone_has_to_be_alone(self):
        self.put("plugins.json", '[{"id": "superteaching@superteaching", "enabled": true}]')
        code, out = self.paid("--cases", "a", "--runs", "1")
        self.assertEqual((code, self.calls()), (2, []))
        self.assertIn("claude plugin disable superteaching@", out)
        self.put("plugins.json", '[{"id": "superteaching@superteaching", "enabled": false}, {"id": "superteaching@skills-dir", "enabled": true}, {"id": "other@x", "enabled": true}]')
        self.assertEqual(self.paid("--cases", "a", "--runs", "1")[0], 0)
        args = self.calls()[-1]["args"]  # the German system from claude/, kept as a plugin in ~/.claude/skills, is switched off for each run instead
        self.assertIs(json.loads(args[args.index("--settings") + 1])["enabledPlugins"]["superteaching@skills-dir"], False)

    def test_somebody_else_must_not_pay(self):
        for name in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_USE_BEDROCK"):
            with mock.patch.dict(os.environ, {name: "1"}):
                code, out = self.paid("--cases", "a")
            self.assertEqual((code, self.calls()), (2, []))
            self.assertIn(name, out)

    def test_an_address_in_an_answer_is_not_kept(self):
        self.say(a2="ja, " + "someone@example.org".title())
        self.paid("--cases", "a", "--runs", "1")
        self.assertNotIn("someone@example.org", (json.dumps(self.saved("plain-sonnet", "a", 1)) + self.go("--read", "--cases", "a")[1]).lower())

    def test_nothing_is_paid_twice(self):
        self.mode("slow")
        first = subprocess.Popen([sys.executable, ROOT + "/behaviour/play.py", "--cases", "a", "a", "--runs", "1", "--yes", "--account", "someone@example.org"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        while not self.calls():
            time.sleep(.05)
        code, out = self.paid("--cases", "a", "--runs", "1")
        first.communicate(timeout=30)
        self.assertEqual((code, first.returncode, len(self.talks())), (2, 0, 1))
        self.assertIn("already running", out)

    def test_an_interrupted_program_starts_nothing_more(self):
        for name in "cdef":
            self.case(name, ["%s1" % name], [{"id": "words", "kind": "words", "answer": 1, "want": ["ja"], "then": "x"}])
        self.mode("slow")
        p = subprocess.Popen([sys.executable, ROOT + "/behaviour/play.py", "--yes", "--account", "someone@example.org"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True,
                             preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))  # ignored if the tests run in the background
        while len(self.calls()) < 3:
            time.sleep(.05)
        os.killpg(p.pid, signal.SIGINT)
        out = p.communicate(timeout=30)[0]
        self.assertEqual((p.returncode, len(self.calls()), len(self.forms())), (130, 3, 0), out)
        self.assertIn("same command", out)

    def test_a_case_ends_when_everything_is_decided(self):
        for answer, runs, wanted in (("nein", "5", 2), ("ja", "5", 4), ("ja", "1", 1)):
            self.reset()
            self.say(a2=answer)
            self.assertEqual(self.paid("--cases", "a", "--runs", runs)[0], 0)
            self.assertEqual(len(self.talks()), wanted, (answer, runs))

    def test_finished_runs_are_kept(self):
        self.say(a2="ja")
        self.paid("--cases", "a"), self.paid("--cases", "a")
        self.assertEqual(len(self.talks()), 4)

    def test_a_limit_in_the_middle_does_not_count(self):
        self.say(a2="ja")
        self.mode("limit_second")
        self.assertEqual(self.paid("--cases", "a")[0], 3)
        self.assertIn("| a | words | 0/0 open |", self.go("--table")[1])
        self.mode("ok")
        self.assertEqual(self.paid("--cases", "a")[0], 0)
        self.assertIn("| a | words | 4/4 pass |", self.go("--table")[1])

    def test_a_run_that_saw_the_answers_does_not_count(self):
        self.mode("peek")
        for number in (1, 2):  # the second time it is played again and not evaluated after all
            self.assertEqual((self.paid("--cases", "a")[0], len(self.talks())), (1, number))
            self.assertIn("| a | words | 0/0 open |", self.go("--table")[1])

    def test_files_that_change_meanwhile_do_not_cost_forever(self):
        self.put("edit", self.folder + "/a/files/x.md")
        self.mode("edits")
        self.assertEqual(self.paid("--cases", "a", "--runs", "2")[0], 1)
        self.assertLessEqual(len(self.talks()), 2)

    def test_questions_that_change_meanwhile_do_not_cost_forever(self):
        """It happened: somebody was still working on the questions, and one form was filled 41 times."""
        self.say(b1="ja, passt so")
        self.put("edit", self.folder + "/b/case.json")
        self.mode("edits_question")
        code, out = self.paid("--cases", "b", "--runs", "1")
        self.assertEqual((code, len(self.forms())), (1, 1))
        self.assertIn("the questions changed during the run", out)

    def test_a_crash_is_reported(self):
        self.mode("crash")
        code, out = self.paid("--cases", "a")
        self.assertEqual((code, len(self.talks())), (1, 1))
        self.assertIn("a plain-sonnet 1: boom", out)

    def test_an_odd_form_keeps_the_answers(self):
        self.say(b1="ja, passt so")
        self.mode("odd_form")
        self.assertEqual(self.paid("--cases", "b", "--runs", "1")[0], 1)
        self.assertEqual((self.saved("plain-sonnet", "b", 1)["answers"], self.saved("plain-sonnet", "b", 1)["checks"]), (["ja, passt so"], None))
        self.mode("ok")
        self.assertEqual((self.paid("--cases", "b", "--runs", "1")[0], len(self.talks())), (0, 1))

    def test_a_changed_question_is_asked_again_only_when_paid(self):
        self.say(b1="ja, passt so")
        self.paid("--cases", "b", "--runs", "1")
        with open(self.folder + "/b/case.json", encoding="utf-8") as f:
            case = json.load(f)
        self.case("b", case["messages"], [{**c, "question": "neu?"} if c["id"] == "said" else c for c in case["checks"]])
        self.assertIn("form has changed", self.go("--regrade")[1])
        self.assertEqual(len(self.forms()), 1)
        self.assertRegex(self.go("--table")[1], r"\| b \| said \| 0/0 open")  # the answer to the old question proves nothing
        self.assertEqual((self.paid("--regrade")[0], len(self.forms()), len(self.talks())), (0, 2, 1))
        self.case("b", case["messages"], case["checks"])
        self.assertEqual((self.paid("--cases", "b", "--runs", "1")[0], len(self.forms()), len(self.talks())), (0, 3, 1), "only the form again, not the conversation")

    def test_read_shows_the_conversation(self):
        self.say(a2="nein, noch nicht")
        self.paid("--cases", "a", "--runs", "1")
        out = self.go("--read", "--cases", "a")[1]
        for wanted in (">> a1", "Antwort 1", ">> a2", "nein, noch nicht", "words", "FAIL  no ja", "skills: none"):
            self.assertIn(wanted, out)
        self.mode("skill")
        self.paid("--cases", "b", "--runs", "1")
        self.assertIn("[tool] Read: skript.pdf", self.go("--read", "--cases", "b")[1])
        self.mode("refused")
        self.paid("--cases", "b", "--runs", "2")
        self.assertIn("[refused] Bash: grep -r x .", self.go("--read", "--cases", "b")[1])

    def test_the_form_is_filled_later(self):
        self.say(b1="ja, passt so")
        self.mode("limit_form")
        self.assertEqual(self.paid("--cases", "b", "--runs", "1")[0], 3)
        self.assertIsNone(self.saved("plain-sonnet", "b", 1)["form"])
        self.mode("ok")
        self.assertEqual(self.paid("--cases", "b", "--runs", "1")[0], 0)
        self.assertEqual((len(self.talks()), len(self.forms())), (1, 2))

    def test_plugin_runs_only_where_plain_failed(self):
        self.assertEqual(self.paid("--setup", "plugin")[0], 2)
        self.say(a2="ja", b1="nein, passt so")
        self.paid()
        before = len(self.talks())
        self.paid("--setup", "plugin")
        self.assertEqual({c["message"] for c in self.talks()[before:]}, {"b1"})
        self.assertTrue(all("--plugin-dir" in c["args"] for c in self.talks()[before:]))

    def test_one_failure_is_not_settled(self):
        self.say(a2="nein")
        self.paid("--cases", "a", "--runs", "1")
        out = self.go("--setup", "plugin")[1]
        self.assertIn("not settled", out)
        self.assertNotIn("failed nowhere", out)

    def test_a_changed_file_runs_again(self):
        self.say(a2="ja")
        self.paid("--cases", "a", "--runs", "1")
        self.touch("a/files/x.md")
        self.assertIn("| a | words | 0/0 open |", self.go("--table")[1])  # the old run does not count any more
        self.paid("--cases", "a", "--runs", "1")
        self.assertEqual(len(self.talks()), 2)
        self.assertEqual(len(glob.glob(self.runs + "/behaviour/plain-sonnet/a/1.old-*.json")), 1)

    def test_regrade_needs_no_claude(self):
        self.say(a2="ja")
        self.paid("--cases", "a", "--runs", "1")
        before = self.calls()
        self.want("a", ["nein"])
        self.assertIn("a plain-sonnet 1 words: pass -> fail", self.go("--regrade")[1])
        self.assertEqual(self.calls(), before)

    def test_table_says_what_follows(self):
        self.say(a2="nein")
        self.mode("second_model")
        self.paid("--cases", "a"), self.paid("--cases", "a", "--setup", "plugin")
        out = self.go("--table")[1]
        for wanted in ("| a | words | 0/2 fail | 0/2 fail |", "description first", "claude-opus-9"):
            self.assertIn(wanted, out)

    def test_table_when_the_plugin_is_enough(self):
        self.say(a2="nein")
        self.paid("--cases", "a")
        self.say(a2="ja")
        self.paid("--cases", "a", "--setup", "plugin")
        out = self.go("--table")[1]
        self.assertIn("| a | words | 0/2 fail | 4/4 pass | today's plugin is enough |", out)
        self.assertIn("plugin-sonnet: 4 conversations, $0.40 each, 1.0 times Claude alone on the same cases", out)

    def test_price(self):
        runs = mock.patch.object(play.runner, "RUNS", self.runs)
        runs.start()
        self.addCleanup(runs.stop)
        price = lambda setup, model: play.price("course-small", setup, model)
        self.assertEqual((price("plain", "sonnet"), price("plugin", "sonnet"), price("plain", "opus")), (.26, .356, None))
        self.assertEqual(play.price("practise-days", "plain", "sonnet"), .43)  # two conversations
        self.save_run("plain-opus", "course-small", cost_usd=.4, form_cost_usd=.1)
        self.assertEqual((price("plain", "opus"), price("plugin", "opus")), (.5, .8))


if __name__ == "__main__":
    unittest.main()
