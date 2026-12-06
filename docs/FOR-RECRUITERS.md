# Oknos in two minutes

**One person, directing coding agents, built and runs a local-first language-learning app:** 215 commits in three weeks, 607 tests, two releases, a live demo, and an agent that coaches the learner through files. This page is for someone deciding quickly. Every number below can be checked in the repository, and the links say where.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/hero-dark.webp">
  <img src="img/hero-light.webp" alt="The Oknos home screen: a deep blue Today panel with the new words waiting, each with its picture, beside the current lesson; over it a practice card that asks which picture shows a Greek word, and a painted scene with sentences to mark true or false." width="100%">
</picture>

## What it is

- **A Greek learning app** for people in Greece who need a language certificate: the A2 + history exam for long-term residence, or Ελληνομάθεια B1. A 26-lesson open book, practice with spaced reviews, the exams' task formats, level tests and timed mocks.
- **Local-first.** It runs on the learner's own computer: no accounts, no telemetry, no cloud holding their data.
- **Run by the learner's own agent.** Claude Code, Codex, GitHub Copilot, OpenCode or Antigravity installs it and acts as a coach: it marks writing against the exam's criteria, writes exercises from the learner's mistakes, and prepares tomorrow's session overnight. The daily study needs no agent at all.
- **Open:** MIT for the code, CC BY-SA 4.0 for the content, public on [GitHub](https://github.com/soulipaco/oknos), with a [live demo](https://oknos-demo.onrender.com).

## At a glance

| | |
|---|---|
| **Timeline** | First commit on 2026-11-15; release 0.5.0 on 2026-12-03, 0.6.0 on 2026-12-05 ([CHANGELOG](../CHANGELOG.md)) |
| **Code** | A Python app of about 18,800 lines in 50 modules (FastAPI, SQLite), a front end of about 7,800 lines of plain JavaScript and CSS with no framework and no build step, 3 runtime dependencies |
| **Quality** | 607 tests, including a scripted two weeks of use; CI on Ubuntu and Windows; a guard that fails if git ever tracks a learner's data, private content or a local path |
| **Content** | 38 chapters in two open books, 2,780 words with meanings, 1,251 pictures, 10,561 recorded voice clips, 26 podcast episodes, 9 level-test forms |
| **Agents** | One instruction file and 15 skills; five agent CLIs behind one fence; each run's cost measured |
| **Shipping** | Semantic versioning with a changelog, a Docker image for amd64 and arm64, a public demo rebuilt on every push |

The counts come from the repository itself ([`scripts/make_brand.py`](../scripts/make_brand.py) counts most of them when it draws the diagrams).

## How it was made: one person directing agents

- **The maintainer** decided what to build and wrote it down first ([`docs/DESIGN.md`](DESIGN.md), [`docs/SPEC.md`](SPEC.md), a phased plan in [`docs/prompts/`](prompts/)). They reviewed by looking, listening and using the app every day, and said yes or no to every release and push.
- **Claude Code** wrote the code, the tests, the docs and both books. **Codex** drew the pictures. **Google's** speech services voiced what ships. Who made what, in detail: [BUILT-WITH-AGENTS.md](BUILT-WITH-AGENTS.md).
- **Parallel work.** One coordinating session started side sessions, each in its own git worktree or on its own files; their work landed on `main` by fast-forward only, after the guard, the tests and the content checks.
- **Review pipelines, not single drafts.** A smaller model drafts and a stronger one reviews against a written checklist. Across the 26-chapter book that review made 170 Greek fixes and 191 teaching fixes. Each level test was also solved blind by the reviewer, and every picture was looked at before it was taken in.

## Results you can measure

- **Agent cost cut by measurement.** Every run is logged with its turns, tokens and dollars. The log showed that most of a nightly coach run's turns went on routine steps, so the app took those over and the model was chosen by a blind review of three (Opus 5, Sonnet 5.5, Haiku 5.5). One daily prep went from **$11.88, 81 turns and 31 minutes** (the average of five real runs on Opus 5) to **$0.70, 10 turns and 1.7 minutes** (one run on Sonnet 5.5, on a frozen copy of the same record). Both are API-equivalent dollars. Opus 5.5 was not measured. The analysis: [AGENT-PLANS.md](AGENT-PLANS.md).
- **Five agent CLIs, one fence.** Each run may write only in the learner's folder, has no shell and cannot read the keys file. Each agent's way of holding that was probed before it was trusted ([DEVELOPING.md](DEVELOPING.md)).
- **Security found while building.** Adding a keys page exposed a DNS-rebinding path to the local app; the app now answers only to its own host names ([CHANGELOG](../CHANGELOG.md), 0.6.0).
- **Coverage enforced by a check.** Every Greek word the open content shows has a meaning; `oknos validate` fails otherwise.

## What it shows

- **Product work:** from a written spec to two releases for a real user, with design decisions recorded and argued. An example is the exam screen's redesign, with its evidence: [design/EXAM-AND-LEVEL-TESTS.md](design/EXAM-AND-LEVEL-TESTS.md).
- **Agent engineering:**
  - a harness any agent can read ([`AGENTS.md`](../AGENTS.md), skills in plain Markdown);
  - a file contract between the agent and the app;
  - five CLIs run headless and sandboxed;
  - cost measured per run.
- **Evaluation:** model choice by blind review, draft-and-review content pipelines, honest uncertainty (readiness shown as a range, "not enough evidence" instead of a guess).
- **The basics done properly:** tests, CI on two systems, releases, Docker, a public demo, privacy by design.

## What it is not

- **Not checked by a Greek teacher.** The books, the word meanings and the level tests were drafted and reviewed by AI models. A second model reviewed them and the maintainer reads the chapters as they come, but no person has checked them line by line, and the README says so.
- **Early.** Version 0.6.0. Used every day by one learner, the maintainer, on Windows; the macOS and Linux installs are untested, and there has been no study with other learners yet.
- **A first measure.** The cost cut rests on one run per model after the change; the next real runs are the check.

## Where to look next

- [The README](../README.md): the app, for learners and developers.
- [BUILT-WITH-AGENTS.md](BUILT-WITH-AGENTS.md): who made what, the harness, the review numbers.
- [AGENT-PLANS.md](AGENT-PLANS.md): what each agent's plan can do, and how the cost was cut.
- [The live demo](https://oknos-demo.onrender.com): the whole app with a demo learner. The free server can take a minute to wake.
- The maintainer: [soulipaco on GitHub](https://github.com/soulipaco).
