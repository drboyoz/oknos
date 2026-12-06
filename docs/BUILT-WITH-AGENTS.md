# How Oknos is built: with agents, in the open

Oknos is made and run by coding agents. Claude Code wrote the code, the tests, the docs and the books' text. Codex drew the pictures. Google's speech services voiced what the repo ships. A person, the maintainer, decided what to build, listened, looked and said yes or no. This page says who did what, how, and where the proof is in the repo. The [README](../README.md) is the short version.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/by-the-numbers-dark.svg">
  <img src="img/by-the-numbers-light.svg" alt="Oknos by the numbers: chapters in two open books, words with meanings, word pictures, scenes and film frames, shipped voice clips, agent skills, tests and commits, all counted from the repository.">
</picture>

The numbers are counted from the repository by `scripts/make_brand.py` when the diagrams are made (`uv run --no-sync python scripts/make_brand.py developer`), not typed by hand.

## Contents

1. [Two jobs for agents](#1-two-jobs-for-agents)
2. [The harness: one instruction file, 15 skills](#2-the-harness-one-instruction-file-15-skills)
3. [What a run costs, and how it was cut](#3-what-a-run-costs-and-how-it-was-cut)
4. [Who made what](#4-who-made-what)
5. [How the code is built: parallel sessions](#5-how-the-code-is-built-parallel-sessions)
6. [What the agents may not do](#6-what-the-agents-may-not-do)
7. [What is not checked by a person](#7-what-is-not-checked-by-a-person)

## 1. Two jobs for agents

An agent works on Oknos in two roles, and the repo is laid out for both:

- **Building it.** The maintainer develops the app with Claude Code. The app was built phase by phase from written prompts (`docs/prompts/`, from the spec to the podcasts), and every decision is in `docs/DESIGN.md` and `docs/SPEC.md`.
- **Running it for a learner.** A learner with no technical background clones the repo and tells their agent "set this up for me". From then on the agent installs, starts and updates the app, and acts as the learner's Greek coach. The app itself never needs an agent: the daily study session is the web app alone.

## 2. The harness: one instruction file, 15 skills

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/harness-dark.svg">
  <img src="img/harness-light.svg" alt="Claude Code, Codex, GitHub Copilot, OpenCode and Antigravity (experimental) read the same AGENTS.md and 15 skills. The agent reads the learner's report with oknos report --for a skill and writes packs, feedback and a plan into the learner folder, which oknos validate checks and the app takes in. A coach run starts from a tap or a schedule, after a yes, as claude -p, codex exec, copilot -p, opencode run or agy -p. A run writes only in learner/ and content/private/, has no shell and cannot read the keys file.">
</picture>

- **One instruction file for every harness.** [`AGENTS.md`](../AGENTS.md) is the canonical file; `CLAUDE.md` only imports it. It holds a short current state, the commands and the guardrails; the long account of what is built is in [`docs/STATE.md`](STATE.md), read only when needed, because every session and every run reads `AGENTS.md` again on every turn. Both are kept up to date as the work goes on, so a new session starts from the facts.
- **15 skills, one copy each.** The canonical copy of each skill is `.agents/skills/<name>/SKILL.md`, the folder Codex and other harnesses read. `.claude/skills/<name>/SKILL.md` only points to it for Claude Code, and `tests/test_skills.py` keeps the two in step. Each skill starts from what a learner would say ("coach", "mark my writing", "bu dersin podcast'ini yap"):

  | Skill | What it does |
  |---|---|
  | `setup` | installs uv, starts the app, checks it, makes the desktop shortcut |
  | `import-material` | turns a learner's own book or word list into a private pack |
  | `coach` | the check-in: reads the report, marks, reviews flags, writes 10–30 new items and a note |
  | `capture` | a lesson from class, or a photo of a letter, becomes practice, with personal data replaced |
  | `mark` | marks writing and speaking against the exam's criteria |
  | `tutor` | live conversation practice and role-play, also from a phone |
  | `plan` | a week-by-week plan to a real exam date, with an honest verdict |
  | `mock-exam` | a timed mock in the real format, then marks it |
  | `level-test` | another form of a level test of the book, checked twice and solved blind |
  | `official-papers` | the real past papers, downloaded after a yes, as private timed mocks checked against the official key |
  | `daily-prep` | tomorrow's practice, on a schedule |
  | `watch` | exam and course dates from the official pages |
  | `rebuild-imported` | raw OCR exercises of the learner's own book become checkable items |
  | `write-chapter` | the book's chapters: an outline, Sonnet drafts, an Opus review |
  | `podcast` | a podcast lesson: a script first, then checked, cast and voiced |

  The coaching skills share one rulebook, [`docs/COACHING.md`](COACHING.md).
- **The coach works only through files.** The agent never touches the database. It reads one JSON document, `uv run oknos report` (readiness per exam unit, coverage, the plan's progress, chapters read, recent mistakes); a run gets `oknos report --for <skill>`, only the sections that skill reads. It writes files into the learner's folder: item packs, `feedback/<id>.json`, `coach/plan.json`, a note for the home screen. `uv run oknos validate learner` checks them, including a lint for the Greek, and the app takes them in. So any harness that can read and write files can coach, and a learner's history is never at the mercy of an agent's mistake.
- **Runs from the app, and on a schedule.** The Coach screen (`?coach`) lists what the agent can do for the learner (a check-in, marking, tomorrow's practice, a plan, a mock exam, a podcast script) and starts one on a tap, after a sheet that says its time and cost; the server starts it as its own process, one run at a time, and shows the agent's current step and, at the end, its summary. With the learner's yes, `uv run oknos schedule add` sets up `daily-prep` (every evening) and `watch` (once a week) in the computer's own scheduler: Windows Task Scheduler, cron, or launchd (the last two written but untested). Every run is logged, and a failed one shows on the home screen.
- **Five agents behind one fence.** A run is headless: `claude -p`, `codex exec`, `copilot -p`, `opencode run` or `agy -p`, the one the learner chose in Settings → Agents (Claude Code when none is chosen). Whatever the agent, a run writes only in the learner folder and `content/private/`, has no shell (the app runs every `oknos` step around it), cannot read the keys file, and reaches the web only for the skills that read it. Each agent holds that its own way:
  - **Claude Code:** a fixed list of tools (`Read, Grep, Glob, Write, Edit`, plus the web for the skills that read it), writes allowed only in those two folders, no MCP servers.
  - **Codex:** its own sandbox, writable only in the learner folder (and `content/private/`).
  - **GitHub Copilot:** allow and deny rules, with a cap of 300 AI credits a run; its result card shows the credits spent.
  - **OpenCode:** deny-first rules for that call only (`--standalone`, as the shared background server ignored a call's rules in a probe), API keys kept out of its environment, and a `git status` check after the run.
  - **Antigravity**, experimental: its own modes did not keep a headless run in its folder when probed, so a run is fenced by deny rules and the app compares `git status` before and after and fails the run if anything else changed. It cannot stop a new file outside the repository, and the screen says so.

  How each was probed is in [`docs/DEVELOPING.md`](DEVELOPING.md) (Antigravity, GitHub Copilot, OpenCode).
- **The chat and the voice chat.** A panel beside every screen lets the learner talk to their own agent; each message carries what is on screen, the agent only reads, and what it can do it offers as buttons the learner taps. The voice chat is a spoken conversation through Codex's realtime voice (`codex app-server`), which Codex marks experimental; it is off until the learner's yes, because their voice goes to OpenAI.

## 3. What a run costs, and how it was cut

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/run-steps-dark.svg">
  <img src="img/run-steps-light.svg" alt="A coach run in three columns. The app, before: oknos report for the skill, what is due today, transcribe recordings. The agent: write the exercises, mark the writing, write a podcast script. The app, after: oknos validate, one round of fixes, reload, voice and podcast. Below, a daily prep measured: before, Opus 5 doing every step, $11.88, 81 turns and 31 minutes (average of 5 real runs); Opus 5 with the app's steps, $2.59, 16 turns, 9 minutes; Sonnet 5.5, the default now, $0.70, 10 turns, 1.7 minutes (one run each on a frozen copy). API-equivalent dollars. Opus 5, not 5.5: an older command-line Claude Code ran it.">
</picture>

- **Everything is counted.** Every agent run and every chat turn adds one line to `learner/usage.jsonl` (`src/oknos/usage.py`): when, what, the agent and model, seconds, turns, tokens (in, out, cache read, cache write), and dollars with what they are: `api` for Claude Code's own `total_cost_usd` (what the tokens would cost at API prices; a Pro or Max plan bills none of it per token), `estimate` for Codex, `credits` for Copilot, `quota` for Antigravity's weekly meter. Settings → This computer and `uv run oknos usage` show it by week, by kind of work and by model.
- **The first count** (2026-12-06, the maintainer's machine, all on Claude Code with Opus 5, not Opus 5.5: the command-line Claude Code there was 2.1.233, too old for 5.5, so its default and its `opus` alias both ran Opus 5; it was updated on 2026-12-07, and Oknos now asks for Opus 5.5 by its full name): 18 runs since 2026-11-20, about $143 API-equivalent. A daily prep averaged **$11.88, 81 turns and 31 minutes**. What it wrote was small (about 85k output tokens); the cost was the context read again on every turn, which started at about 57k tokens and averaged about 168k. **62% of the turns and 47% of the cost were steps the app could do.**
- **The cut** (`src/oknos/runsteps.py`, `src/oknos/watchgate.py`). Before a run the app writes `oknos report --for <skill>`, decides from the record which parts of a daily prep are due (exercises and how many, marking, the personal and chapter episodes), tells the agent to skip the rest, and starts no agent when nothing is due. After it, the app validates (and checks a new podcast script), gives the agent one round of fixes in the same conversation, then reloads, builds the voice and renders the episode. Runs get a smaller start: only the tools they use, no MCP servers, `--effort medium`, and an `AGENTS.md` whose long state moved to `docs/STATE.md`. A scheduled exam-dates check fetches the official pages first and starts its agent only when one changed (or every five weeks). Each change has a switch back in Settings → Agents.
- **The model, chosen by a blind review.** The same daily prep, with the changes, on three copies of the same day's record: Opus 5 took 9 minutes and $2.59, Sonnet 5.5 1.7 minutes and $0.70, Haiku 5.5 2.4 minutes and $0.03. Opus reviewed the three sets blind against the coaching rules: Sonnet's had about 5 errors per 10 items, Opus 5's about 9 (long explanations with confident wrong claims), Haiku's about 11, with wrong answer keys and one wrong rule taught. So runs use Sonnet 5.5 by default, asked for by full name, and Haiku 5.5 only copies exam dates. Opus 5.5 was not in the comparison: on the same tokens it would cost about 57% of Opus 5 (an estimate), and whether it would rank above Sonnet 5.5 is not measured.
- **What is not shown yet.** These are one run per model on a frozen copy. The next scheduled runs' lines in `oknos usage` are the check on the cost, and the learner's ⚑ reports on the coach's items over the next two weeks are the check on the quality. The full account, with what each vendor's free plan can do: [`docs/AGENT-PLANS.md`](AGENT-PLANS.md).

## 4. Who made what

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/who-made-what-dark.svg">
  <img src="img/who-made-what-light.svg" alt="Six pipelines. The book: Sonnet drafts, Opus reviews, oknos validate. Word pictures: Claude writes prompts, an image model through Codex draws, Claude reviews each. Scenes and films: storyboards and reference sheets, the image model, review and redraw. Voice: the open Greek text, Google Chirp 3 HD and Gemini, oknos guard. Film ambience: seeded noise and sine waves, film_ambience.py, ffmpeg. Podcasts: the podcast skill writes a script, oknos podcast check, voiced by Chirp 3 HD and Gemini for the shipped episodes.">
</picture>

| Tool | What it did here |
|---|---|
| **Claude Code** (Opus) | Wrote the app (Python, FastAPI, SQLite, a no-build front end), the tests, the docs and the skills. Coordinates the work across sessions. Wrote the golden chapters and reviewed every other chapter. Reviews every picture. Writes the podcast scripts. Nearly every commit in this repo was made with it (210 of the first 215). |
| **Claude Code subagents** (Sonnet) | Drafted the book chapters from an approved outline, 3–5 at a time. Wrote the meanings of the book's 2,780 words, and the glossary of the words the open content shows. |
| **Codex** (its image model) | Drew the word pictures, the story's scenes and the films' frames. Claude Code starts it headless with a short brief. |
| **Google Cloud Text-to-Speech** (Chirp 3 HD) | Voiced every Greek text of the open content: the clips in `content/open-voice/`, so a fresh clone sounds right with no key. Voices the book's shipped podcast episodes (`content/open-podcasts/`). |
| **Gemini TTS** | Voiced the films' published narration (`docs/brand/animations/voice/`), and takes over podcast lines as its daily quota allows. |
| **Plain code, no model** | The film player (`film.js`), the films' background sound (`scripts/film_ambience.py`), the brand and these diagrams (`scripts/make_brand.py`), the screenshots (`scripts/readme_images.py`). |

### The design

The look of release 0.5.0, "Defter" (the notebook), was made by Claude Code in a side session: an audit of every screen, three directions drawn as working mock-ups, and the maintainer's choice of one, with two borrowings from the others. It is code, not pictures: tokens for type, space, radius and colour at the top of `web/style.css`, one small set of components, and Noto Serif for headings, shipped with the app (`web/fonts/noto-serif.woff2`, SIL Open Font Licence). The rules are in [`docs/brand/README.md`](brand/README.md), "The design system".

### The books

- **The procedure** is the `write-chapter` skill ([`.agents/skills/write-chapter/SKILL.md`](../.agents/skills/write-chapter/SKILL.md)) and [`docs/LESSONS.md`](LESSONS.md): an approved outline, a few golden chapters written by Opus as the model to follow, Sonnet subagents drafting one stage each, then an independent Opus review against a written checklist (Greek, teaching, the section order, validation) with a review note per chapter.
- **The Oknos book**, 26 chapters (`content/open/oknos-book/`), is the default course. Lessons 1 and 2 were written by Opus, the rest drafted by Sonnet. The review made 170 Greek fixes and 191 teaching fixes in all, about 7 of each per chapter. In the pilot batch a Sonnet draft took about 150–190k tokens and an Opus review about 140–165k. The errors the review caught were in rules and descriptions (final -ν, the vocative, how phone numbers are read, a word's stress) more than in spelling, which is why the review step stays.
- **Made original.** The Oknos book was first written privately to follow a commercial textbook's syllabus. Before it was opened under CC BY-SA 4.0, its text was checked against every source of that textbook we had (its text layer, its OCR extractions and its tests): 46 of 10,522 six-word runs matched (0.44%), all pronoun and article lists, counting and stock phrases. Opus then reviewed all 26 chapters against the textbook's lesson text; about 25 passages close in structure or reusing its examples were rewritten, and every new name and place was checked. The book's own review notes stay private, with the rest of that textbook's material.
- **The open course's book**, 12 chapters with a story running through it (`content/open/open-book/`), was written the same way and is original throughout. Its review notes are in [`content/open/open-book/lessons/review/`](../content/open/open-book/lessons/review/): 14 Greek fixes and 26 teaching fixes in all.
- **Word meanings.** The book's 2,780 words have meanings written new from the Greek by Sonnet, never copied from a list's glosses; 25 doubtful ones are marked `needs_review`.

### The pictures

- **The brief** is [`docs/brand/IMAGES.md`](brand/IMAGES.md): flat illustration, the app's palette, no text or letters anywhere (image models garble Greek), no real people. Each prompt is a fixed template with the subject filled in.
- **The loop.** Claude Code writes a batch of about 24 requests, then starts Codex headless (`codex exec --cd <repo> --sandbox workspace-write "Follow the task in <brief>"`) in the background. Codex draws one picture per request and records the prompt it used. Claude Code looks at every picture against the brief and accepts or rejects it with a reason; the maintainer can overrule. About 1 in 20 was rejected and asked for again. A word that failed twice got a prompt saying what it must not look like, with two variants to choose from. `scripts/pictures.py` takes the accepted ones in as 512×512 WebP, about 15 KB each.
- **What it costs.** A batch of 24 takes about 30 minutes. One five-hour Codex limit on a ChatGPT Plus plan covered about 100 pictures.
- **The story's people** have a fixed look written in [`docs/brand/CHARACTERS.md`](brand/CHARACTERS.md) and a reference sheet in `docs/brand/characters/`, attached to every scene prompt so Zeynep looks like Zeynep in every chapter.

### The films

Three short painted films about the app's name: two from Pausanias and one new (the app shows two; one is archived). They are **motion comics**: illustrations with a slow camera move, cross-fades and captions in simple modern Greek with a Turkish or English line ([`docs/brand/animations/`](brand/animations/README.md)). The frames were drawn through Codex from written storyboards with the cast's reference sheets attached, and reviewed one by one; 8 of 28 were drawn again (a rope that changed colour, a donkey eating grass instead of rope). The player is `film.js`: no libraries, no build.

The background sound is **made from numbers**. `scripts/film_ambience.py` builds the wind, the cicadas and the goat bells from seeded noise and sine waves, with only the standard library and ffmpeg, so the same command always makes the same files. Nothing is recorded or downloaded.

### The voices

- **What ships** has to be publishable. The open content's clips are Google Chirp 3 HD (Kore, Orus), and the films' narration is Gemini TTS. `oknos guard` reads each audio manifest and fails if a tracked clip was made by a service whose terms do not allow passing it on.
- **What the maintainer hears** at home is chosen by ear: ElevenLabs v4 for their own clips and podcasts (Azure before). Its audio stays on their computer.
- **Chosen by listening.** Several listening tests settled this ([`docs/VOICE.md`](VOICE.md), [`docs/PODCASTS.md`](PODCASTS.md)): ten sentences in eight voices ranked by ear; seven setups scored on podcast excerpts, which Gemini won; then three takes of the same lesson, labelled, where ElevenLabs v4 won.
- **A learner's own voice** uses their own key (Azure, Google, Gemini, ElevenLabs or OpenAI). The service is sent the Greek content text only, never anything about the learner.

### The podcasts

An episode is a script first (`script.json`: parts, lines in Greek, Turkish or English, speakers, speed, pauses, gaps to repeat). The agent writes it with the `podcast` skill from the chapter. `uv run oknos podcast check` checks it and prints the characters a render will spend. `render` casts each person a voice of their own (`src/oknos/casting.py`), voices the lines a service can act together as one dialogue, and joins it all with ffmpeg into one mp3 for the app's Podcast page. A learner's episodes are made with their own keys and stay in `learner/`. The book's 26 chapter episodes also ship with the repo (`content/open-podcasts/`), voiced by Google only, so a fresh clone can listen with no key.

## 5. How the code is built: parallel sessions

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/how-it-is-built-dark.svg">
  <img src="img/how-it-is-built-light.svg" alt="One coordinating Claude Code session starts side sessions, each in its own git worktree and branch. Their work passes the checks (oknos guard, pytest, oknos validate), then main moves forward by fast-forward only. A push happens only when the maintainer asks, and CI runs on Ubuntu and Windows.">
</picture>

- **One coordinating session, many side sessions.** The maintainer talks to one Claude Code session, often from a phone. It splits the work into side sessions (the book's voice, a batch of pictures, the podcasts, this page), each in its own git worktree on its own branch, and keeps a shared notes folder outside the repo for hand-overs. Two sessions that write code never touch the same files at the same time.
- **Short branches, fast-forward only.** A side session commits on its branch and rebases onto `main`; the coordinating session fast-forwards `main` and deletes the branch. Nothing is pushed until the maintainer asks.
- **The checks.** `uv run oknos guard` fails if git tracks anything under `learner/` or `content/private/`, a local user path, or audio a service does not let us publish. `uv run pytest` runs the tests, including a scripted two weeks of use, with nothing from a real learner or a signed-in agent. `uv run oknos validate content/open` checks every pack and chapter: the schema, the Greek lint, exam tags, and lists any Greek word on screen that has no meaning. The pre-push hook in `.githooks/` runs the guard, and CI ([`.github/workflows/ci.yml`](../.github/workflows/ci.yml)) runs all three on Ubuntu and Windows.
- **Releases.** Changes land on `main` as they always did; a release names a point on it. The first is 0.5.0 (2026-12-03): the version in `pyproject.toml`, `CHANGELOG.md` in Keep a Changelog style, a tag and a GitHub Release, published only with the maintainer's yes ([`docs/DEVELOPING.md`](DEVELOPING.md#making-a-release)).
- **The agent's memory is the repo.** `AGENTS.md` is updated as the work lands (the current state, the numbers, the known limits), so the next session, in any harness, starts from what is true now.

## 6. What the agents may not do

These are rules in `AGENTS.md`, and the code holds most of them:

- **Write the database.** The coach writes files; the app decides what to take in.
- **Send learner data anywhere.** No accounts, no telemetry, no cloud that holds learner data. A voice service gets the Greek text to read and nothing else.
- **Publish the app.** It listens on `127.0.0.1` only. A learner's own devices can reach it through their private network (Tailscale Serve), never a public tunnel; `oknos start` only reads that setting, never changes it.
- **Commit private material.** The guard stops it, in the tests, the pre-push hook and CI.
- **Push, or set up a schedule, without a yes.** Scheduled runs wait for the learner's yes, and pushes wait for the maintainer's.

Antigravity (since 0.5.0), GitHub Copilot (0.6.0) and OpenCode (after 0.6.0) are options in the app: the chat's agent, read-only, and the agent of the coach's runs (experimental for Antigravity). They were probed and tried for that; nothing in this repo was made with them.

## 7. What is not checked by a person

Said plainly, so nobody mistakes it for more:

- The books' text was reviewed by Opus against a checklist, not by a Greek teacher. The maintainer reads the chapters as the lessons come, and any section can be flagged in the app with one tap (⚑), which sends a fix to the coach.
- The word meanings and the glossary were written by Sonnet and spot-checked by Opus.
- The pictures were reviewed by Claude Code, and by the maintainer where they looked.
- The readiness scores for writing and speaking are the coach's estimates, labelled as such, because neither exam publishes its full marking.
- The voice chat rests on an interface Codex marks experimental and does not document. A shipped Greek clip played into it was heard and answered by voice; a full conversation through a real microphone has not been tried yet.
- Coach runs with Codex and Antigravity were each checked with one real run (a tutor-save run of 1.9 and 0.9 minutes), GitHub Copilot and OpenCode with one marking run each (0.4 and 0.5 minutes).
- The cost cut and the choice of Sonnet 5.5 rest on one run per model on a frozen copy of one day's record, reviewed blind by Opus, not by a person. Antigravity's fences were found by probing one version (agy 1.5.17), and what it cannot stop, a new file outside the repository, is said on the screen.
- The screens of 0.5.0 were checked in the browser by Claude Code at desktop and phone widths, in light and dark, not by a group of learners.
