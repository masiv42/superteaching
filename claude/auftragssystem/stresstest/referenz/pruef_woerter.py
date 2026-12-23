import os, re, sys
sys.path.insert(0, os.path.expanduser("~/.claude/skills/universal-task-completion/scripts")); sys.dont_write_bytecode = True
from akte import abschnitte
t = abschnitte(open(sys.argv[1] + "/loesung.md", encoding="utf-8").read()).get(sys.argv[2], ""); n = len(re.findall(r"\w+(?:[-']\w+)*", t)); print("%d/1 %d Wörter" % (5 <= n <= int(sys.argv[3]), n))