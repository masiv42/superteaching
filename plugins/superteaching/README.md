# superteaching

A study plugin for Claude. It answers the way **your course** does it, names the page, and remembers what you got wrong.

Install it in Claude Code with `/plugin install superteaching --marketplace masiv42/superteaching`. What you need for it, and a course to try it on, is on the [front page](https://github.com/masiv42/superteaching).

Then open Claude in the folder with your lecture notes, exercise sheets and past papers, and write as usual.

## Three things to try

**1. Ask something from the course**

> what's the variance of 5, 7, 8, 9 and 11?

Claude searches your course files first. If your lecturer divides by n, you get the result with n, and the file and page where it says so. If the files say nothing about it, Claude says that too.

**2. Send a sheet, a photo or your own solution**

> solve sheet-3.pdf

> check my solution, photo.jpg

It reads photos, scans, PDF, Word, PowerPoint and Excel, lists every part with its marks, solves all of them and recalculates the numbers. For your own solution it names the first mistake, not only the wrong result.

**3. Practise, and come back tomorrow**

> let's practise sheet 3

> what should I study today?

You get one task at a time from your own sheets and past papers. Your mistakes are written down. The next day Claude starts with them, each with a task and the page of the rule, and adds something new with its pages and sheet. `make me a study plan until 22 January` gives a plan for every day, with whole past papers, time for the mistakes in them and a dress rehearsal, `show me my progress` a page to look at or print.

## What it runs on your computer

Python scripts (3.9 or newer) that use only the standard library, readable in `skills/*/scripts`. They do not use the network and install no packages. The first time Claude Code asks whether it may use a skill, choose "Yes, and don't ask again". In auto mode it doesn't ask.

| Script | What it does |
|---|---|
| `course.py` | searches the course files in the folder you work in and below, writes nothing |
| `intake.py` | reads the files you name and writes text and images of the pages into a new folder |
| `check.py` | compares a written solution with the list of parts and recalculates numbers |
| `progress.py`, `schedule.py`, `page.py` | the study memory and the plan: `study-progress.json` in your home folder, in Cowork in your course folder, and beside it `study-progress.html` when you ask for the page, on Windows also an empty file `.study-progress.json.lock`, so that two windows do not overwrite each other's result |

At the start of a session a small shell script, `hooks/hint`, looks at the names of the files in the folder you work in and two levels below. If there are PDF, Word or PowerPoint files and it is not a code project, it tells Claude in a few sentences that these two skills exist. It reads no contents and writes nothing. Without it Claude overlooks a new plugin when many others are installed.

The Python scripts call programs that are already there: `pdftotext` and other poppler tools, `tesseract`, on macOS also `osascript`, `textutil`, `sips` and `swiftc`. With `swiftc` a small program for reading text in photos is built once from `vision.swift` and kept in `~/Library/Caches/superteaching`.

The study memory holds subjects, topics, results, dates, which task it was and short notes about your mistakes. Read it, change it or delete it whenever you like, on Windows together with the empty `.study-progress.json.lock` beside it. This plugin sends it nowhere. What you write to Claude is handled as in any other conversation with Claude.

## Limits

- Answers can be wrong. The page is named so that you can look it up.
- Scans without text cannot be searched. Claude names them and opens those that may fit.
- PDF search needs nothing extra on macOS, elsewhere it needs `poppler`. Reading text in photos works best on macOS. On Windows only an automatic test has run so far.
- It does not help during a running exam where AI is not allowed, and it does not hide the use of AI in graded work.

Questions and problems: [github.com/masiv42/superteaching/issues](https://github.com/masiv42/superteaching/issues). MIT License. Not affiliated with Anthropic.
