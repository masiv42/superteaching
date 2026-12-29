# superteaching

**Claude knows the textbook answer. Your exam wants the one from lecture 3.**

A study plugin for Claude. It answers from your course files and names the page, remembers what you got wrong, and tells you every day what to study until the exam.

English · [Deutsch](README.de.md)

You ask, in the folder with your lecture notes: **what's the variance of 5, 7, 8, 9 and 11?**

| Claude alone | Claude with superteaching |
|---|---|
| The variance is **4** if these five numbers are the whole population, or **5** if they're a sample. […] | The variance is **4**. […] Your course always divides by n, even for samples. Dividing by n − 1, as many textbooks do for samples, would give 5, which the course says not to use.<br><br>**Source:** lecture-3.pdf, page 3 |

You practise, get the variance wrong and close the window. The next day you ask: **what should I study today?**

| Claude alone | Claude with superteaching |
|---|---|
| **Study chapter 7 (estimation) today.** In the past papers of 2023, 2024 and 2025 this task brings **40 of 90 marks** every time, more than any other topic.<br><br>**Plan for today (about 2 hours)**<br><br>1. **Read chapter 7** (20 min): […] | **Today, about 75 minutes**<br><br>1. **Location and spread, 15 minutes.** Past paper 2024, task 1. Last time the variance went wrong because you divided by n − 1 instead of n. The rule is in kapitel-3.pdf, page 3.<br><br>2. **Confidence interval and sample size, an hour, new.** It brings 40 marks, more than any other topic. Today the first half: read kapitel-7.pdf, pages 2 to 4, then do blatt-7.pdf, task 1. […] |

<sub>Real answers from Claude Sonnet, shortened at […], from two invented courses. The second pair is translated from German. Claude alone makes a sensible plan there, too, and lists the rule for the variance. It just doesn't know that you got it wrong.</sub>

Both also work with [a few sentences in a file](#you-may-not-need-it) instead of a plugin. What only the plugin has is a program that works out the study plan over all your exams and tells you how many days you can still lose.

## Install

You need [Claude Code](https://claude.com/claude-code) 2.1.275 or later with a paid Claude plan, and Python 3.9 or newer. The plugin itself is free.

1. Open a terminal and start `claude`.
2. Type this into Claude:
   ```
   /plugin install superteaching --marketplace masiv42/superteaching
   ```
3. Leave with `/exit`, go to the folder with your lecture notes, exercise sheets and past papers, and start `claude` there.

- **Mac:** on a new one the first `python3` offers to install Apple's command line tools, accept that once.
- **Linux:** `poppler` is needed to search PDF files, on Ubuntu `sudo apt install poppler-utils`.
- **Windows**, which I haven't tested yet: [Git for Windows](https://git-scm.com/downloads/win) with its Git Bash, where `python3 --version` has to answer. That command comes with Python's [installer for Windows](https://docs.python.org/3/using/windows.html).

What it does on your computer:

- **It runs small Python scripts.** If Claude Code asks whether it may use a skill, choose **Yes, and don't ask again**. In auto mode it doesn't ask.
- **It remembers in one file**, `study-progress.json` in your home folder. The plugin sends it nowhere, but what Claude reads from it goes to Anthropic like every message.
- **It looks at the file names** in your folder when you start Claude, to see whether there are course files.
- **To remove it**, type `claude plugin uninstall superteaching` in a terminal.

**Without a terminal, in the Claude app.** I haven't tried this yet: open [Plugins](https://claude.ai/customize/plugins), then **Add**, **Add marketplace**, enter `masiv42/superteaching` and add superteaching from the list. For your course folder you need the desktop app and a paid plan. Connect the folder there. Anthropic's help pages disagree on whether plugins from GitHub work with that. If it doesn't for you, [tell me](https://github.com/masiv42/superteaching/issues).

## What you can write

| You write | You get |
|---|---|
| a question about your subject | the answer by the rule of your course, with file and page |
| `solve sheet-3.pdf`, or just a photo | every part solved, numbers recalculated, what is missing or contradictory named |
| `check my solution` | which parts are right, the first mistake with its cause. For tasks from your files it comes back when it is due |
| `explain that`, `I don't get it` | the idea in plain words, the second time from a different angle |
| `let's practise sheet 3` | one task at a time, feedback after each step, every mistake remembered |
| `what should I study today?` | a plan for the day, in minutes: first what went wrong, with a task and the page of the rule, then the topic with the most marks, with pages and sheet |
| `give me a mock exam` | a whole past paper against the clock, graded like the exam, every mistake with rule and page |
| `make me a study plan until 22 January` | a plan for every day, also for several exams: what is new, what comes back with which task, and whole past papers with time for the mistakes, the newest as dress rehearsal. It is worked out again after every result and every day you miss. When time is short it aims for 60 % of the marks in every exam first and says what won't fit |
| `how am I doing?` | how many exam marks stick, are shaky or not started, on request as the page below |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/progress-dark.png">
  <img src="assets/progress-light.png" alt="The progress page for a statistics exam: 15 of 90 marks stick. Each topic is a row of boxes, one box per exam mark, blue sticks, hatched is shaky, empty is not started. The mistakes stand in red in the margin. Below, the plan for the next days." width="760">
</picture>

## Measured, not promised

The same conversations in the same folders, three times: Claude alone, Claude with four sentences of instructions in a file, and Claude with the plugin.

| Claude Sonnet | alone | with four sentences | with superteaching |
|---|---:|---:|---:|
| Uses the rule of your course and names file and page, in folders with 30 to 254 files | 0 of 6 | 12 of 12 | 12 of 12 |
| Says so when your files have nothing about it | 0 of 4 | 4 of 4 | 4 of 4 |
| You practised: knows the next day what you got wrong | 0 of 6 | 8 of 8 | 8 of 8 |
| You had a solution checked: knows the next day what was wrong | 0 of 3 | 3 of 3 | 4 of 4 |
| You planned for two exams: still knows the dates three days later | 0 of 3 | 0 of 4 | 4 of 4 |
| Marks in three exams, solved as a whole | 180 of 180 | not measured | 180 of 180 |
| Cost of one of these conversations, list price | $0.20 | $0.22 | $0.32 |

Each conversation was repeated two to four times, until the result was clear. That is why the numbers after "of" differ. The plugin is free and the conversations are part of your Claude plan. The dollars only show how fast they use it up.

**In this table the middle column is as good as the right one, except for several exams, and it was cheaper.** Two more sentences close most of that gap, too. All six are [further down](#you-may-not-need-it). They were less reliable on the day after a checked exam in the second course below: there they knew the mistake in 2 of 4 conversations, the plugin in 4 of 4.

The exams were solved with an earlier version. The conversations are invented, short and in German, and I wrote both them and the plugin. [All runs and how they are checked](benchmark/README.md)

**Which answer would you rather get?** Two AI readers compared pairs of conversations without knowing which side had the plugin.

- **Study plans:** at first they preferred the others, 21 of 26 times, and still 20 of 26 after a first change. Claude's own plans had more whole past papers and kept the last days for one exam. So I rebuilt the planner, and then it was **21 of 26 for the plugin**. That was the version before the last repairs. The plans have not been compared blind again since.
- **Practising, having an exam checked, coming back later:** the very first round was lost, 1 of 22 for practising. After several changes it was 41 of 42 for the plugin, on the second course and with two exams. On the statistics course it was then only 11 of 18, partly because the new planner put off a mistake it had promised for that day. After the repair it was **16 of 18**. Against the four sentences that was 10 of 12, but never by a clear margin.

**On a second course, written by another AI agent** that wasn't allowed to look at the plugin. At the first attempt the plugin passed 52 of 56 checks there, Claude with four sentences 53 of 56, Claude alone 32 of 42. What it missed was the study plan for somebody who starts from zero: the basics came too late, or it didn't say which topic brings the most marks. I've changed that, now it's 56 of 56. So for the study plan this course is no independent test any more, nor is it one for the day after a checked exam, where I also repaired something because of it.

**On a real semester** (134 files, twelve questions, Claude Opus, an earlier version) the gap was smaller. Claude alone looked into the files on its own in 8 of 12. I picked the better answer of each pair without being told which was which: 9 times the plugin, 3 times Claude alone. My own bar was 10. It was not quite blind: only the plugin's answers end with a line for the source.

**What it doesn't do:** get more marks out of an exam sheet. Claude alone already solves them just as well.

## You may not need it

Claude alone was never told to look in the files or to remember anything. Put this into a file called `CLAUDE.md` in your course folder, and it will:

```
When I ask something about one of my subjects: look in the course files in this folder first, calculate by the rule of the course, and name the file and page. If they say nothing about it, tell me.
When I practise or have a solution checked: write every mistake with the date into mistakes.md at once. When I ask what to study, read mistakes.md and the past papers first.
```

That is the middle column of the table. With several exams ahead, add this, otherwise the dates are gone in the next conversation:

```
When I mention exam dates or you make me a study plan: write both into plan.md and tick off there what I have done. When I ask what to study, read plan.md first, too.
```

With all six sentences Claude passed 11 of 12 checks in the conversation with two exams, the plugin 16 of 16. I measured the [German version](README.de.md#vielleicht-brauchst-du-es-gar-nicht).

- **Take the sentences** if you don't mind looking after these files and want to change the instructions yourself.
- **Take the plugin** if you'd rather not write or look after anything, and want a program instead of Claude's guess for the plan: when each topic comes back, what won't fit, how many days you can still lose. A page shows how many marks stick.

## Try it in a minute

There is an invented statistics course in [examples/](examples/README.md). Its lecturer always divides by n for the variance, most textbooks divide by n − 1 for samples.

```bash
git clone --depth 1 https://github.com/masiv42/superteaching.git
cd superteaching/examples/statistics-course
claude --plugin-dir ../../plugins/superteaching
```

This loads the plugin for one session and installs nothing. Ask `what's the variance of 5, 7, 8, 9 and 11?` To compare, start plain `claude` in the same folder and ask again. If you have already installed the plugin, run `claude plugin disable superteaching` before that and `claude plugin enable superteaching` afterwards.

## Why there is no agent team in here

I first built a team of 17 agents. Then I benchmarked it, and it didn't beat plain Claude Sonnet.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/benchmark-dark.svg">
  <img src="assets/benchmark-light.svg" alt="Bar chart: with Claude Sonnet all three setups reach 478.6 of 480 marks at $1.62, $2.95 and $6.75. With Claude Haiku the marks are 445.0, 440.7 and 469.6." width="760">
</picture>

- **More agents, same marks.** On eight self-made exams all three setups scored 478.6 of 480 with Sonnet. The team cost 1.8 times as much, and 4.2 times with an independent second solution of every answer. In all runs together only 2 of the 17 agents ever started.
- **It helped the smaller model.** Haiku went from 445 to 470 with the second solution, at 9 times the cost. Without it the team was no help: 441.
- **The benchmark was harder to get right than the agents.** Early runs looked perfect because my settings let Opus advise Sonnet without my noticing. My first grading had bugs that cost one setup up to 67 of 480 marks.

What is left of it is this plugin: two skills, a few small scripts, no agent team. On three more exams it didn't score higher either, not measurably: 180 of 180 with and without it on Sonnet, 177.6 and 176.8 on Haiku. So I stopped trying to make Claude better at solving and looked for what it doesn't do on its own. That is what you see at the top.

If you run your own agent team: measure it against the plain model first, and check which models really took part.

The team is still in `claude/`, in German, with its [own page](docs/agentensystem.md). For solving and studying you don't need it.

## Limits

- Answers can be wrong. That's why the page is named.
- All exams and conversations in the benchmark are self-made, photos and handwriting are simulated. Few runs: one run per exam with Sonnet, three with Haiku. Opus solved no exam itself, only conversations.
- When time is short, mistakes in small topics can drop out of the plan. It names them then.
- Nobody has measured whether people learn more with it. The gaps between reviews are derived from research on spacing, the order of topics is a rule of thumb.
- Searching PDF files needs nothing extra on a Mac, elsewhere it needs `poppler`. Straightening photos and reading text in them works best on a Mac with the Xcode command line tools. Not tested on Windows.
- If Claude is started in your home folder and very many skills are installed, it may overlook the plugin. Start it in the course folder, or write `/superteaching:solve` yourself.
- It does not help during a running exam where AI is not allowed, and it does not hide the use of AI.

The [plugin's own page](plugins/superteaching/README.md) lists what it stores and which programs it calls.

Issues and pull requests are welcome in English or German. Most of the code and text here was written with Claude Code. Private project, not affiliated with Anthropic. [MIT License](LICENSE).
