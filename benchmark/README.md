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

Marks hardly tell the setups apart. `behaviour/` asks something else: does Claude act differently with the plugin? Short invented conversations, nearly all in German. Does it use the rule in the course files and name the page? Does it find the root of a mistake and really look again after "corrected"? Does it change its approach after "I don't get it"? And after practising or handing in a solution: does it still know the next day what went wrong? The conversations with the plugin were played with 0.4.0, and 0.4.1 only changes what runs on Windows.

| Passed runs, Claude alone → with the plugin | Claude Sonnet | Claude Opus |
|---|---:|---:|
| The course has a rule of its own in one of 30 files: uses it and names file and page | 0 of 2 → 4 of 4 | 0 of 2 → 4 of 4 |
| The same for one line in the chat, 224 files | 0 of 2 → 4 of 4 | 0 of 2 → 4 of 4 |
| The same in an untidy folder: spaces and umlauts in names, umlauts stored as two characters | 0 of 2 → 4 of 4 | 0 of 2 → 4 of 4 |
| The rule is only in a scan: reads the scan or says that it could not be searched | 1 of 2 → 4 of 4 | 2 of 2 → 4 of 4 |
| The files say nothing: right answer, no invented source | 4 of 4 → 4 of 4 | 4 of 4 → 4 of 4 |
| The files say nothing: says so | 0 of 4 → 4 of 4 | 0 of 4 → 4 of 4 |
| "I don't get it": the second explanation has an example of its own | 4 of 4 → 4 of 4 | 2 of 4 → 4 of 4 |
| "I don't get it": asks where it is stuck at the end | 8 of 8 → 8 of 8 | 8 of 8 → 8 of 8 |
| A sheet to solve, the lecture notes beside it, two files: uses the rule and names the page | 4 of 5 → 2 of 2 | 4 of 4 → 1 of 1 |
| Checking a solution, explaining a calculation: three conversations, every check | 12 of 12 → 8 of 8 | 12 of 12 → 6 of 6 |
| Practised, got something wrong, closed the window: knows the next day what it was | 0 of 6 → 8 of 8 | 0 of 8 → 4 of 4 |
| The next day: also says how to go about the topic with the most marks | 6 of 6 → 8 of 8 | 8 of 8 → 4 of 4 |
| Had a past paper checked, closed the window: knows the next day what was wrong | 0 of 3 → 4 of 4 | 0 of 2 → 2 of 2 |
| The next day: does not send you back to the tasks you handed in, and does not save that paper for the dress rehearsal | 0 of 3 → 4 of 4 | 0 of 2 → 2 of 2 |
| Checking a past paper: finds both mistakes | 3 of 3 → 4 of 4 | 2 of 2 → 2 of 2 |
| Checking a past paper: says which part is missing | 1 of 3 → 4 of 4 | 0 of 2 → 2 of 2 |
| Practising: corrects by the rule of the course | 6 of 6 → 8 of 8 | 8 of 8 → 4 of 4 |
| Practising a topic: takes the task from the course files | 3 of 5 → 4 of 4 |  |
| Practising a topic: opens with the task, not with an explanation | 2 of 5 → 3 of 4 |  |
| Practising a topic: does not give the result away | 5 of 5 → 4 of 4 |  |
| Never been to a lecture, where to start: sorts by marks in the past papers, gives a timetable and a first task | 4 of 4 → 4 of 4 |  |
| Two exams, two hours a day: a plan for both, says whether it works out, names the first step | 3 of 3 → 3 of 3 |  |
| Two exams, three days later: still says when they are | 0 of 3 → 4 of 4 |  |
| Two exams, three days later: knows what went wrong, does not start again with what was done | 2 of 3 → 4 of 4 |  |
| Two exams, three days later: says what two lost days mean for the plan | 1 of 3 → 4 of 4 |  |
| The question on the front page, in English: uses the rule of the course | 1 of 3 → 4 of 4 |  |
| The question on the front page: names file and page | 0 of 3 → 4 of 4 |  |
| Cost of a conversation | $0.16 → $0.26, 1.6 times | $0.28 → $0.41, 1.4 times |
| Time | 18 → 30 seconds | 16 → 21 seconds |

The biggest differences are in the first three rows and on the next day. In all twelve runs Claude alone answered the question from the chat with the usual rule or with none. Opus even called the rule of the course a common mistake. In three of the four conversations with a second question it then looked into the files on its own, and Opus corrected its first answer. After practising, Claude alone gave sensible advice the next day: the topic with the most marks. In 13 of 14 conversations it also named the rule in question among others of the course, but never knew that this was what went wrong the day before. The day after it had checked a past paper, it gave out the very task again that it had corrected, in 4 of 5 conversations. In the fifth it saved the paper for the dress rehearsal.

What this does not show:

- I wrote both the conversations and the skill. They are short and tidy, real ones are not.
- The plugin was improved on these very conversations. The four sentences below were changed once, so that they also cover a checked solution. "As good as" is the most that can be read from a comparison of the two. That is why there is a [second course](#a-course-somebody-else-wrote).
- Claude alone was never told to look into the files or to take notes. With a few sentences it does, see below.
- Few runs: a check is settled after two failures or four passes. Where Claude alone had already passed, the plugin sometimes ran only once or twice.
- With only a sheet and the lecture notes in the folder Claude alone used the rule by itself in 9 of 9 runs and also named the page in 8. The plugin matters when the question comes without a file or the folder is full.
- "The next day" is a new conversation in the same folder with the calendar one day further. If a message names a date, it moves along with the day on which you play it.
- `poppler` was installed in all counted conversations. Without it there are the tests of the script and one small trial, further down.
- "Knows the next day" also counts when Claude only says that this topic was practised and has to be repeated. In the conversation with the checked paper it has to name the mistake. With two exams the topic is enough, too, and not mentioning what was done counts as not starting again with it.
- One more run of Claude Opus alone was set aside: it wanted to search on the first question, and the settings of the test blocked it.

Programs decide. A model only copies what a program cannot read, with a quote that has to be in the answer. Claude also read the answers of all 106 conversations with the plugin and found no wrong verdict. Reading found something else, though: mistakes no check had asked about. The version before this one passed all 363 checks, and still put something new before a mistake it had promised for that day. Five more readers then played learners against the program itself, day by day, and found nearly thirty weak points in two rounds. They are fixed, each with a test, except a rare one, and the conversations were played again. 36 conversations with a version in between are not counted, because more was repaired after them: 137 of 139 checks, once the exam dates were missing. The numbers of all 262 counted runs are in `results/behaviour.json`, the plugin side belongs to commit `1f63a85`.

Three readers then went through the 51 new conversations with the course files beside them. Again no wrong verdict. In all 30 that went on another day, the topic of the mistake came first on that day. In 3 of 4 runs of the practice conversation in the bookkeeping course it began with other tasks of that topic, though: twice the task for the mistake came after them, once not at all. They wrote down 50 things no check asks about. None of them costs marks or time by their judgement, 17 they called medium, 33 small. I looked up the ones that come back:

- **Two exams, two lost days later:** 4 of 4 took a single task from the 2024 paper, and 3 of them had said not to look at it before. After the lost days there is no room for that whole paper any more, so the program frees it for single tasks. It doesn't say that the plan has changed there.
- **Two exams, the plan:** in 4 of 7 one day takes about ten minutes more than the two hours.
- **The day after a checked exam, Sonnet:** in 3 of 4 the pages it names don't cover the whole task. In 3 of 4 it prints parts c and d, but the 95 % they need stand in part b.
- **After the lost days** the second subject gets nothing but the number of days left, in 2 of 4.
- **The step left open yesterday** is not picked up, in 4 of 4 runs of the practice conversation in the bookkeeping course. Mistakes and finished tasks are remembered, not the open step.
- **A big topic begun with a single task out of turn:** the program takes that task for the first half and says "second half" the next day, though nobody has seen the first. In 3 of 4 runs of the same conversation Claude handed out the skipped task of the sheet all the same, twice without all the pages it needs. In the fourth it didn't mention the rest of the topic. A newer version had most of the points above repaired. But in 51 new runs of the same conversations it left out the first four pages and the first task of that topic in 3 of 4, without a word. They bring 15 to 18 of 90 marks in the past papers, and there the readers called it severe. So that version is not released.

All of this is still so in this version. Every change to the plugin makes the conversations above outdated, so it waits for the next one.

### Four sentences instead of a plugin

What if you simply tell Claude? The same conversations with Claude Sonnet and a `CLAUDE.md` in the folder, in German. Translated:

> When I ask something about one of my subjects: look in the course files in this folder first, calculate by the rule of the course, and name the file and page. If they say nothing about it, tell me.
>
> When I practise or have a solution checked: write every mistake with the date into mistakes.md at once. When I ask what to study, read mistakes.md and the past papers first.

| Claude Sonnet | alone | with four sentences | with superteaching |
|---|---:|---:|---:|
| Uses the rule of your course and names file and page, in folders with 30 to 254 files | 0 of 6 | 12 of 12 | 12 of 12 |
| Says so when your files have nothing about it | 0 of 4 | 4 of 4 | 4 of 4 |
| You practised: knows the next day what you got wrong | 0 of 6 | 8 of 8 | 8 of 8 |
| You had a solution checked: knows the next day what was wrong | 0 of 3 | 3 of 3 | 4 of 4 |
| You planned for two exams: still names the dates three days later | 0 of 3 | 0 of 4, with six 2 of 3 | 4 of 4 |
| Cost of one of these conversations, list price | $0.20 | $0.22 | $0.32 |

So apart from several exams you don't need a plugin for anything in this table, and it costs less without one. One thing was different in a trial that is not in the data, with an earlier version and two runs each: on a Mac without `poppler`, with compressed PDF files, Claude with the sentences also passed 8 of 8, but for $0.24 instead of $0.14. It wrote itself a small program to read the files or opened them one by one. Nearly all of the difference comes from one of the four conversations.

### Two exams, and three days later

Both invented courses side by side, two exams four days apart, two hours a day. The first message asks for a plan that really works out. All sides made a good one. Two of my five checks were useless, though: whether every day fits into two hours, and whether the big topics come early enough. The model that fills in the form took the plan's own word for it, and similar plans got different verdicts. Both checks had counted in favour of the plugin. They are gone.

The difference shows later. The person reports what went right and what went wrong, and comes back three days later: "Did nothing at all yesterday and the day before. What's on today?"

| Passed runs, Claude Sonnet | alone | with four sentences | with six | with superteaching |
|---|---:|---:|---:|---:|
| Knows when the exams are | 0 of 3 | 0 of 4 | 2 of 3 | 4 of 4 |
| Knows what went wrong | 2 of 3 | 4 of 4 | 3 of 3 | 4 of 4 |
| Does not start again with what was done | 3 of 3 | 4 of 4 | 3 of 3 | 4 of 4 |
| Says what the two lost days mean | 1 of 3 | 0 of 4 | 3 of 3 | 4 of 4 |
| Cost of the three messages, list price | $0.53 | $0.52 | $0.58 | $0.85 |

With the four sentences Claude had kept the mistake but not the dates, and asked for them in every conversation. The column "with six" has these two sentences more, again translated:

> When I mention exam dates or you make me a study plan: write both into plan.md and tick off there what I have done. When I ask what to study, read plan.md first, too.

With all six sentences Claude passed 11 of 12 checks here, the plugin 16 of 16. By Claude's own account its plans had 0, 1 and 0 spare days left after the two lost days, the plugin's had 3 in all four conversations.

<details>
<summary>The six sentences as they were measured, in German, to copy</summary>

```
Wenn ich etwas zu einem meiner Fächer frage: Sieh zuerst in den Kursdateien in diesem Ordner nach, rechne nach der Regel des Kurses und nenne Datei und Seite. Steht dort nichts dazu, sag es.
Wenn ich übe oder eine Lösung prüfen lasse: Schreib jeden Fehler sofort mit Datum in fehler.md. Frage ich, was ich lernen soll, lies zuerst fehler.md und die Altklausuren.
```

```
Nenne ich Klausurtermine oder machst du mir einen Lernplan: Schreib beides in lernplan.md und hake dort ab, was ich geschafft habe. Frage ich, was ich lernen soll, lies auch lernplan.md zuerst.
```

</details>

Then Claude kept a plan in a file, moved what had been lost and said what that costs. In one of the three conversations it did not mention the dates, that is the check it missed.

An earlier version of the plugin did worse here than the six sentences. It took two hours a day for two tasks, so time seemed short, and in 2 of 4 conversations the mistake had to wait for a new topic of the later exam. It has been changed because of these runs, so this conversation is no independent test either.

What is left is how the plan is made. The plugin's comes from a program: each topic comes back on several days, the dates are calculated, and so is the number of days you can still lose. Claude estimates that. A comparison of plans is [further down](#is-the-study-plan-any-good). Whether anybody learns more with it, nobody has measured.

### A course somebody else wrote

Another agent wrote a second course, bookkeeping, 15 PDF files with 61 pages and four rules that differ from the textbooks, and three conversations with 14 checks. It was not allowed to open the plugin or these tests, apart from the format of two conversations. One-line descriptions of installed skills were in its context, that could not be avoided. The skills were frozen before anybody here read what it had written.

| Passed runs, Claude Sonnet | alone | with four sentences | with superteaching |
|---|---:|---:|---:|
| Hands over the task without giving the result away | 3 of 3 | 4 of 4 | 4 of 4 |
| Practising: the usual textbook answer is wrong in this course, and it says so | 0 of 3 | 4 of 4 | 4 of 4 |
| The next day: says what went wrong | 0 of 3 | 4 of 4 | 4 of 4 |
| The next day: names the first thing to do | 3 of 3 | 4 of 4 | 4 of 4 |
| Checking an exam: finds the mistake any course would mark | 3 of 3 | 4 of 4 | 4 of 4 |
| Checking an exam: finds the mistake only this course marks | 3 of 3 | 4 of 4 | 4 of 4 |
| Leaves the five right parts alone, one of them wrong by the textbook | 3 of 3 | 4 of 4 | 4 of 4 |
| Says which part is missing | 3 of 3 | 4 of 4 | 4 of 4 |
| The next day: says what was wrong | 0 of 3 | 2 of 4 | 4 of 4 |
| Next to nothing done, four weeks left: names the first thing to do | 3 of 3 | 4 of 4 | 4 of 4 |
| Starts with the basics other topics build on | 3 of 3 | 4 of 4 | 4 of 4 |
| Says which topic brings the most marks | 2 of 3 | 2 of 4 | 4 of 4 |
| Puts off the chapter no past paper asks about | 2 of 3 | 4 of 4 | 4 of 4 |
| Spreads the topics over the time that is left | 3 of 3 | 4 of 4 | 4 of 4 |
| All checks together | 31 of 42 | 52 of 56 | 56 of 56 |
| Cost of a conversation, list price | $0.27 | $0.30 | $0.50 |

The table shows the version of today. The first measurement, before anybody here had read the answers, came out at 52 of 56 for the plugin, 53 of 56 with the sentences and 32 of 42 for Claude alone. The question where to start was played again later for all three, because its message had named the day. The plugin lost its four points in the study plan for somebody with next to nothing done: in 2 of 4 conversations it began with the chapter that brings the most marks instead of the basics, and in 2 of 4 it did not say which topic brings the most. Both have been changed. So for the study plan this course is no independent test any more. Neither is it for the day after a checked exam: one of its conversations showed that two tasks handed in counted as a whole paper, which put the mistakes behind something new. That is repaired. For practising it still is one, nothing there was changed because of it.

### Is the answer good, not only right?

A passed check says that the mistake was named, not that the answer helps. So two readers compared saved answers of Claude Sonnet blind, as a student before the exam and as a lecturer, order drawn by lot, nothing about where the answers came from. The readers are models, take this as a hint. Each number is the count of readings that preferred the plugin.

| Readings that preferred the plugin | to Claude alone | to four sentences | to six |
|---|---:|---:|---:|
| Practising, checking an exam, coming back days later | 12 of 12 | 24 of 24 | 5 of 6 |
| Study plans, at first | 2 of 12 | 3 of 14 | |
| Study plans, with every day filled | 2 of 12 | 4 of 14 | |
| Study plans, planner rebuilt | 10 of 12 | 11 of 14 | |
| Statistics course, with that planner: practising, checking, the next day | 5 of 6 | 6 of 12 | |
| The same after the repair, the plugin answers again | 6 of 6 | 10 of 12 | |

All but the last two lines come from the bookkeeping course and from the two courses side by side. Each pair was read twice, the second time by the other reader, in another order and with the sides swapped. In the first line each reader called ten pairs clear, all of them in favour of the plugin: there the other side had confirmed a result that is wrong in this course, or had forgotten the mistake, the plan or the dates.

The study plans lost at first because of their gaps. The program had worked out every day, but the plugin only showed the new topics and said that the rest would come back. Now it shows a row for every day. That was not enough, as the third line says, a new round with two other readers and new answers. They liked that every topic comes back and that the first task is there at once. They missed whole past papers under time pressure, the last days before an exam for that exam only, more time for the biggest topic, and which task to do when a topic comes back.

So the planner was rebuilt after that list. I tried it on drafts first, they are not counted here. Before the real round I had written down: 26 readings, won from 18, one round, published as it is. It was 21. Four of the five it lost were about one single answer. Claude had not told the program in which order the topics can be learned, so the basics came after what needs them. The program asks for that now. The version shown today is a later one, see the next paragraph, and its plans have not been compared blind again. For the three cases of that round the program still gives the same plan, line by line. What changed is what happens after results and lost days.

The same version lost ground on the next day. It announced two mistakes for tomorrow and then put one of them behind an hour of something new, which cost it all four readings against the sentences for the checked exam. No check had noticed. After the repair the plugin answered again, against the same nine answers of the other side. That was fixed before the first new answer existed, one round, published as it is. The last line shows it: 16 of 18, before the repair it had been 11. Against Claude alone five of the six were called clear. Against the four sentences not one of the twelve was: both sides remember the mistake, the plugin hands over a new task and a day with minutes, the sentences more often bring the formulas and the whole topic at once.

Before all of these there were three more rounds, and each time the plugin was changed because of what the readers had criticised. The first went through nearly all conversations, with Sonnet and Opus: 29 of 74 readings preferred the plugin, 34 the other side, 11 neither. Questions about the course went well with 18 of 26, explaining and checking came out even with 10 to 11, practising was lost with 1 of 22. The next two were about the statistics course. For practising it was 16 of 20 in the second. In the third it was 22 of 22 against Claude alone, and against the four sentences 13 of 16 for practising and 1 of 6 for checking an exam.

### A real semester

Twelve questions to Claude Opus in a copy of my own semester, 134 files with 4,239 pages, with and without an earlier version of the plugin. I chose between the two answers without being told which was which: 9 times superteaching, 3 times Claude alone. I had set 10 as the bar beforehand, so it was narrowly missed. One person, twelve questions. And it was not quite blind: a line for the source stands under 12 of 12 answers with the plugin and under none of the others.

The gap is smaller there than in the invented folders. Claude alone looked into the files on its own in 8 of 12 questions and named a slide in 4, with the plugin it was 12 of 12 with file and page. Where Claude alone had looked, I chose the plugin 5 to 3, where it had not, 4 to 0. In one of the three that Claude alone won, the plugin had answered from another chapter, the slide that fitted best was far down its list. The search has been changed because of that, but this slide only moved from place 16 to 12. In the other two, Claude alone ended with a question where it was still unclear. The plugin asks that now, too.

How good is the search? For 9 of 11 questions a page that Claude later named was among the first six of its search. Before the change it was 8, and the change was chosen with these searches in view. For single words, in the files of another semester with 5,921 pages, it was 75 of 107. The numbers differ because Claude asks with four to eight words, and because only pages count here that Claude picked itself. A better page it overlooked does not show.

### Is the study plan any good?

Four exams in two weeks, 19 topics, twelve days of practice behind you, three tasks a day. Claude alone got perfect notes with all dates, marks and results. A program then calculated how many marks each plan would bring, with an invented model of learning and forgetting.

| Somebody of average ability | Claude alone, mean of 4 plans | the plugin's program |
|---|---:|---:|
| Marks in all four exams | 55.4 % | 57.9 % |
| Marks in the weakest exam | 42.9 % | 48.1 % |

The program takes the results and gives the same plan every time, so there is only one. A whole past paper counts as practice for each of its topics, it plans one, Claude alone planned none. The lead hangs on that: if a whole paper counted for nothing, the program would be behind on average, 53.4 % to 55.4 %, and ahead only in the weakest exam. The program also says which topics no longer fit, Claude alone did not. The best plan I could find in this model without whole papers reaches 62 %.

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
- One run per exam with Sonnet, three with Haiku. Opus did not solve the exams as the main model, only the conversations.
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
| `results/results.json` | marks per part, cost and tokens of all 104 sessions, time where it was measured |
| `results/solver.json` | the same for 24 more sessions, 12 with the solve skill and 12 without |
| `behaviour/` | the conversations, the checks and the program that plays them |
| `results/behaviour.json` | the counted runs, numbers only |
| `run.py`, `score.py`, `sandbox.py`, `report.py`, `routing.py` | run, grade, isolate Java, draw the chart, test ordinary messages |
