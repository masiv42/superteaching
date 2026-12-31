# Changelog

Changes people notice. Numbers come from the runs described in [benchmark/README.md](benchmark/README.md).

## 0.4.1 (2026-12-31)

Only for Windows. On a Mac and on Linux nothing changes.

- Excel and PowerPoint files are read completely. Until now sheets and slides could be missing without a word. You no longer have to save them as PDF first.
- If two windows record a result at the same moment, both are kept. For this an empty file, `.study-progress.json.lock`, lies next to `study-progress.json`. A result is no longer lost either when another program is reading the file at that moment.
- Files in folders are named with `/`, so that Claude can use the name in its next command, and error messages keep their umlauts.
- Still only tested automatically there, nobody has worked with it on Windows yet. The other known gaps of 0.4.0 remain.

## 0.4.0 (2026-12-29)

**It answers like your course**
- Claude searches your course files before it answers a question about your subject and names the file and page. If the files say nothing about it, it says so.
- Outside auto mode Claude Code asks once for each skill, not for every command.
- It also comes in when many other plugins are installed. Claude Code then lists new skills only by name, so a short hint at the start of a session names them, only in folders with course files.
- PDF files are searched on macOS without installing anything. On other systems this needs `poppler`.
- `I don't get it` brings a new way in with an example of its own instead of a longer version of the same explanation, and asks where you are still stuck.
- `check my solution` says first which parts are right, and names the parts you left out, with their marks.
- Formulas in Word and PowerPoint files keep their fractions and powers.

**It remembers what you got wrong**
- Mistakes and finished tasks are recorded at once while you practise, without an exam date and without any preparation. Until now a mistake was lost when you closed the window in the middle of a topic.
- A solution you had checked goes into the same memory. The paper you handed in is not suggested as a dress rehearsal again.
- `what should I study today?` gives a plan for the day, in minutes. First the mistakes that are due, each with a task and the page of the rule, then new topics with pages and sheet, by marks in your past papers and by how near each exam is. A task you have already done is replaced by another one of the same kind.
- `make me a study plan` gives a plan for every day, also for several exams: what is new, what comes back with which task, whole past papers spread over the weeks, each followed by its mistakes, the newest as dress rehearsal, and what may be used in the exam. It is worked out again after every result and every day you miss.
- In the last days before an exam that would be failed, that exam comes first, if the others can still be passed.
- What counts most in its exam comes first, or, if you start from zero, what the other topics build on. A big topic gets two days, with enough time every topic with at least a tenth of the marks, and there are free days. Never been to a lecture? Then the plan also lists the rules of your course that other books do differently.
- What it tells you about a mistake holds: "back tomorrow" is on tomorrow's list, before something new that brings fewer marks. If a later result moves it, it says so.
- It says whether everything still fits and how many days you can still lose. When time is short it finishes topics instead of starting all of them, aims for 60 % of the marks in every exam first, and says what will still stick, what there is no time left for, and how many tasks a day would be enough.
- `give me a mock exam` takes a whole past paper you have not done, against the clock, and grades it like the exam.
- `show me my progress` makes a page to look at or print. One box is one exam mark.
- A result can be taken back, days off can be entered, and exam dates can be changed.
- The memory can be kept in your course folder, for apps that do not keep the home folder.
- An existing `study-progress.json` keeps working.

**Around it**
- An invented statistics course in `examples/` to try it on.
- Conversation tests in `benchmark/behaviour`: Claude alone, with four sentences in a file, and with the plugin. Three of the conversations and their course were written by another AI agent that was not allowed to open the plugin.
- The benchmark page has six sentences to copy, for those who don't want a plugin.
- Tests run on GitHub, on macOS also without `poppler`.

**Known gaps**
- When time is short, mistakes in small topics can drop out of the plan. It names them then.
- In the last two days before an exam it prefers a topic that can still stick to a bigger one that no longer can.
- When days are lost, a whole past paper can drop out of the plan. Its tasks are then used one by one, also if it had told you not to look at that paper before, and it doesn't say that the plan has changed there.
- In a plan for two exams a day can come out ten minutes over the time you have.
- The pages it names for a task that comes back do not always cover all of it, and when it prints only some parts of a task, a number from another part can be missing. Look into the file it names.
- It remembers mistakes and finished tasks, not the step you left open. Say that you want to go on where you stopped.
- If you begin a big topic with a single task out of turn, it takes that task for the first half and speaks of the second half the next day. Ask for the pages and tasks you haven't had yet.
- After lost days it may say nothing about the second subject. Ask for it.
- In the home folder the hint at the start stays silent. With very many skills installed, start Claude in the course folder.
- Photos are read with what macOS brings along, and not every version reads the same: on macOS 26 up to three letters of a task were missing in two of seven photographed or scanned test exams that macOS 27 reads completely. Claude is told to look at every photo itself and to compare.
- On Windows only an automatic test has run so far, nobody has worked with it there. The search, the memory and the hint at the start pass. Excel and PowerPoint files are read incompletely, sheets and slides can be missing without a word, as in 0.3.0. Save them as PDF first. If two windows record a result at the same moment, one of them can get lost. It needs Git for Windows and a `python3` that answers in Git Bash, older Python installers only bring `python`.
- Tested in Claude Code only. It may also work in the Claude app and in Cowork, but I haven't tried that.

## 0.3.0 (2026-12-24)

- New skill `solve`, now the default: reads photos, scans, PDF, Word, PowerPoint and Excel, solves every part and recalculates the numbers.
- The benchmark with all exams, solutions and marks is public.

## 0.1.0 (2026-12-24)

- First release: exam trainer with a review schedule.
