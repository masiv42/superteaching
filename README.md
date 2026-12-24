# superteaching

> **Claude now solves every exam for you.**

Then it trains you to do it yourself. superteaching is an exam trainer for [Claude Code](https://claude.com/claude-code): it starts with a real task from your past papers and explains only what the next step needs.

English · [Deutsch](README.de.md)

![Demo: a real study session on break-even analysis, shortened](assets/demo.gif)

## Install

In Claude Code:

```
/plugin install superteaching --marketplace masiv42/superteaching
```

On versions older than 2.1.275, use two steps:

```
/plugin marketplace add masiv42/superteaching
/plugin install superteaching@superteaching
```

Then put your past papers, mock exams or exercise sheets in a folder, open Claude Code there and write:

- `teach me break-even, I've never been to a lecture`
- `quiz me on contract law`
- `what should I study today?`

It answers in the language you write in. No past papers? It writes tasks in exam style and says so.

## How it works

| Round | You get | Help |
|---|---|---|
| 1 Together | a real exam task, step by step | feedback after every step |
| 2 Half alone | the same type with new numbers | only when you are stuck |
| 3 Alone | a new task with marks and a time limit | graded after you submit |

- **One step per message**, with one table or diagram and one thing to do.
- **"No idea" is a valid answer.** The step gets smaller, not the explanation longer.
- **Reviews are scheduled up to your exam date.** A topic sticks after you got it right without help on three different days.
- **Your progress stays on your computer** in `~/study-progress.json`.

The method draws on research into retrieval practice, spacing and worked examples. The individual parts are studied. This exact combination and the review gaps are not.

## Does it work? Honest numbers

I tested the larger German system that this plugin grew out of on eight self-made exams given as photos and scans, 480 marks in total, with the prompt "solve everything" (December 2026):

| Marks out of 480 | Claude alone | with the system | with second solution and correction loop |
|---|---:|---:|---:|
| Claude Sonnet, 1 run | 478.6 | 478.6 | 478.6 |
| Claude Haiku, average of 3 runs | 445 | 441 | 470 |

So Claude Sonnet already solves such exams on its own, and the system did not make it better. The value here is the training, not the solving. Nobody has measured yet whether you learn more with it, and no real exams were tested. If you try it, [tell me how it went](https://github.com/masiv42/superteaching/issues).

## Limits

- Answers can be wrong. Check anything that matters.
- It does not help during a running exam where AI is not allowed, and it does not hide AI use.
- Handwriting and photos were only tested with simulated images.

## The full system (German)

The folder `claude/` contains the complete setup: 17 agents, 15 skills, a task ledger with a completion gate and blind second solutions. It installs rules into `~/.claude` that apply to every session, so read the [German README](README.de.md) first. For studying, the plugin is enough.

## Development

```bash
python3 plugins/superteaching/tests/test_progress.py
```

```bash
claude --plugin-dir plugins/superteaching
```

Issues and pull requests are welcome in English or German. If superteaching helped you prepare for an exam, a star helps other students find it.

This is a private project and not affiliated with Anthropic. [MIT License](LICENSE).
