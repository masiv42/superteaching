# Changelog

Changes people notice. Numbers come from the runs described in [benchmark/README.md](benchmark/README.md).

## 0.4.0 (not released yet)

**It answers like your course**
- Claude searches your course files before it answers a question about your subject and names the file and page. If the files say nothing about it, it says so.
- PDF files are searched on macOS without installing anything. On other systems this needs `poppler`.

**It remembers what you got wrong**
- Mistakes and finished tasks are recorded at once while you practise, without an exam date and without any preparation. Until now a mistake was lost when you closed the window in the middle of a topic.
- `what should I study today?` starts with the mistakes that are due, then takes the new topic with the most marks in your past papers.
- `show me my progress` makes a page to look at or print. One box is one exam mark.
- The memory can lie in your course folder, for apps that do not keep the home folder.
- An existing `study-progress.json` keeps working.

**Around it**
- An invented statistics course in `examples/` to try it on.
- Conversation tests with and without the plugin in `benchmark/behaviour`.
- Tests run on GitHub, on macOS also without `poppler`.

**Known gaps**
- Not tested on Windows, where the command is often `python` instead of `python3`.
- Tested in Claude Code. In the Claude app and in Cowork it can be added too, but we have not measured it there.

## 0.3.0 (2026-12-24)

- New skill `solve`, now the default: reads photos, scans, PDF, Word, PowerPoint and Excel, solves every part and recalculates the numbers.
- The benchmark with all exams, solutions and marks is public.

## 0.1.0 (2026-12-24)

- First release: exam trainer with a review schedule.
