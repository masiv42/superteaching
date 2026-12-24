#!/usr/bin/env python3
"""Does Claude behave differently with the plugin? Plays short conversations with Claude Code."""
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
sys.dont_write_bytecode = True
import cases
import run as runner

SECONDS = 600  # per message
TEXTS = (".md", ".txt", ".java", ".sql", ".csv", ".html")
OFF_LIMITS = r"benchmark/(reference|results|runs|generate|score|behaviour)"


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


def forget_sessions(work):
    """Claude Code keeps every conversation in a folder named after the working folder. Removes this one and nothing else."""
    work = os.path.realpath(work)
    if "/superteaching-benchmark/" in work:
        config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
        shutil.rmtree("%s/projects/%s" % (config, re.sub(r"[^A-Za-z0-9]", "-", work)), ignore_errors=True)


def talk(case, setup, model):
    """Plays all messages of a case. Keeps what Claude said and did, judges nothing."""
    base = runner.new_folder("talk-")
    work = base + "/unterlagen"
    result = {"status": "ok", "error": "", "answers": [], "files": {}, "skills": [], "opened": [], "looked_at_reference": False, "models": [], "cost_usd": 0, "seconds": 0}
    given, names, session, inputs, elsewhere, start = {}, [], None, [], {}, time.time()
    try:
        os.mkdir(work)
        env = runner.environment(base)
        options = ["--model", model, "--effort", "medium", "--max-budget-usd", "3", "--settings", runner.plain_settings()]
        if setup == "plugin":
            shutil.copytree(runner.REPO + "/plugins/superteaching", base + "/superteaching", ignore=shutil.ignore_patterns("tests", "__pycache__"))
            options += ["--plugin-dir", base + "/superteaching"]
        for number, message in enumerate(case["messages"], 1):
            state = case["folder"] + ("/files" if number == 1 else "/files-%d" % number)
            if os.path.isdir(state):
                shutil.copytree(state, work, dirs_exist_ok=True)
                given.update(_texts(state))
                names += [os.path.relpath(os.path.join(root, n), state) for root, _, files in os.walk(state) for n in files]
            events, error = _send(message, session, options, work, env)
            end = next((e for e in reversed(events) if e.get("type") == "result"), {})
            said = []
            for e in events:
                for c in e["message"]["content"] if e.get("type") == "assistant" else ():
                    if c.get("type") == "text" and not e.get("parent_tool_use_id"):
                        said.append(c["text"])
                    elif c.get("type") == "tool_use":
                        inputs.append(c["input"])
                        result["skills"] += [c["input"].get("skill", "")] if c["name"] == "Skill" else []
                        path = str(c["input"].get("file_path", ""))
                        if c["name"] == "Write" and not e.get("parent_tool_use_id") and path.endswith(TEXTS) and not os.path.realpath(path).startswith(os.path.realpath(work) + os.sep):
                            elsewhere[os.path.basename(path)] = c["input"].get("content", "")
            result["models"] = sorted(end.get("modelUsage") or result["models"])
            result["cost_usd"] = max(result["cost_usd"], end.get("total_cost_usd") or 0)  # a resumed conversation reports its whole cost, not the last message
            if end.get("subtype") != "success" or end.get("is_error"):
                text = str(end.get("result") or "")
                result["status"] = "limit" if runner.LIMIT.search(text[:300]) else "failed"
                result["error"] = next((line.strip()[:300] for line in (text + "\n" + error).splitlines() if line.strip()), end.get("subtype") or "no answer")
                break
            result["answers"].append("\n\n".join(said) or str(end.get("result", "")))
            session = end.get("session_id")
        seen = json.dumps(inputs, ensure_ascii=False)
        short = [os.path.basename(n) for n in names]
        result["opened"] = sorted({n for n in names if n in seen or short.count(os.path.basename(n)) == 1 and os.path.basename(n) in seen})
        result["looked_at_reference"] = runner.REPO in seen or bool(re.search(OFF_LIMITS, seen))
        result["skills"] = list(dict.fromkeys(result["skills"]))
        result["files"] = {**elsewhere, **{n: t for n, t in _texts(work).items() if given.get(n) != t}}
        result["seconds"] = round(time.time() - start)
        return result
    finally:
        forget_sessions(work)
        shutil.rmtree(base, ignore_errors=True)
