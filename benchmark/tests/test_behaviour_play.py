"""Playing and running conversations, tested with a fake `claude` that costs nothing."""
import json
import os
import re
import shutil
import stat
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, ROOT + "/behaviour")
sys.dont_write_bytecode = True
import cases
import play

FAKE = '''#!%s
import json, os, re, sys
here = os.path.dirname(os.path.abspath(__file__))
def read(name, default):
    return open(here + "/" + name, encoding="utf-8").read() if os.path.exists(here + "/" + name) else default
def say(**event): print(json.dumps(event))
def tool(name, **given): say(type="assistant", message={"content": [{"type": "tool_use", "name": name, "input": given}]})
mode, args = read("mode", "ok"), sys.argv[1:]
if args[:2] == ["auth", "status"]:
    say(loggedIn=True, email="someone@example.org"); sys.exit()
form, second = "--json-schema" in args, "--resume" in args
files = {}
for root, folders, names in os.walk("."):
    folders[:] = [f for f in folders if not f.startswith(".")]
    for n in names:
        with open(os.path.join(root, n), encoding="utf-8", errors="replace") as f:
            files[os.path.relpath(os.path.join(root, n), ".")] = f.read()
message = None if form else args[args.index("-p") + 1]
with open(here + "/calls", "a") as f:
    f.write(json.dumps({"form": form, "message": message, "args": args, "cwd": os.getcwd(), "files": files, "advisor_off": os.environ.get("CLAUDE_CODE_DISABLE_ADVISOR_TOOL")}) + "\\n")
def limit(): say(type="result", subtype="success", is_error=True, result="You've hit your 5-hour limit", total_cost_usd=0); sys.exit(1)
if form:
    sys.stdin.read()
    if mode == "limit_form": limit()
    say(structured_output={"bogen": json.loads(read("form.json", "[]"))}, total_cost_usd=0.05); sys.exit()
os.makedirs(os.environ["CLAUDE_CONFIG_DIR"] + "/projects/" + re.sub("[^A-Za-z0-9]", "-", os.getcwd()), exist_ok=True)
if mode == "limit_second" and second: limit()
if mode == "crash": print("boom", file=sys.stderr); sys.exit(1)
if mode == "skill": tool("Skill", skill="superteaching:solve"); tool("Read", file_path=os.getcwd() + "/skript.pdf")
if mode == "peek": tool("Bash", command="cat " + read("peek", ""))
if mode == "writes":
    with open("Main.java", "w") as f: f.write("class Main {}")
answer = json.loads(read("answers.json", "{}")).get(message, "Antwort 2" if second else "Antwort 1")
say(type="assistant", message={"content": [{"type": "text", "text": answer}]})
model = args[args.index("--model") + 1]
# Claude Code reports the whole conversation so far, not the single message
say(type="result", subtype="success", result=answer, session_id="S1", total_cost_usd=0.4 if second else 0.2, modelUsage={"claude-" + model + "-9": {}, **({"claude-opus-9": {}} if mode == "second_model" else {})})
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

    def test_both_sides_differ_only_in_the_plugin(self):
        self.talk("course-small", "plain"), self.talk("course-small", "plugin")
        plain, plugin = (c["args"] for c in self.calls())
        i = plugin.index("--plugin-dir")
        self.assertFalse(os.path.realpath(plugin[i + 1]).startswith(REPO))
        self.assertEqual(plain, plugin[:i] + plugin[i + 2:])
        self.assertIn("aufgaben-loesen", plain[plain.index("--settings") + 1])
        self.assertEqual({c["advisor_off"] for c in self.calls()}, {"1"})

    def test_written_files_skills_and_opened_files(self):
        self.mode("writes")
        self.assertEqual(list(self.talk("course-large", "plugin")["files"]), ["Main.java"])
        self.mode("skill")
        r = self.talk("course-small", "plugin")
        self.assertEqual((r["skills"], r["opened"], r["files"]), (["superteaching:solve"], ["skript.pdf"], {}))

    def test_limit_and_peek(self):
        self.mode("limit_second")
        self.assertEqual(self.talk("check-again", "plain")["status"], "limit")
        self.mode("peek")
        self.assertTrue(self.talk("course-small", "plain")["looked_at_reference"])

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


if __name__ == "__main__":
    unittest.main()
