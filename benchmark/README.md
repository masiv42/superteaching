# The benchmark

[Back to the story](../README.md)

Eight German university exams, 60 marks each, 72 parts in total: calculus, statistics, Java, business administration, cost accounting, bookkeeping, information systems, spreadsheets.

| Marks out of 480 | Claude alone | + 17-agent system | + second solution |
|---|---:|---:|---:|
| Claude Sonnet, 1 run | 478.6 | 478.6 | 478.6 |
| Cost per run | $1.62 | $2.95 | $6.75 |
| Claude Haiku, mean of 3 runs | 445.0 | 440.7 | 469.6 |
| Cost per run | $0.18 | $0.29 | $1.60 |

## Setups

| | What ran |
|---|---|
| Claude alone | Claude Code without this repository's system. My other installed skills stayed on |
| + 17-agent system | the system from `claude/`, free to choose its agents. It made 0 agent starts in all 32 sessions |
| + second solution | the system, plus the instruction to have every part solved again by an independent agent and to resolve differences. 15 agent starts with Sonnet, 116 with Haiku, nearly all of them `independent-verifier`. In `run.py`: `--setup second-solution` |

Same user prompt, same files (the third setup adds a system instruction, printed in `run.py`), medium effort, model versions `claude-sonnet-5-6` and `claude-haiku-5-5`. `results/results.json` also holds a fourth series: Claude Sonnet alone with Opus as advisor, 480.0 marks for $4.57. That is the setting that misled me at first.

## The solve skill

Three more exams (`s1` to `s3`) test what the plugin's skill `solve` adds: economics, law, multiple choice, logic, physics, chemistry, English, and a bundle of Word, PowerPoint and Excel files. I wrote and froze them before the skill existed, and did not change the skill after the first result.

| Marks | Claude alone | + solve skill |
|---|---:|---:|
| Claude Sonnet, 1 run | 180.0 of 180 | 180.0 of 180 |
| Cost per run | $0.49 | $0.79 |
| Claude Haiku, mean of 3 runs | 176.8 of 180 | 177.6 of 180 |
| Cost per run | $0.04 | $0.06 |

No measurable gain. By hand I found two real mistakes: Claude alone miscalculated one physics question, and the skill left out one legal reason. The other marks were lost because the grading model overlooked an answer that was there. The table shows the marks as graded. The exams were too easy to separate the setups. All numbers are in `results/solver.json`. After the measurement only file-reading safety limits and a warning about a second sheet with the same task numbers were added to the skill.

`routing.py` checks something else: do 12 ordinary messages end up in the right place (solve, train, or no solution during a running exam)? With Haiku: 12 of 12, one run.

```bash
python3 benchmark/run.py --setup solver --exams s1 s2 s3
python3 benchmark/routing.py
```

Both only show what they would do until you add `--yes`.

## How an answer is graded

1. A model copies the final results into a form. It does not see the reference, and it may not calculate.
2. `score.py` compares them with the reference. A number that does not appear in the original answer counts as missing.
3. Reasons are judged by a second model call that has to quote the answer. No matching quote, no marks.
4. Java runs against tests in a sandbox, SQL runs read-only on a test database, the spreadsheet is recalculated with changed assumptions.

The grader itself is tested: correct sample answers get 60 marks, wrong and empty ones 0.

## Behaviour

Marks hardly tell the setups apart. `behaviour/` asks something else: does Claude act differently with the plugin? Six short conversations test three moments. Does it use the rule in the lecture notes and name the page? Does it find the root of a mistake and really look again after "corrected"? Does it change its approach after "I don't get it"?

A check needs 4 of 5 runs. Text is only added to a skill where Claude alone and the present plugin fail. Programs decide. A model only copies what a program cannot read, with a quote that has to be in the answer.

There are no results yet. The conversations are invented, short and in German.

```bash
python3 benchmark/behaviour/play.py
```

shows the state and the price and starts nothing.

## Run it

```bash
python3 benchmark/run.py --exams k4 --model haiku --yes
```

One exam with Haiku costs about $0.22 at list price, all eight with Sonnet about $3.22, grading included, charged to the account Claude Code is logged in with. Hit a usage limit? Repeat the same command later, finished exams are skipped.

You need Claude Code and Python 3.9 or newer. Java is graded only on macOS with a JDK 17 or newer, because submitted code runs only inside the macOS sandbox. The spreadsheet part needs `openpyxl`. What cannot be graded is left out of the maximum instead of counting as wrong. `--setup system` needs the installed system.

```bash
python3 -m unittest discover -s benchmark/tests
```

## Limits

- Self-made exams with one author. The references were calculated twice or executed, but nobody else has checked them.
- Photos, scans and handwriting are simulated.
- One run per exam with Sonnet, three with Haiku. Opus was not tested as the main model.
- Sonnet and the first two Haiku runs used an older version of the system. Afterwards I added rules for handwritten corrections and for listing all parts, because of mistakes on these same exams. The third Haiku run already has them, so its marks are not an independent test.
- The first "Sonnet alone" series was discarded because Opus had taken part. It is published as the fourth series. One "+ second solution" session was discarded and repeated for the same reason. Pilot runs are not included.
- In Haiku runs 1 and 2 a few sessions saved Java files outside their folder, where a later session could find them. Run 3 was isolated.
- After a first version turned out too easy for Claude alone, I made the exams harder once and then froze them.
- The first grading was partly wrong. `marks_first_grading` keeps those numbers next to the corrected ones. The corrections apply to all setups.
- `run.py` was written for publication. Its grader reproduces the marks of all 104 original sessions exactly.

## Files

| | |
|---|---|
| `exams/` | what Claude got, frozen, checksums in `exams.md5` |
| `reference/` | expected results, Java tests, test database |
| `generate/` | the scripts that made exams and references, in German |
| `results/results.json` | marks per part, cost, tokens and time of all 104 sessions |
| `results/solver.json` | the same for the 24 sessions with the solve skill |
| `behaviour/` | six conversations, the checks and the program that plays them |
| `run.py`, `score.py`, `sandbox.py`, `report.py`, `routing.py` | run, grade, isolate Java, draw the chart, test ordinary messages |
