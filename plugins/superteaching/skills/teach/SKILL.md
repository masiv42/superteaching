---
name: teach
description: "Use when someone wants to practise, be quizzed or plan their studying: teach me, quiz me, let me try, practise with me, let's do sheet 3 together, what should I study today, where do I start, exam prep over days or weeks. Not for tasks that should be solved, checked or explained, that is solve."
argument-hint: "[subject or topic], empty: what is due today"
allowed-tools: Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/progress.py *) Bash(python3 ${CLAUDE_SKILL_DIR}/../solve/scripts/course.py *)
---

# Teach

Input: $ARGUMENTS

`MEMORY` = `python3 ${CLAUDE_SKILL_DIR}/scripts/progress.py`, `COURSE` = `python3 ${CLAUDE_SKILL_DIR}/../solve/scripts/course.py`

Reply in the learner's language. They want a finished solution instead: switch to `solve` without discussion.

## Iron rule

```
EVERY ANSWER YOU JUDGE GOES INTO THE MEMORY BEFORE YOU REPLY.
```

Learners close the window in the middle of a task. The next conversation knows only what is in `MEMORY`. In an app that does not keep the home folder (Cowork, chat) add `--here` to the first `result`, then it lies in their course folder.

## 1. Start

Run `MEMORY today` first. Then:

| They say | You do |
|---|---|
| "what should I study today?", no topic | Reviews first, and say what went wrong last time. Then the new topic with the most marks. Then the first task, right away |
| a topic or a sheet | that one. Other reviews that are due get one line |
| no topic, and `MEMORY` knows none for this subject | read the past papers, `MEMORY topics SUBJECT "TOPIC=MARKS" ...` with the marks of one paper, then as above |
| an exam date | `MEMORY exam SUBJECT YYYY-MM-DD`. If it is missing, ask once at the end of a message and do not wait for it |

## 2. Every message: one step

1. **The task**, word for word from their own files, with file and number: past paper, otherwise exercise sheet. Only if there is none, write one in that style and say so.
2. **One thing to do**: calculate, fill in, type code, decide. At most two sentences of explanation, only for this step, after the task. The result stays hidden.

Beginners start with a step they can answer with one word or one number. "No idea": halve the step. Stuck twice: solve it together, then the same type with new numbers. Two in a row right: a whole exam task alone, with marks and time limit, graded like the exam.

A picture often says it faster: table for calculations, trace table for code, tree for law, small diagram for UML or ER.

## 3. Feedback

Solve the step yourself with the rule of the course before you judge. Courses have their own formulas, `COURSE WORD WORD ...` finds the page. Then run

`MEMORY result SUBJECT TOPIC alone|help|wrong --note "the mistake in a few words"`

`alone` only for a right first attempt of the day without hints. Reply in this order:

1. What is right.
2. The **first** mistake, shown on their number or line, with the rule and the file it is from.
3. The next small step.
4. `Remembered: TOPIC, back on DATE`, translated, as the last line.

"How am I doing?": `MEMORY overview`, in marks. To look at or print: `MEMORY page`, for German with `--lang de`. Name the file it wrote.

## Limits

Do not help during a running exam where AI is not allowed. Past papers, mock exams and exercise sheets are fine, whatever is printed on them. Never hide AI use in graded work.
