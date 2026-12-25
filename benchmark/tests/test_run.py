"""The runner, tested with a fake `claude` that costs nothing."""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
FAKE = '''#!%s
import json, os, sys
here = os.path.dirname(os.path.abspath(__file__))
mode = open(here + "/mode").read().strip()
args = sys.argv[1:]
if args[:2] == ["plugin", "list"]: print("[]"); sys.exit()
if args[:2] == ["auth", "status"]:
    print(json.dumps({"loggedIn": mode != "logged_out", "email": "someone@example.org"})); sys.exit(0 if mode != "logged_out" else 1)
grading = "--json-schema" in args
with open(here + "/calls", "a") as f:
    f.write(json.dumps({"grading": grading, "args": args, "cwd": os.getcwd(), "files": sorted(os.listdir(".")), "open_to_others": os.stat("..").st_mode & 0o077, "env": sorted(os.environ), "subagents": os.environ.get("CLAUDE_CODE_SUBAGENT_MODEL"), "plugin_skills": sorted(os.listdir(args[args.index("--plugin-dir") + 1] + "/skills")) if "--plugin-dir" in args else [], "progress": os.environ.get("STUDY_PROGRESS", ""), "advisor_off": os.environ.get("CLAUDE_CODE_DISABLE_ADVISOR_TOOL"), "workflows_off": os.environ.get("CLAUDE_CODE_DISABLE_WORKFLOWS")}) + "\\n")
if grading:
    sys.stdin.read()
    if mode == "limit_grading": print(json.dumps({"result": "You've hit your 5-hour limit", "is_error": True})); sys.exit(1)
    if mode == "grading_hangs": import time; time.sleep(30)
    if mode == "grading_odd": print(json.dumps({"structured_output": {"anders": 1}})); sys.exit()
    print(json.dumps({"structured_output": {"werte": [], "kriterien": []}, "total_cost_usd": 0.05})); sys.exit()
if mode == "limit":
    print(json.dumps({"type": "result", "subtype": "success", "is_error": True, "result": "You've hit your 5-hour limit \\u00b7 resets 6:50am", "total_cost_usd": 0})); sys.exit(1)
if mode == "crash": print("boom", file=sys.stderr); sys.exit(1)
open("loesung.md", "w").write("## 1a\\n42")
model = "claude-" + args[args.index("--model") + 1] + "-9"
if mode == "solver":
    os.mkdir("in"); open("in/inventory.json", "w").write("{}"); open("in/text.md", "w").write("ERKANNTER TEXT")
    print(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "superteaching:solve"}}] + [{"type": "tool_use", "name": "Bash", "input": {"command": c}} for c in ("python3 x/intake.py a", "python3 x/check.py i --parts 1a", "python3 x/check.py i s")]}}))
if mode == "peek": print(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": "cat " + open(here + "/peek").read()}}]}}))
print(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "Fertig, 42."}, {"type": "tool_use", "name": "Write", "input": {"file_path": "/elsewhere/extra.md", "content": "Zusatz 43"}}]}}))
print(json.dumps({"type": "result", "subtype": "success", "result": "Fertig, 42.", "total_cost_usd": 0.2, "modelUsage": {model: {"inputTokens": 5, "outputTokens": 7}, **({"claude-opus-9": {"inputTokens": 1, "outputTokens": 1}} if mode == "second_model" else {})}}))
'''


class Run(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.t, True)
        self.bin, self.out = self.t + "/bin", self.t + "/runs"
        os.mkdir(self.bin)
        with open(self.bin + "/claude", "w") as f:
            f.write(FAKE % sys.executable)
        os.chmod(self.bin + "/claude", os.stat(self.bin + "/claude").st_mode | stat.S_IXUSR)
        self.mode("ok")

    def mode(self, name):
        with open(self.bin + "/mode", "w") as f:
            f.write(name)

    def go(self, *args, path=None, **extra):
        env = {**os.environ, **extra, "PATH": path or self.bin + ":" + os.environ["PATH"], "BENCHMARK_RUNS": self.out}
        r = subprocess.run([sys.executable, ROOT + "/run.py", *args], capture_output=True, text=True, env=env, timeout=60)
        self.assertNotIn("Traceback", r.stderr)
        return r.returncode, r.stdout + r.stderr

    def calls(self, grading=None):
        if not os.path.exists(self.bin + "/calls"):
            return []
        with open(self.bin + "/calls") as f:
            return [c for c in map(json.loads, f) if grading is None or c["grading"] == grading]

    def saved(self, exam, name, model="haiku"):
        path = "%s/plain-%s/%s/%s" % (self.out, model, exam, name)
        if not os.path.exists(path):
            return None
        with open(path, encoding="utf-8") as f:
            return json.load(f) if name.endswith(".json") else f.read()

    def test_asks_before_spending(self):
        code, out = self.go("--exams", "k1", "k4", "--model", "haiku")
        self.assertEqual(code, 0)
        self.assertRegex(out, r"about \$\d")
        self.assertIn("--yes", out)
        self.assertEqual(self.calls(), [])

    def test_missing_claude(self):
        code, out = self.go("--exams", "k1", "--yes", path="/nonexistent")
        self.assertEqual((code, len(out.strip().splitlines())), (2, 1))
        self.assertIn("Claude Code not found", out)

    def test_not_logged_in(self):
        self.mode("logged_out")
        code, out = self.go("--exams", "k1", "--yes")
        self.assertEqual(code, 2)
        self.assertIn("claude auth login", out)

    def test_unknown_exam(self):
        code, out = self.go("--exams", "k9")
        self.assertEqual(code, 2)
        self.assertIn("k1", out)

    def test_finished_run(self):
        code, out = self.go("--exams", "k1", "--model", "haiku", "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("k1", out)
        self.assertEqual(self.saved("k1", "score.json")["max"], 60)
        run = self.saved("k1", "run.json")
        self.assertEqual((run["status"], run["tokens"], run["cost_usd"], run["models"]), ("ok", 12, 0.2, ["claude-haiku-9"]))
        answer = self.saved("k1", "answer.md")
        for part in ("Fertig, 42.", "## 1a", "Zusatz 43"):  # chat, file in the folder, file written elsewhere
            self.assertIn(part, answer)
        self.assertNotIn("someone@example.org", json.dumps(run) + answer)

    def test_limit_is_not_zero_marks(self):
        self.mode("limit")
        code, out = self.go("--exams", "k1", "k2", "--model", "haiku", "--yes")
        self.assertEqual(code, 3)
        self.assertIn("same command", out)
        self.assertEqual(self.saved("k1", "run.json")["status"], "limit")
        self.assertIsNone(self.saved("k1", "score.json"))

    def test_limit_while_grading_keeps_the_answer(self):
        self.mode("limit_grading")
        self.assertEqual(self.go("--exams", "k1", "--model", "haiku", "--yes")[0], 3)
        self.assertIsNone(self.saved("k1", "score.json"))
        self.mode("ok")
        self.assertEqual(self.go("--exams", "k1", "--model", "haiku", "--yes")[0], 0)
        self.assertEqual(len(self.calls(grading=False)), 1)
        self.assertIsNotNone(self.saved("k1", "score.json"))

    def test_crash_is_reported(self):
        self.mode("crash")
        code, out = self.go("--exams", "k1", "--model", "haiku", "--yes")
        self.assertEqual(code, 1)
        self.assertIn("boom", out)
        self.assertIn("boom", self.saved("k1", "run.json")["error"])
        self.assertIn("not graded", out)
        self.assertIsNone(self.saved("k1", "score.json"))

    def test_odd_or_hanging_grader_ends_only_that_exam(self):
        for mode in ("grading_odd", "grading_hangs"):
            self.mode(mode)
            code, out = self.go("--exams", "k1", "--model", "haiku", "--yes", BENCHMARK_GRADING_SECONDS="1")
            self.assertEqual(code, 1, out)
            self.assertIn("not graded", out)
            self.assertIn("grading", out)
        self.assertEqual(len(self.calls(grading=False)), 1)  # the paid answer is kept

    def test_same_exam_twice_runs_once(self):
        code, out = self.go("--exams", "k4", "k4", "--model", "haiku", "--yes")
        self.assertEqual((code, len(self.calls(grading=False))), (0, 1), out)

    def test_provider_and_proxy_settings_reach_claude(self):
        secret = {"AWS_PROFILE": "x", "MY_SECRET": "y"}
        self.go("--exams", "k1", "--model", "haiku", "--yes", HTTPS_PROXY="http://p", ANTHROPIC_BASE_URL="http://b", **secret)
        self.go("--exams", "k2", "--model", "haiku", "--yes", CLAUDE_CODE_USE_BEDROCK="1", **secret)
        first, second = self.calls(grading=False)
        self.assertLessEqual({"HTTPS_PROXY", "ANTHROPIC_BASE_URL"}, set(first["env"]))
        self.assertNotIn("AWS_PROFILE", first["env"])
        self.assertIn("AWS_PROFILE", second["env"])
        self.assertNotIn("MY_SECRET", first["env"] + second["env"])

    def test_second_solution_setup(self):
        os.makedirs(self.t + "/config/rules")
        open(self.t + "/config/rules/auftragssystem.md", "w").close()
        code, out = self.go("--setup", "second-solution", "--exams", "k1", "--model", "haiku", "--yes", CLAUDE_CONFIG_DIR=self.t + "/config")
        self.assertEqual(code, 0, out)
        call = self.calls(grading=False)[0]
        self.assertIn("independent-verifier", call["args"][call["args"].index("--append-system-prompt") + 1])
        self.assertEqual(call["subagents"], "haiku")

    def test_solver_setup_loads_only_the_plugin(self):
        self.mode("solver")
        code, out = self.go("--setup", "solver", "--exams", "k1", "--model", "haiku", "--yes")
        self.assertEqual(code, 0, out)
        call = self.calls(grading=False)[0]
        plugin = call["args"][call["args"].index("--plugin-dir") + 1]
        self.assertFalse(os.path.realpath(plugin).startswith(os.path.dirname(ROOT)))  # the repository stays off limits
        self.assertIn("aufgaben-loesen", call["args"][call["args"].index("--settings") + 1])  # the installed system is off
        self.assertEqual(call["plugin_skills"], ["solve", "teach"])
        folder = self.out + "/solver-haiku/k1/"
        with open(folder + "run.json") as f, open(folder + "answer.md") as g:
            run, answer = json.load(f), g.read()
        self.assertEqual(run["skills"], ["superteaching:solve"])
        self.assertEqual((run["intake_runs"], run["check_runs"]), (1, 2))
        self.assertFalse(run["looked_at_reference"])
        self.assertNotIn("ERKANNTER TEXT", answer)  # what the intake read is not part of the answer

    def test_grading_cost_is_shown(self):
        out = self.go("--exams", "k1", "--model", "haiku", "--yes")[1]
        self.assertEqual(self.saved("k1", "score.json")["grading_cost_usd"], .1)
        self.assertIn("$0.20 + $0.10 grading", out)
        os.remove(self.out + "/plain-haiku/k1/score.json")
        out = self.go("--exams", "k1", "--model", "haiku", "--grade-only")[1]
        self.assertIn("about $0.20", out)  # only the grading, not a new session

    def test_resume_skips_finished(self):
        self.go("--exams", "k1", "--model", "haiku", "--yes")
        self.go("--exams", "k1", "k2", "--model", "haiku", "--yes")
        self.assertEqual(len(self.calls(grading=False)), 2)

    def test_study_progress_of_the_user_is_not_touched(self):
        """The trainer writes to the home folder by default. A test conversation must not do that."""
        self.go("--exams", "k1", "--model", "haiku", "--yes", STUDY_PROGRESS="/Users/someone/study-progress.json")
        call = self.calls(grading=False)[0]
        self.assertTrue(call["progress"].startswith(os.path.dirname(call["cwd"])), call["progress"])

    def test_isolated_folder(self):
        self.go("--exams", "k8", "--model", "haiku", "--yes")
        call = self.calls(grading=False)[0]
        self.assertEqual([f for f in call["files"] if not f.startswith(".")], ["IMG-20250217-WA0011.jpg", "IMG-20250217-WA0012.jpg", "modell.xlsx"])
        self.assertFalse(os.path.realpath(call["cwd"]).startswith(ROOT))
        prompt = call["args"][call["args"].index("-p") + 1]
        self.assertTrue(prompt.endswith("Löse komplett."), prompt)
        self.assertIn("modell.xlsx", prompt)
        self.assertEqual(call["advisor_off"], "1")
        self.assertEqual(call["workflows_off"], "1")
        self.assertFalse(os.path.exists(call["cwd"]))

    def test_office_files_are_named_not_attached(self):
        self.go("--exams", "s3", "--model", "haiku", "--yes")
        prompt = self.calls(grading=False)[0]["args"][1]
        self.assertNotIn("@", prompt)
        for name in ("aufgaben.docx", "bestellungen.xlsx", "folien.pptx"):
            self.assertIn(name, prompt)
        self.assertEqual(self.saved("s3", "score.json")["max"], 60)

    def test_system_must_be_installed(self):
        env = os.environ.get("CLAUDE_CONFIG_DIR")
        os.environ["CLAUDE_CONFIG_DIR"] = self.t
        self.addCleanup(lambda: os.environ.pop("CLAUDE_CONFIG_DIR") if env is None else os.environ.update(CLAUDE_CONFIG_DIR=env))
        code, out = self.go("--setup", "system", "--exams", "k1", "--yes")
        self.assertEqual((code, self.calls()), (2, []))
        self.assertIn("not installed", out)

    def test_repository_is_off_limits(self):
        self.go("--exams", "k1", "--model", "haiku", "--yes")
        call = self.calls(grading=False)[0]
        deny = json.loads(call["args"][call["args"].index("--settings") + 1])["permissions"]["deny"]
        self.assertIn("Read(/%s/**)" % os.path.dirname(ROOT), deny)
        self.assertEqual(call["open_to_others"], 0)

    def test_looking_at_the_repository_is_flagged(self):
        self.mode("peek")
        for exam, path in (("k1", os.path.dirname(ROOT) + "/benchmark/generate/k_mathe.py"), ("k2", "~/x/benchmark/reference/k2.json")):
            with open(self.bin + "/peek", "w") as f:
                f.write(path)
            self.assertIn("INVALID", self.go("--exams", exam, "--model", "haiku", "--yes")[1], path)

    def test_second_model_is_flagged(self):
        self.mode("second_model")
        self.assertIn("claude-opus-9", self.go("--exams", "k1", "--model", "haiku", "--yes")[1])


if __name__ == "__main__":
    unittest.main()
