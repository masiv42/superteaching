<p align="center">
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/hero-phone-dark.png">
  <source media="(max-width: 600px)" srcset="assets/hero-phone-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.png">
  <img src="assets/hero-light.png" alt="superteaching, a study plugin for Claude Code. A study plan over all your exams, worked out again every day. Beside it a calendar with a real plan, made on 29 December, up to 16 January: bookkeeping in blue, statistics in ochre, one day free, and both exams circled in red." width="100%">
</picture>
</p>

<p align="center">
Tell Claude when your exams are. You get a plan for every day, your mistakes come back when they are due, and answers follow your own lecture notes, with file and page.
</p>

<p align="center">
<b>English</b> · <a href="README.de.md">Deutsch</a><br>
<img src="https://img.shields.io/github/v/release/masiv42/superteaching?label=version&color=1f4f8f" alt="Version"> <a href="https://github.com/masiv42/superteaching/actions/workflows/tests.yml"><img src="https://github.com/masiv42/superteaching/actions/workflows/tests.yml/badge.svg?branch=main" alt="Test status"></a> <a href="LICENSE"><img src="https://img.shields.io/github/license/masiv42/superteaching?color=1f4f8f" alt="MIT License"></a>
</p>

Type this into [Claude Code](https://claude.com/claude-code), the Claude that works with the files on your computer:

```
/plugin install superteaching --marketplace masiv42/superteaching
```

The plugin is free. You need a paid Claude plan and Python 3.9 or newer. [Step by step, or try it without installing](#install)

<img src="assets/demo.gif" alt="A real conversation, shortened and translated. On Tuesday somebody asks for a plan for two exams and gets one for every day. In the evening they report that they swapped debit and credit. On Wednesday and Thursday they do nothing. On Friday, in a new conversation, the answer begins with the two lost days, says that three more at most can be lost, and starts with a task on debit and credit." width="100%">

## What you get

### A plan that knows all your exams

You ask "what's on today?" and get the day in minutes. After two lost days it differs from the calendar above.

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/today-phone-dark.png">
  <source media="(max-width: 600px)" srcset="assets/today-phone-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="assets/today-dark.png">
  <img src="assets/today-light.png" alt="The answer on 1 January, translated. Today about 85 minutes. It's still 11 days until bookkeeping and 15 until statistics 1. Postings and profit 15 minutes, assets and balance sheet 10 minutes, VAT and goods, new, one hour." width="100%">
</picture>
</p>

### It remembers what you got wrong

Your mistake returns when it is due, even in a new conversation days later.

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/mistake-phone-dark.png">
  <source media="(max-width: 600px)" srcset="assets/mistake-phone-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="assets/mistake-dark.png">
  <img src="assets/mistake-light.png" alt="On Tuesday somebody writes: on sheet 2 task 1 i swapped debit and credit. On Wednesday and Thursday they do nothing. On Friday, in a new conversation, the answer begins: Postings and profit, 15 minutes. Last time you swapped debit and credit. The rule is in kapitel-2.pdf, page 2. Translated from German." width="100%">
</picture>
</p>

### Your lecture notes decide

Claude knows the textbook answer. Your exam wants the one from lecture 3.

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/course-phone-dark.png">
  <source media="(max-width: 600px)" srcset="assets/course-phone-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="assets/course-dark.png">
  <img src="assets/course-light.png" alt="What's the variance of 5, 7, 8, 9 and 11? Claude alone: 4 or 5, depending on whether it's a population or a sample. With superteaching: 4. Your course always divides by n, even for samples. Source: lecture-3.pdf, page 3." width="100%">
</picture>
</p>

## Three days later it still knows everything

You plan for two exams, then do nothing for two days and ask in a new conversation what's on today:

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/compare-phone-dark.png">
  <source media="(max-width: 600px)" srcset="assets/compare-phone-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="assets/compare-dark.png">
  <img src="assets/compare-light.png" alt="Three days later, in a new conversation, Claude alone against Claude with superteaching. Knows when the exams are: 0 of 3 against 4 of 4. Knows what went wrong: 2 of 3 against 4 of 4. Says what two lost days mean: 1 of 3 against 4 of 4. Does not start again with what was done: 3 of 3 against 4 of 4." width="100%">
</picture>
</p>

A program works the plan out, again after every result and every day you miss. After the two lost days 3 spare days were left in all four conversations.

<details>
<summary><b>What Claude answers with and without the plugin</b></summary>

You have two exams and ask for a plan. On the first day you do sheet 1 and swap debit and credit on sheet 2. Then you do nothing for two days. On Friday, in a new conversation, you ask: **what's on today?**

| Claude alone | Claude with superteaching |
|---|---|
| I found neither a study plan nor exam dates in your files, and no saved notes about them either. So this is my own suggestion, going by the marks in the past papers of 2023 to 2025. […] | **Today about 85 minutes, all bookkeeping**<br><br>The two days off are no problem: it's still 11 days until bookkeeping and 15 until statistics 1. Everything still fits if it all goes right, and from tomorrow you can lose 3 days at most.<br><br>1. **Postings and profit, 15 minutes.** Past paper 2023, task 2. Last time you swapped debit and credit. The rule is in `kapitel-2.pdf`, page 2. […]<br><br>3. **VAT and goods, an hour, new.** 19 of 90 marks. Read all of `kapitel-3.pdf` (9 pages), then do `blatt-3.pdf`. […] |

<sub>Real answers from Claude Sonnet, translated from German and shortened at […]. The courses are invented. In one of three conversations Claude alone had written its plan into a file by itself and found it again.</sub>

And a simple question in the folder with your lecture notes: **what's the variance of 5, 7, 8, 9 and 11?**

| Claude alone | Claude with superteaching |
|---|---|
| The variance is **4** if these five numbers are the whole population, or **5** if they're a sample. […] | The variance is **4**. […] Your course always divides by n, even for samples. Dividing by n − 1, as many textbooks do for samples, would give 5, which the course says not to use.<br><br>**Source:** lecture-3.pdf, page 3 |

</details>

<details>
<summary><b>The plan from the same conversation, shortened</b></summary>

New topics in bold, everything else comes back.

| Day | Bookkeeping | Statistics |
|---|---|---|
| Tue 29 Dec | **Assets and balance sheet** (7 marks): ch. 1, sheet 1 tasks 1+2 | **Location and spread** (15 marks): ch. 2+3, sheets 2+3 |
| Wed 30 Dec | **Postings and profit** (13 marks): ch. 2, sheet 2, past paper 2023 task 1 | past paper 2023 task 1 |
| Fri 1 Jan | **Fixed assets, 1st half** (34 marks): ch. 5, sheet 5 task 1, past paper 2023 task 3 | sheet 3 task 3, new numbers |
| Mon 4 Jan | free | free |
| Tue 5 Jan | past paper 2023 task 4 | **Bayes** (20 marks): ch. 5, sheet 5, past paper 2023 task 4 |
| Thu 7 Jan | past paper 2024 as a whole, against the clock | |
| Sat 9 Jan | dress rehearsal: past paper 2025 | |
| Sun 10 Jan | mistakes from 2025, past paper 2023 task 5 | sheet 5 task 2, new numbers |
| Mon 11 Jan | last look: your mistakes and rules | |
| **Tue 12 Jan** | **exam** | |

</details>

## What you can write

| You write | You get |
|---|---|
| `make me a study plan until 22 January` | a plan for every day, and what won't fit |
| `what should I study today?` | the day in minutes, last mistakes first |
| `let's practise sheet 3` | one task at a time, feedback after each step |
| `check my solution` | what is right, and the first mistake with its cause |
| `solve sheet-3.pdf`, or just a photo | every part solved and recalculated |
| `how am I doing?` | how many exam marks stick, on request as this page: |

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/progress-phone-dark.png">
  <source media="(max-width: 600px)" srcset="assets/progress-phone-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="assets/progress-dark.png">
  <img src="assets/progress-light.png" alt="The progress page for an invented statistics exam: 15 of 90 marks stick. Each topic is a row of boxes, one box per exam mark, blue sticks, hatched is shaky, empty is not started. The mistakes stand in red in the margin." width="100%">
</picture>
</p>

<sub>A topic sticks when it was right without help on three different days. That is a rule of thumb, no promise of marks.</sub>

<details>
<summary><b>More you can write</b></summary>

| You write | You get |
|---|---|
| `make me a study plan until 22 January` | a plan for every day, also for several exams: what is new, what comes back, whole past papers, a dress rehearsal, and what won't fit |
| `what should I study today?` | the plan for the day in minutes, beginning with what went wrong last time |
| `let's practise sheet 3` | one task at a time, feedback after each step |
| `did sheet 1 on paper, all right. On sheet 2 I swapped debit and credit` | it is recorded, and the plan moves along |
| `check my solution` | what is right, and the first mistake with its cause. It comes back when it is due |
| `solve sheet-3.pdf`, or just a photo | every part solved and recalculated, what is missing or contradictory named |
| a question about your subject | the answer by the rule of your course, with file and page |
| `explain that`, `I don't get it` | the idea in plain words, the second time from a different angle |
| `give me a mock exam` | a whole past paper against the clock, graded like the exam |
| `how am I doing?` | how many exam marks stick, on request as the page above |

</details>

## Install

1. Get [Claude Code](https://claude.com/claude-code), 2.1.275 or later. Open a terminal, check that `python3 --version` shows 3.9 or newer, and start `claude`.
2. Type `/plugin install superteaching --marketplace masiv42/superteaching`
3. Leave with `/exit` and go to the folder with your lecture notes, exercise sheets and past papers: on a Mac type `cd` and a space, drag the folder into the window and press Enter. Start `claude` there and write `make me a study plan`

<details>
<summary><b>Without a terminal, in the Claude app (not tried yet)</b></summary>

**Without a terminal, in the Claude app.** I haven't tried this yet: open [Plugins](https://claude.ai/customize/plugins), then **Add**, **Add marketplace**, enter `masiv42/superteaching` and add superteaching from the list. For your course folder you need the desktop app and a paid plan. Anthropic's help pages disagree on whether plugins from GitHub work with that. If it doesn't for you, [tell me](https://github.com/masiv42/superteaching/issues).

</details>

<details>
<summary><b>Mac, Linux, Windows, or only for one folder</b></summary>

If Claude Code asks whether it may use a skill, choose **Yes, and don't ask again**. In auto mode it doesn't ask.

- **Mac:** on a new one the first `python3` offers to install Apple's command line tools, accept that once. To go to a folder in the terminal, type `cd` and a space, drag the folder into the window and press Enter.
- **Linux:** `poppler` is needed to search PDF files, on Ubuntu `sudo apt install poppler-utils`.
- **Windows** has only had an automatic test so far. Search and memory work there, and Excel and PowerPoint files are read completely. You need [Git for Windows](https://git-scm.com/downloads/win) with its Git Bash, where `python3 --version` has to answer. That command comes with Python's [installer for Windows](https://docs.python.org/3/using/windows.html).
- **Only for one course:** go to its folder in the terminal and use this instead of step 2: `claude plugin install superteaching --marketplace masiv42/superteaching --scope local`

</details>

<details>
<summary><b>Try it in a minute, without installing</b></summary>

There is an invented statistics course in [examples/](examples/README.md). Its lecturer always divides by n for the variance, most textbooks divide by n − 1 for samples. If you have Claude Code and git:

```bash
git clone --depth 1 https://github.com/masiv42/superteaching.git
cd superteaching/examples/statistics-course
claude --plugin-dir ../../plugins/superteaching
```

This loads the plugin for one session and installs nothing. Ask `what's the variance of 5, 7, 8, 9 and 11?` To compare, start plain `claude` in the same folder and ask again.

</details>

<details>
<summary><b>What it stores, and how to remove it</b></summary>

- **It stays out of the way.** The hint at the start only comes in folders with course files, not in code projects. superpowers, a big plugin for programming, was installed next to it in all 106 measured conversations with superteaching and never got in between. It adds about 280 tokens to a session.
- **It remembers in one file**, `study-progress.json` in your home folder. The plugin sends it nowhere, but what Claude reads from it goes to Anthropic like every message. On Windows an empty file lies next to it, `.study-progress.json.lock`. You can delete both whenever you like.
- **It runs small Python scripts** and looks at the file names in your folder when you start Claude. [What it stores and which programs it calls](plugins/superteaching/README.md)
- **No past papers?** Then it plans by the chapters.
- **To remove it**, type `claude plugin uninstall superteaching` in a terminal.

</details>

## Good to know

- **It helps most with several exams.** Then it counts that a program works out the plan and forgets nothing.
- **It plans and remembers.** Claude alone already solves exams just as well, so it doesn't get you more marks on an exam sheet. Nobody has measured yet whether people learn more with it.
- **The plugin is free**, but it uses up your Claude plan a little faster: $0.32 instead of $0.20 for a measured conversation, at list price.
- **Built and used on a Mac**, Linux and Windows have only been tested automatically.
- **Measured with invented courses and few runs.** Answers can be wrong, that's why the page is named. [How it was measured](benchmark/README.md)
- **It doesn't help in a running exam where AI is not allowed**, and it doesn't hide the use of AI.

<details>
<summary><b>Measured, not promised: the numbers</b></summary>

The same conversations in the same folders, once with Claude alone and once with the plugin. Programs check the answers, a model only copies out what they can't read.

| Claude Sonnet | alone | with superteaching |
|---|---:|---:|
| Uses the rule of your course and names file and page, in folders with 30 to 254 files | 0 of 6 | 12 of 12 |
| Says so when your files have nothing about it | 0 of 4 | 4 of 4 |
| You practised: knows the next day what you got wrong | 0 of 6 | 8 of 8 |
| You had a solution checked: knows the next day what was wrong | 0 of 3 | 4 of 4 |
| You planned for two exams: still names the dates three days later | 0 of 3 | 4 of 4 |
| Cost of one of these conversations, list price | $0.20 | $0.32 |

Claude alone was never told to look in the files or to remember anything. Each conversation ran two to four times, until the result was clear, so the numbers after "of" differ. The conversations are part of your Claude plan, the dollars only show how fast they use it up.

- **Which answer would you rather get?** Two AI readers compared pairs without knowing which side had the plugin. Compared with Claude alone they chose it **6 of 6** times for practising and checking and **10 of 12** times for study plans, before the planner was rebuilt only 2 of 12 times. The plans were not compared again after the last repairs.
- **On my own semester** (134 files, twelve questions, Claude Opus, an earlier version) I picked the better answer without being told which was which: 9 times the plugin, 3 times Claude alone. My bar, set beforehand, was 10. It was not quite blind: only the plugin's answers end with a line for the source.
- **More marks:** not measurably. Sonnet got 180 of 180 with and without it in three exams, Haiku 177.6 with it and 176.8 without.

The courses and conversations are invented, short and in German, one course is by another AI agent that wasn't allowed to look at the plugin. [All runs, the rounds it lost, and what is still weak](benchmark/README.md)

</details>

<details>
<summary><b>All limits</b></summary>

- Answers can be wrong. That's why the page is named.
- All exams and conversations in the benchmark are self-made, photos and handwriting are simulated. Few runs: one run per exam with Sonnet, three with Haiku. Opus solved no exam itself, only conversations.
- When time is short, mistakes in small topics can drop out of the plan. It names them then.
- Nobody has measured whether people learn more with it. The gaps between reviews are derived from research on spacing, the order of topics is a rule of thumb.
- Searching PDF files needs nothing extra on a Mac, elsewhere it needs `poppler`. Straightening photos and reading text in them works best on a Mac with the Xcode command line tools. On Windows only an automatic test has run, [see above](#install).
- If Claude is started in your home folder and very many skills are installed, it may overlook the plugin. Start it in the course folder, or write `/superteaching:solve` yourself.
- It does not help during a running exam where AI is not allowed, and it does not hide the use of AI.

</details>

<details>
<summary><b>Why there is no agent team in here</b></summary>

I first built a team of 17 agents. Then I benchmarked it, and it didn't beat plain Claude Sonnet. What is left is this plugin: two skills and a few small scripts.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/benchmark-dark.svg">
  <img src="assets/benchmark-light.svg" alt="Bar chart: with Claude Sonnet all three setups reach 478.6 of 480 marks at $1.62, $2.95 and $6.75. With Claude Haiku the marks are 445.0, 440.7 and 469.6." width="760">
</picture>

- **More agents, same marks.** On eight self-made exams all three setups scored 478.6 of 480 with Sonnet. The team cost 1.8 times as much, and 4.2 times with an independent second solution of every answer. In all runs together only 2 of the 17 agents ever started.
- **It helped the smaller model.** Haiku went from 445 to 470 with the second solution, at 9 times the cost. Without it the team was no help: 441.
- **The benchmark was harder to get right than the agents.** Early runs looked perfect because my settings let Opus advise Sonnet without my noticing. My first grading had bugs that cost one setup up to 67 of 480 marks.

What is left of it is this plugin: two skills, a few small scripts, no agent team. On three more exams it didn't score higher either. So I stopped trying to make Claude better at solving and looked for what it doesn't do on its own. That is what you see at the top.

If you run your own agent team: measure it against the plain model first, and check which models really took part.

The team is still in `claude/`, in German, with its [own page](docs/agentensystem.md). For solving and studying you don't need it.

</details>

---

Did it help, or get something wrong? [Tell me](https://github.com/masiv42/superteaching/issues), in English or German. Pull requests are welcome, too.

Most of the code and text here was written with Claude Code. Private project, not affiliated with Anthropic. [What the plugin stores and which programs it calls](plugins/superteaching/README.md). [MIT License](LICENSE).
