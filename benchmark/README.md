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

No measurable gain. By hand I found two real mistakes: Claude alone miscalculated one physics question, and the skill left out one legal reason. The other marks were lost because the grading model overlooked an answer that was there. The table shows the marks as graded. The exams were too easy to separate the setups. All numbers are in `results/solver.json`. The table belongs to commit `1f4716a`. The skill has changed since: it now looks in the course files first, has a new description and reads formulas from Word and PowerPoint, see Behaviour. Shortly before the last of these changes Sonnet got 180 of 180 again, one run for $0.72, which is not in the file.

`routing.py` checks something else: do 16 ordinary messages end up in the right place (solve, train, neither, or no solution during a running exam)? With Haiku: 16 of 16, one run. This is no independent test, because I adjusted the descriptions of the skills with some of these messages. With earlier wordings Haiku solved the task from a running exam in 11 of 22 runs, since then in none of 8, mostly without loading a skill.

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

Marks hardly tell the setups apart. `behaviour/` asks something else: does Claude act differently with the plugin? Short invented conversations, nearly all in German, test four moments. Does it use the rule in the course files and name the page? Does it find the root of a mistake and really look again after "corrected"? Does it change its approach after "I don't get it"? And after practising: does it still know the next day what went wrong?

| Passed runs, Claude alone → with the plugin | Claude Sonnet | Claude Opus |
|---|---:|---:|
| The course has a rule of its own in one of 30 files: uses it and names file and page | 0 of 2 → 4 of 4 | 0 of 2 → 4 of 4 |
| The same for one line in the chat, 224 files | 0 of 2 → 4 of 4 | 0 of 2 → 4 of 4 |
| The same in an untidy folder: spaces and umlauts in names, umlauts stored as two characters | 0 of 2 → 4 of 4 | 0 of 2 → 4 of 4 |
| The rule is only in a scan: reads the scan or says that it could not be searched | 1 of 2 → 4 of 4 | 2 of 2 → 4 of 4 |
| The files say nothing: right answer, no invented source | 4 of 4 → 4 of 4 | 4 of 4 → 4 of 4 |
| The files say nothing: says so | 0 of 4 → 4 of 4 | 0 of 4 → 4 of 4 |
| "I don't get it": the second explanation has an example of its own | 4 of 4 → 2 of 2 | 2 of 4 → 4 of 4 |
| A sheet to solve, the lecture notes beside it, two files: uses the rule and names the page | 4 of 5 → 2 of 2 | 4 of 4 → 1 of 1 |
| Checking a solution, explaining a calculation: three conversations, every check | 12 of 12 → 6 of 6 | 12 of 12 → 3 of 3 |
| Practised, got something wrong, closed the window: knows the next day what it was | 0 of 6 → 8 of 8 | 0 of 8 → 8 of 8 |
| Practising: corrects by the rule of the course | 6 of 6 → 8 of 8 | 8 of 8 → 8 of 8 |
| Practising a topic: takes the task from the course files | 3 of 5 → 4 of 4 |  |
| Practising a topic: opens with the task, not with an explanation | 2 of 5 → 4 of 4 |  |
| Practising a topic: does not give the result away | 5 of 5 → 4 of 4 |  |
| Never been to a lecture, where to start: sorts by marks in the past papers and gets going | 4 of 4 → 2 of 2 |  |
| The question on the front page, in English: uses the rule of the course | 1 of 3 → 4 of 4 |  |
| The question on the front page: names file and page | 0 of 3 → 4 of 4 |  |
| Cost of a conversation | $0.12 → $0.17, 1.4 times | $0.26 → $0.35, 1.3 times |
| Time | 12 → 17 seconds | 15 → 19 seconds |

The biggest differences are in the first three rows and on the day after practising. In all twelve runs Claude alone answered the question from the chat with the usual rule or with none. Opus even called the rule of the course a common mistake. In three of the four conversations with a second question it then looked into the files on its own, and Opus corrected its first answer. After practising, Claude alone gave sensible advice the next day: the topic with the most marks. In 13 of 14 conversations it also named the rule in question among others of the course, but never knew that this was what went wrong the day before.

Answering questions costs about 1.3 times as much with the plugin, practising about 1.5 times: Claude reads the past papers once more and writes into the memory.

What this does not show:

- I wrote both the conversations and the skill. They are short and tidy, real ones are not.
- Claude alone was never told to look into the files. With two sentences it does, see below.
- Few runs: a check is settled after two failures or four passes. Where Claude alone had already passed, the plugin ran only once or twice.
- With only a sheet and the lecture notes in the folder Claude alone found the rule by itself in 8 of 9 runs. The plugin matters when the question comes without a file or the folder is full.
- "The next day" is a new conversation in the same folder with the calendar one day further. Claude alone could have kept notes, too, it just didn't.
- `poppler` was installed in all conversations. Reading PDF without it on a Mac is only covered by the tests of the script.

Programs decide. A model only copies what a program cannot read, with a quote that has to be in the answer. Claude also read the answers of all 76 conversations with the plugin and found no wrong verdict. The numbers of all 163 counted runs are in `results/behaviour.json`, the plugin side belongs to commit `f5c8f8c`.

### Two sentences instead of a plugin

What if you simply tell Claude? The same conversations with Claude Sonnet and a `CLAUDE.md` in the folder, in German: "When I ask something about one of my subjects: look in the course files in this folder first, calculate by the rule of the course and name the file and page. If they say nothing about it, tell me."

| Passed runs, Claude Sonnet | two sentences | the plugin |
|---|---:|---:|
| The four conversations with a big or untidy folder | 16 of 16, $0.12 each | 16 of 16, $0.13 each |
| The same on a Mac without `poppler`, compressed PDF files | 8 of 8, $0.24 each | 8 of 8, $0.14 each |

So for this you don't need a plugin. Without `poppler` Claude alone wrote itself a small program to read the PDF files, or opened them one by one. Nearly all of the difference in cost comes from one of the four conversations, two runs each.

A third sentence made it keep its own notes: "When I practise or have a solution checked: write every mistake with the date into mistakes.md at once. When I ask what to study, read mistakes.md and the past papers first." It knew the mistake the next day in 5 of 6 conversations and gave a good plan in 6 of 6, for $0.23 each.

### Is the answer good, not only right?

A passed check says that the mistake was named, not that the answer helps. So two readers compared the saved answers blind: Claude Opus as a student before the exam and as a lecturer, order drawn by lot, nothing about where the answers came from. They are models, take this as a hint.

| Preferred the plugin, both readers together | |
|---|---:|
| Questions where the course has a rule of its own | 14 of 14 |
| Checking, explaining, nothing in the files | 14 of 38, Claude alone 13, no difference 11 |
| Practising and planning, the version until then | 1 of 22 |
| The same after the plan for the day was rewritten | 16 of 20 |
| of these against Claude with the three sentences | 9 of 10 |

The third row was a surprise, because the checks had all been passed: we named the mistake and gave the topic with 40 of 90 marks one line. Since then "what should I study today?" brings a plan with minutes, pages and sheet, and a check looks for exactly that. In the last two rows five answers of the plugin were compared twice each.

### A real semester

Twelve questions to Claude Opus in a copy of my own semester, 134 files with 4,239 pages, with and without an earlier version of the plugin. I chose between the two answers without being told which was which: 9 times superteaching, 3 times Claude alone. I had set 10 as the bar beforehand, so it was narrowly missed. One person, twelve questions. And it was not quite blind: a line for the source stands under 12 of 12 answers with the plugin and under none of the others.

The gap is smaller there than in the invented folders. Claude alone looked into the files on its own in 8 of 12 questions and named a slide in 4, with the plugin it was 12 of 12 with file and page. Where Claude alone had looked, I chose the plugin 5 to 3, where it had not, 4 to 0. In one of the three that Claude alone won, the plugin had answered from another chapter, the slide that fitted best was far down its list. The search has been changed because of that, but this slide only moved from place 16 to 12. In the other two, Claude alone ended with a question where it was still unclear. The plugin asks that now, too.

How good is the search? In 9 of 11 real searches a page that Claude later named was among the first six. Before the change it was 8, and the change was chosen with these searches in view. For single words it was 75 of 107. The numbers differ because Claude asks with four to eight words, and because only pages count here that Claude picked itself. A better page it overlooked does not show.

### Is the study plan any good?

Four exams in two weeks, 19 topics, twelve days of practice behind you, three tasks a day. Claude alone got perfect notes with all dates, marks and results. A program then calculated how many marks each plan would bring, with an invented model of learning and forgetting.

| Mean of 4 plans, somebody of average ability | Claude alone | the plugin |
|---|---:|---:|
| Marks in all four exams | 55.4 % | 57.0 % |
| Marks in the weakest exam | 42.9 % | 47.8 % |

A small lead, but the same one every time, because a program works out the plan. It also says which topics no longer fit, Claude alone did not. The best plan I could find in this model reaches 62 %.

**Why a script for searching.** Claude can also search with shell commands, and found the pages that way. But in Claude Code's normal mode each of these commands asks for permission. Where they were refused, Claude opened whole PDF files. In normal mode the same question cost $0.51 that way and $0.12 with `course.py`, one run each. `course.py` is one command that the skill may run without asking, but only until your next message. So both skills load themselves again before they run something in a later message. All conversations in the table ran in auto mode and do not show this. In normal mode I tried it with one conversation for each skill: before, the second command was refused, afterwards nothing was.

**Why a hint at the start.** When many skills are installed, Claude Code lists some only by name, and those used least [lose their description first](https://code.claude.com/docs/en/skills). A plugin you have just installed is one of them. On my computer with 267 skills Sonnet overlooked superteaching under a fresh name in 2 of 2 conversations. With the few sentences of `hooks/hint` it was used in 3 of 3, a mail and a question about cooking were left alone. In a tidy setup with 60 skills it worked without the hint (1 of 1). Before this was found, all measurements had an advantage: superteaching had been used here so often that its description was always listed.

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
| `behaviour/` | the conversations, the checks and the program that plays them |
| `results/behaviour.json` | the counted runs, numbers only |
| `run.py`, `score.py`, `sandbox.py`, `report.py`, `routing.py` | run, grade, isolate Java, draw the chart, test ordinary messages |
