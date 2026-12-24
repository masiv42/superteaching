# superteaching

**I built a 17-agent team for Claude Code. Then I benchmarked it. It didn't beat plain Claude Sonnet.**

English · [Deutsch](README.de.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/benchmark-dark.svg">
  <img src="assets/benchmark-light.svg" alt="Bar chart: with Claude Sonnet all three setups reach 478.6 of 480 marks at $1.62, $2.95 and $6.75. With Claude Haiku the marks are 445.0, 440.7 and 469.6." width="760">
</picture>

The test: eight self-made university exams, given as phone photos, bad scans and PDFs, with one instruction: "Löse komplett" (solve everything). Some corrections were handwritten on the wrong page, some data was missing or contradictory.

## What I learned

**1. More agents, same marks.** With Sonnet, all three setups scored 478.6 of 480. They even lost the same 1.4 marks on the same question. The system cost 1.8 times as much, and 4.2 times as much once every answer had to be solved a second time by an independent agent. In the cheaper setup the system's own routing started no agent at all. In all runs together, only 2 of the 17 agents ever started, almost always the one that solves everything again.

**2. It helped the smaller model.** Haiku went from 445 to 470 with the second solution and beat Haiku alone in all three runs. It cost 9 times as much, about the same as plain Sonnet, which scores higher. Without the second solution the system was no help: 441. The logs show no recorded corrections, so I can't say whether the second solution did it or just the instruction to work more thoroughly.

**3. The benchmark was harder to get right than the agents.** Early runs looked perfect because my settings let Opus advise Sonnet without my noticing. My first grading had bugs that cost one setup up to 67 of 480 marks, mostly because answers were saved in a folder I didn't check. Either one would have given me a wrong story.

If you run your own agent team: measure it against the plain model first, and check which models really took part.

## What it became: a solver without a team

So I turned it around: one skill, two scripts, no extra agents. Put photos, scans, PDFs, Word, PowerPoint or Excel files in a folder, open Claude Code there and write `solve this`.

- **It reads everything first.** A script straightens dark, crooked phone photos, reads all file types and lists every part with its points. It says when the points don't add up, when an appendix is missing, and where someone corrected a value by hand.
- **It checks before it says "done".** A second script compares the answer with that list and recalculates the key numbers.
- **It just answers.** Full solution by default. `Only the results`, `explain this`, `check my solution` and `edit the file` work too.

**Does it score higher? Again, not measurably.** On three new exams, written before the skill existed, Sonnet got 180 of 180 marks with and without it. Haiku got 177.6 with it and 176.8 without, which is noise. It costs about 1.5 times as much. What you get is the reading of all file types, the list of parts, and the check. [Details](benchmark/README.md#the-solve-skill)

In Claude Code 2.1.275 or later:

```
/plugin install superteaching --marketplace masiv42/superteaching
```

Older versions need two steps:

```
/plugin marketplace add masiv42/superteaching
/plugin install superteaching@superteaching
```

Straightening photos and reading text in images needs macOS with the Xcode command line tools, PDF needs `poppler`. Without them Claude looks at the original pages directly.

### Prefer to practise?

The exam trainer is a separate skill and only starts when you ask for it: `teach me break-even, I've never been to a lecture` or `what should I study today?`. It takes a real task from your past papers, explains only what the next step needs, and brings topics back until your exam date. Progress is kept in `~/study-progress.json`.

![Demo: a real study session on break-even analysis, shortened](assets/demo.gif)

Whether people learn more with it is not measured. If you try it, [tell me how it went](https://github.com/masiv42/superteaching/issues).

## Reproduce it

```bash
git clone https://github.com/masiv42/superteaching.git
cd superteaching
python3 benchmark/run.py
```

With Claude Code installed and logged in, this only prints the estimated cost. Add `--yes` to start. Exams, reference solutions, grader and the marks of the 104 counted sessions are in [benchmark/](benchmark/README.md).

## Limits

- The exams are self-made and the photos and handwriting are simulated. Real exams may turn out differently.
- One run per exam with Sonnet, three with Haiku. Differences of a few marks can be chance.
- Opus was not tested as the main model.
- Sonnet had almost no room to improve here. On harder tasks a team might still pay off.
- It does not help during a running exam where AI is not allowed, and it does not hide AI use. Answers can be wrong.

## The 17-agent system

It is in `claude/`, in German: 17 agents, 16 skills, a task ledger with a completion gate and blind second solutions. It adds rules to `~/.claude` that apply to every session, so read the [German page](README.de.md) before installing. For solving and studying, the plugin is enough.

Issues and pull requests are welcome in English or German. Most of the code and text here was written with Claude Code. Private project, not affiliated with Anthropic. [MIT License](LICENSE).
