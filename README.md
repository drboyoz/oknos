<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/hero-dark.webp">
    <img src="docs/img/hero-light.webp" alt="The Oknos home screen with its sidebar: a deep blue Today panel greets you with Καλημέρα and shows the new words waiting, each with its picture, and the button to start today's 20 minutes; beside it the current lesson, and below it the days in a row, words learned and minutes this week. Over it float a practice card asking which of four pictures shows a Greek word, and a painted scene at a bakery with Greek sentences to mark true or false." width="100%">
  </picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/oknos-lockup-dark.svg">
    <img src="docs/brand/oknos-lockup-light.svg" alt="Oknos" width="240">
  </picture>
</p>

<h3 align="center">Learn Greek the lazy way. Your agent does the rest.</h3>
<p align="center"><em>You plait the rope. The donkey carries the load.</em></p>

<p align="center"><a href="#quick-start"><b>I want to learn Greek</b></a> &nbsp;·&nbsp; <a href="#built-and-run-by-agents"><b>I want to see how agents build it</b></a></p>

<p align="center">
  <a href="https://github.com/soulipaco/oknos/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/soulipaco/oknos/ci.yml?branch=main&style=flat-square&label=CI&labelColor=1e2a32" alt="CI status on Ubuntu and Windows"></a>
  <a href="https://github.com/soulipaco/oknos/releases"><img src="https://img.shields.io/github/v/release/soulipaco/oknos?style=flat-square&label=release&color=1f5f8b&labelColor=1e2a32" alt="Latest release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/code-MIT-1f5f8b?style=flat-square&labelColor=1e2a32" alt="Code: MIT licence"></a>
  <a href="content/open/LICENSE.md"><img src="https://img.shields.io/badge/content-CC_BY--SA_4.0-1f5f8b?style=flat-square&logo=creativecommons&logoColor=white&labelColor=1e2a32" alt="Content: CC BY-SA 4.0"></a>
  <a href="content/open/oknos-book/"><img src="https://img.shields.io/badge/open_book-26_lessons,_2,780_words-1f5f8b?style=flat-square&labelColor=1e2a32" alt="The open book: 26 lessons and 2,780 words"></a>
  <img src="https://img.shields.io/badge/runs-on_your_computer_only-1f5f8b?style=flat-square&labelColor=1e2a32" alt="Runs on your computer only">
</p>

**Oknos** is a Greek learning app for people who live in Greece and need a certificate: the **A2 + history** exam for long-term residence, or **Ελληνομάθεια B1**. It is made for people who tried before and stopped. It runs **only on your own computer**, and your coding agent (Claude Code, Codex or Antigravity) installs it, runs it and **coaches you from inside the app**. The app itself, the two books, the pictures and the voices were made with AI agents and checked step by step, as [the developer section](#built-and-run-by-agents) shows.

<p align="center"><a href="https://oknos-demo.onrender.com"><b>▶ Try the live demo</b></a> (nothing to install; it may take a minute to wake up) &nbsp;·&nbsp; <a href="CHANGELOG.md">What's new in 0.6.0</a></p>

> **Türkçe:** Uygulama Türkçe ve İngilizce. Bu sayfayı Türkçe okumak için ajanına "README'yi Türkçeye çevir" demen yeterli.

## Quick start

**Just want to look first?** Open the [live demo](https://oknos-demo.onrender.com). It is the whole app with a demo learner who has practised for 24 days: the book, the practice, the progress, the podcasts and the films. Everyone shares that learner, nothing you type is kept, and it starts afresh every day. The free server sleeps when nobody visits, so the first visit can take a minute. What the demo leaves out is the coach and the chat.

**With an agent** (the easiest way): install an agent such as the Claude desktop app (Claude Code) or Codex, sign in, and say:

> **"Download `https://github.com/soulipaco/oknos` and set it up for me."**

The agent installs what is needed, starts the app and puts an **Oknos** shortcut on your desktop. After that, double-click **Oknos** whenever you want to study; you don't need the agent open for that. (Already have the code? Open the folder in your agent and say "set this up for me". The agent's steps are in [`.agents/skills/setup/SKILL.md`](.agents/skills/setup/SKILL.md).)

### Without an agent

You don't need an AI to use Oknos. Nothing in the daily study calls one, and you can set it up yourself in about five minutes:

1. **Get the code.** On this page, click the green **Code** button → **Download ZIP** (about 150 MB: the recorded voice and podcasts are inside), and unzip it into a normal folder, for example your Documents (not a OneDrive or iCloud folder). Or take a fixed version from [Releases](https://github.com/soulipaco/oknos/releases). With git you can run `git clone https://github.com/soulipaco/oknos` instead.
2. **Install uv**, a free tool that brings Python and everything else the app needs. You only do this once, and it needs no admin rights. Run the line for your system in a terminal (on Windows, PowerShell from the Start menu; on a Mac, Terminal):
   - Windows: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
   - macOS or Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`

   Then close the terminal and open a new one.
3. **Start Oknos.** Go to the folder and start it (on Windows, you can also right-click the folder and choose *Open in Terminal*):
   ```
   cd path/to/oknos
   uv run oknos start
   ```
   The first start downloads what the app needs and takes a minute or two. Then the app opens in your browser at `http://127.0.0.1:8642`. You can choose English or Türkçe in Settings.
4. **Optional: a desktop icon.** Run `uv run oknos shortcut` and from then on double-click **Oknos** on your desktop. `uv run oknos stop` stops the app. `uv run oknos health` checks the install and says which version you have.

**What you get on your own:** the whole app. That means the 26-lesson book with its recorded Greek voice, the daily practice and its reviews, the pictures, tap-a-word meanings, the 26 podcast episodes, the films, practice in the exam formats, the "would you pass today?" screen, your Progress and the Settings.

**What needs an agent:** the coaching and the chat. Without one, nothing makes new exercises around your mistakes, marks the writing and speaking you hand in (they are kept until something does), makes a plan or a mock exam, turns your class or a letter into practice, or checks the exam dates. You can add an agent at any time; it reads where you are and carries on from there.

**On a home server?** A NAS, a Raspberry Pi or any computer that is always on can run the app in Docker, with one file and one command, and you study from your other devices: [docs/DOCKER.md](docs/DOCKER.md).

Comfortable in a terminal? [docs/MANUAL.md](docs/MANUAL.md) shows how to do most of the coaching by hand as well: the settings, your own exercises, other voices, podcasts, marking, and your record as data.

## A look inside

<table>
  <tr>
    <td width="50%" valign="top"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/app-reader-dark.webp"><img src="docs/img/app-reader-light.webp" alt="A chapter of the Oknos book, lesson 1: a short dialogue in Greek between two people, each line with a play button, under a heading in the serif type of the app."></picture></td>
    <td width="50%" valign="top"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/app-picture-dark.webp"><img src="docs/img/app-picture-light.webp" alt="A practice card that asks which picture shows a Greek word, with four drawn pictures to choose from."></picture></td>
  </tr>
  <tr>
    <td align="center"><b>Read first.</b> <sub>Each lesson starts with a short chapter: a story, its dialogue spoken aloud, grammar explained in Turkish or English. Tap any Greek word for its meaning.</sub></td>
    <td align="center"><b>Then practise.</b> <sub>A session sized to your time, with a natural voice and pictures for the words. Reviews come back just before you would forget.</sub></td>
  </tr>
  <tr>
    <td valign="top"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/app-exam-dark.webp"><img src="docs/img/app-exam-light.webp" alt="The exam screen, titled Your way to the exam: a next-step card says the learner is at A1 while the exam is at B1, so the book is the preparation for now, with buttons to start today's session or try the A1 level test early; below it, the road of level tests begins with A1, three forms ready."></picture></td>
    <td valign="top"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/app-progress-dark.webp"><img src="docs/img/app-progress-light.webp" alt="The Progress screen of a demo learner: twelve days in a row, minutes this week against the plan, words learned, answers and days of study, above a calendar of the last six months where each studied day is shaded by its minutes."></picture></td>
  </tr>
  <tr>
    <td align="center"><b>Your way to the exam.</b> <sub>One next step, level tests at the end of each level, and an honest answer per part against each exam's real pass rule.</sub></td>
    <td align="center"><b>Your record, all of it.</b> <sub>Days, minutes, words, every lesson's ring and readiness week by week, drawn from what you did on this computer.</sub></td>
  </tr>
</table>

<details>
<summary><b>More screens</b>: the book, a scene from the story, the films</summary>
<br>

<table>
  <tr>
    <td width="33%" valign="top"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/app-book-dark.webp"><img src="docs/img/app-book-light.webp" alt="The Oknos book: 26 lessons from the first letter to B1, the current one with its progress ring and its words with pictures."></picture></td>
    <td width="33%" valign="top"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/app-scene-dark.webp"><img src="docs/img/app-scene-light.webp" alt="An exam-format task: a painted scene at a bakery, and Greek sentences to mark true or false."></picture></td>
    <td width="33%" valign="top"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/app-films-dark.webp"><img src="docs/img/app-films-light.webp" alt="The films page: two short painted films of the Oknos myth, Oknos and the donkey, and The dream."></picture></td>
  </tr>
  <tr>
    <td align="center"><b>A book of 26 lessons.</b> <sub>From the alphabet to B1.</sub></td>
    <td align="center"><b>Exam formats from day one.</b> <sub>True or false, gap fills, matching, listening, writing and speaking.</sub></td>
    <td align="center"><b>Films about the name.</b> <sub>With Greek captions to read along.</sub></td>
  </tr>
</table>
</details>

Screens from a demo learner with the open content only, made by [`scripts/readme_images.py`](scripts/readme_images.py). Light or dark follows your system.

## New in 0.6.0

([All the changes](CHANGELOG.md); what came in 0.5.0, the first release, is there too.)

- **Your way to the exam.** The Exam screen now opens with one next step: what to do, why, and which part of the exam it moves. Before your lessons reach the exam's level it says so plainly, instead of showing empty bars.
- **Level tests.** An optional test at the end of A1, A2 and B1, in the real exam's format at about half its length, one timed part at a time. Three forms per level, and your agent writes another when you have taken them all. Failing one never stops you from reading on; passing one early can count that level's lessons done, if you want.
- **The answers after each part.** Hand in a part of a test or a mock, and every question shows the right answer and why.
- **More exam practice for A2 + history:** 120 history questions on the official syllabus's facts, in our own words, and 114 listening and reading questions in the exam's format. Every part of that exam can now reach an estimate.
- **The official past papers, on your own computer.** Say "set up the official papers" to your agent: it downloads the Ministry's A2 + history papers (after your yes), checks every answer against the official key and makes each paper a timed mock. They stay on your computer; this repository holds no paper.
- **Keys from the app.** Paste and test your voice-service keys in Settings → Keys, instead of editing a file.
- **Four agents.** GitHub Copilot joins Claude Code, Codex and Antigravity for the chat and the coach's runs.
- **Docker**, for a home server, a NAS or a Raspberry Pi: one file, one command ([docs/DOCKER.md](docs/DOCKER.md)).
- **Safer by default.** The app answers only by its own names and refuses other sites' pages, so a web page cannot reach it (DNS rebinding included).

## What you learn

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/what-you-learn-dark.svg">
  <img src="docs/img/what-you-learn-light.svg" alt="The Oknos book: 26 stages, from reading Greek through A1 and A2 to B1, aimed at the A2 + history and Ελληνομάθεια B1 exams. You can import your own coursebook privately.">
</picture>

- **The Oknos book**, an open course in 26 stages: reading Greek, 24 lessons and a bridge to B1. Each starts with a chapter to read, and its practice opens after it. A new word is shown and explained before it is ever tested. A shorter course of 12 chapters, with a story running through it, is there too and adds its words and scenes to the book's lessons.
- **Pictures and a voice.** More than a thousand pictures for words, drawn for Oknos, and painted scenes of the story. Every Greek text of both books comes with a natural recorded voice, so it sounds right from the first day with no setup. With your own key for a voice service (Azure, Google, Gemini, ElevenLabs or OpenAI) the agent can voice everything else too, in the voices you like best.
- **Podcast lessons** to listen to on the go: one for each of the book's 26 chapters ships with the app, in Greek with explanations in Turkish, and your agent can make more, including a short daily review of your own words.
- **Exam practice in the real formats**, **level tests** at the end of each level, timed **mock exams** (the official past papers too, on your own computer), the next step to take, and an honest answer to **"would you pass today?"** for each part of each exam.
- **Your own material**, if you have it. Import a coursebook you own, a word list or handouts, and they become your course. They stay private, on your computer.
- **On your phone too**, if you want: through your own private network (Tailscale), never the open internet. See [docs/HOSTING.md](docs/HOSTING.md).

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/how-it-works-dark.svg">
  <img src="docs/img/how-it-works-light.svg" alt="You study in the app in your browser, with no agent needed. The app saves your progress in a folder on your computer. Your agent reads a report of it and writes exercises, feedback and a plan, which the app picks up. Everything stays on your computer.">
</picture>

- The app runs at `http://127.0.0.1:8642`, only on your computer. Your progress, mistakes and writing stay in a local folder. There are no accounts and nothing is uploaded.
- You study in the app every day. The agent is not needed for that.
- When you want your coach, open the Coach screen or the chat in the app, or your agent itself. It reads how you have been doing, makes new exercises around your weak spots and from your own life, marks your writing against the exam's criteria, and turns what you did in class, or a letter you received, into practice. If you agree, it also prepares tomorrow's exercises every evening by itself.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/a-day-dark.svg">
  <img src="docs/img/a-day-light.svg" alt="A day with Oknos: 1. Read the chapter. 2. Today's session. 3. Tap any word. 4. Once a week, write or speak. 5. The donkey (your agent) marks your writing and prepares tomorrow.">
</picture>

### Say it to your agent

Tap it on the Coach screen, or open your agent in the Oknos folder and say:

| You say | What happens |
|---|---|
| **"coach"** or "how am I doing?" | How it is going, your two or three weakest areas, feedback on your writing, and next week's exercises already in the app. |
| **"tutor"** or "role-play the landlord" | A short conversation in Greek at your level, also from your phone. |
| **"today in class we did…"** | Practice built from your lesson, or from a letter or photo you drop on the Coach screen. |
| **"mark my writing"** | Corrections and an exam score, shown in the app next to what you wrote. |
| **"make me a plan"** | A week-by-week plan to a real exam date, which says plainly whether it is realistic. |
| **"give me a mock exam"** | A full mock in the exam's format, timed, then marked. |
| **"make the podcast for this lesson"** | An audio lesson of the chapter, on the app's Podcast page. |
| **"any exam dates?"** | The official pages are checked and the next dates go on the home screen. |
| **"import my book"** | Your own material becomes a private course. |

## Why "Oknos"?

<img src="docs/brand/donkey-working-light.svg" alt="" width="64" align="right">

In a painting at Delphi described by Pausanias, **Oknos** (Ὄκνος, "sloth" or "hesitation") sits plaiting a rope while a donkey eats it as fast as he plaits it. That is what happens to the Greek you learn and never review. In this app the donkey is on your side: your agent carries the load, so the rope gets longer. More in [docs/brand](docs/brand/README.md).

<p align="center">
  <img src="docs/img/film-preview.webp" alt="A preview of the film Oknos and the donkey: painted shots of Oknos plaiting his rope at Delphi while a donkey eats it, with Greek captions and English lines under them." width="560">
</p>

Two short painted films (about 45 seconds each) tell the story: **Oknos and the donkey**, from Pausanias, and **The dream**, where Oknos dozes under an olive tree. The captions are simple modern Greek with an English or Turkish line under them, so they are reading practice too, and they can play with a Greek voice and a quiet background of wind, cicadas and goat bells. The first film welcomes you the first time you open the app. How they are made: [docs/brand/animations](docs/brand/animations/README.md).

## Built and run by agents

<img src="docs/brand/donkey-ready-light.svg" alt="" width="64" align="right">

Oknos is a working example of an app that coding agents build, install and run. Claude Code wrote the code, the tests, the docs, both books and the design system. Codex drew the pictures and the films. Google's speech services voiced everything the repo ships. The maintainer decided what to build, listened, looked, and said yes or no. Every step is in the repo, with numbers you can check.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/by-the-numbers-dark.svg">
  <img src="docs/img/by-the-numbers-light.svg" alt="Oknos by the numbers: chapters in two open books, words with meanings, word pictures, scenes and film frames, shipped voice clips, agent skills, tests and commits, all counted from the repository by scripts/make_brand.py.">
</picture>

### One harness, any agent

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/harness-dark.svg">
  <img src="docs/img/harness-light.svg" alt="Claude Code, Codex, Antigravity (experimental) or any agent that reads AGENTS.md uses the same 13 skills. The agent reads the learner's report with oknos report and writes packs, feedback and a plan into the learner folder, which oknos validate checks and the app takes in. A coach run starts from a tap on the Coach screen or from a schedule such as daily-prep, as claude -p, codex exec or agy -p, after the learner says yes.">
</picture>

- **[`AGENTS.md`](AGENTS.md)** is the one instruction file for every harness (`CLAUDE.md` only imports it). It holds the current state, the commands and the rules, and is updated as the work lands.
- **14 skills** in [`.agents/skills/`](.agents/skills/), one copy each, for every agent alike: from `setup` and `coach` to `write-chapter` and `podcast`. A learner says "coach" or "make me a plan", or taps it on the Coach screen, and the skill says what to do.
- **The coach works only through files.** It reads one JSON report (`oknos report`) and writes item packs, feedback and a plan; `oknos validate` checks them and the app takes them in. It never touches the database, and studying never needs it.
- **Runs from the app, fenced per agent.** The Coach screen starts a run headless (`claude -p`, `codex exec`, `copilot -p` or `agy -p`) after a sheet with its time and cost. Claude Code may write only in the learner folder; Codex runs in its own sandbox there; GitHub Copilot by its allow and deny rules, with no shell; Antigravity, experimental, runs under deny rules and a `git status` check that fails the run if anything else changed. `daily-prep` and `watch` can also run on a schedule, after the learner's yes.

### Who made what

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/who-made-what-dark.svg">
  <img src="docs/img/who-made-what-light.svg" alt="Six pipelines. The book: Sonnet drafts, Opus reviews, oknos validate. Word pictures: Claude writes prompts, an image model through Codex draws, Claude reviews each. Scenes and films: storyboards and reference sheets, the image model, review and redraw. Voice: the open Greek text, Google Chirp 3 HD and Gemini, oknos guard. Film ambience: seeded noise and sine waves, film_ambience.py, ffmpeg. Podcasts: the podcast skill writes a script, oknos podcast check, voiced by Chirp 3 HD and Gemini for the shipped episodes.">
</picture>

| | What it did here |
|---|---|
| **Claude Code** (Opus) | The app, the tests, the docs and the skills; the golden chapters and the review of every other one; the review of every picture; the podcast scripts; the "Defter" design, from three directions the maintainer chose between. Every commit. |
| **Claude Code subagents** (Sonnet) | The drafts of the book chapters, 3–5 at a time, and the meanings of the book's words. |
| **Codex** (an image model) | The word pictures, the story's scenes and the films' frames, from Claude's prompts, started headless with `codex exec`. |
| **Google** (Chirp 3 HD, Gemini TTS) | The voice clips and podcast episodes the repo ships, and the films' narration. |
| **Plain code** | The film player, the films' wind and cicadas (made from numbers), these diagrams and the screenshots. |

The Oknos book was first written to follow a commercial textbook's syllabus. Before it was opened, its text was checked against that textbook and the passages too close to it were rewritten. The voices were chosen by listening tests, and the repo's guard refuses audio from a service whose terms do not allow sharing it.

<details>
<summary><b>How the code is built: parallel sessions in git worktrees</b></summary>
<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/how-it-is-built-dark.svg">
  <img src="docs/img/how-it-is-built-light.svg" alt="One coordinating Claude Code session starts side sessions, each in its own git worktree and branch. Their work passes the checks (oknos guard, pytest, oknos validate), then main moves forward by fast-forward only. A push happens only when the maintainer asks, and CI runs on Ubuntu and Windows.">
</picture>

One Claude Code session coordinates; side sessions do one task each (a batch of pictures, the book's voice, the design system, a release), each in its own git worktree. Their work lands on `main` by fast-forward after three checks: `oknos guard` (nothing private, no local paths, only publishable audio), `pytest`, and `oknos validate` on the open content. CI runs the same three on Ubuntu and Windows. A release is a tag on `main` with its [changelog](CHANGELOG.md) entry, published only with the maintainer's yes.
</details>

**The full story**, with the costs, the review numbers and what no person has checked: [docs/BUILT-WITH-AGENTS.md](docs/BUILT-WITH-AGENTS.md).

## Honest by design

- **No points, no badges, no leaderboard.** The home shows the one next thing to do. Your streak and minutes are there as a record, on the Progress screen, not as a game.
- **Readiness uses only your first try** at each exam-format item, so repeating an exercise does not inflate it. With too little evidence it says "not enough evidence" instead of a number. Writing and speaking scores are the coach's estimates, labelled as such, because neither exam publishes its full marking.
- **The Greek is checked, not perfect.** The books were reviewed by Claude (Opus) against a checklist, not by a Greek teacher. The meanings of the book's 2,780 words and the glossaries were written by Claude (Sonnet) and spot-checked, not checked by a person; 25 doubtful ones are marked for review. Anything that looks wrong can be reported with the ⚑ button in your own words.
- **The level tests are model-written.** Each form was drafted by Claude (Sonnet), then solved blind and reviewed by Claude (Opus); the answer keys held every time, but each review still found questions that could be answered without the skill or had a second defensible answer, and fixed them. No native speaker has read them yet. A level test is advice, not a certificate, and failing one never holds you back.
- **The voice chat is experimental.** It rests on Codex's realtime voice, which Codex marks experimental and does not document. A recorded Greek sentence played into it was heard and answered by voice, but a full conversation through a real microphone has not been tried yet. It is off until you say yes, because your voice goes to OpenAI, and it spends your Codex plan (OpenAI's price is about $0.05 a minute).
- **The agent acts only when you tap.** The chat only reads; what it suggests is a button. A Coach-screen run writes only in your learner folder: Claude Code by its allowed tools, Codex by its own sandbox, GitHub Copilot by its permission rules (it is paid by AI credits, and each run is capped). Antigravity runs are experimental: its own modes did not keep a run in its folder when tested, so Oknos fences it with deny rules and fails a run that changed anything else in the repository, but it cannot stop a new file outside it, and one real run took 7% of a week's Gemini quota.
- **Local only:** no accounts, no tracking, no cloud. A voice service, if you choose one, is sent the Greek text to read and nothing about you.

Status: early, version 0.6.0. Used every day by its maintainer on Windows; the macOS and Linux installs are written but untested.

## The stack

<p align="center">
  <a href="docs/BUILT-WITH-AGENTS.md"><img src="https://img.shields.io/badge/built_with-Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white&labelColor=1e2a32" alt="Built with Claude Code"></a>
</p>

Every tool Oknos uses, and what it does here. Nothing marked optional is needed to run it.

| | Its part in Oknos |
|---|---|
| **Made by** | |
| ![Claude Code](https://img.shields.io/badge/Claude_Code-Opus-D97757?style=flat-square&logo=claude&logoColor=white) | Wrote the app, the tests, the docs, the skills and the design system, and made every commit. Reviews every chapter and every picture. For a learner, it is the coach and, by default, the chat. |
| ![Sonnet subagents](https://img.shields.io/badge/Claude_subagents-Sonnet-D97757?style=flat-square&logo=claude&logoColor=white) | Drafted the book's chapters, 3–5 at a time, and wrote the meanings of its 2,780 words. |
| ![Codex](https://img.shields.io/badge/Codex-image_model-1e2a32?style=flat-square) | Drew the word pictures, the story's scenes and the films' frames, from Claude's prompts. Runs the same skills for a learner who uses Codex. |
| **Agents in the app** | |
| ![Codex realtime voice](https://img.shields.io/badge/Codex-realtime_voice-1e2a32?style=flat-square) | Optional, experimental: the voice chat, through `codex app-server` on the learner's own Codex sign-in. |
| ![Antigravity](https://img.shields.io/badge/Antigravity-experimental-4285F4?style=flat-square&logo=googlegemini&logoColor=white) | Optional: the chat's agent (read-only), and, experimental, the agent of the Coach screen's runs, on the learner's own Google sign-in. |
| ![GitHub Copilot](https://img.shields.io/badge/GitHub_Copilot-CLI-1e2a32?style=flat-square&logo=githubcopilot&logoColor=white) | Optional: the chat's agent (read-only) and the agent of the Coach screen's runs, on the learner's own Copilot plan and its AI credits. |
| **Voices** | |
| ![Google Cloud Text-to-Speech](https://img.shields.io/badge/Google_Cloud_TTS-Chirp_3_HD-4285F4?style=flat-square&logo=googlecloud&logoColor=white) | Every Greek clip the repo ships, and most of the shipped podcast episodes. |
| ![Gemini TTS](https://img.shields.io/badge/Gemini-TTS-8E75B2?style=flat-square&logo=googlegemini&logoColor=white) | The films' published narration, and five of the shipped podcast episodes. |
| ![ElevenLabs](https://img.shields.io/badge/ElevenLabs-v4-1e2a32?style=flat-square&logo=elevenlabs&logoColor=white) | The maintainer's own podcasts and clips, on their own computer, chosen by ear. Never in the repo: its audio is not ours to share. |
| ![Azure Speech](https://img.shields.io/badge/Azure-Speech-0078D4?style=flat-square) | An option for a learner with their own key, as are Google, Gemini, ElevenLabs and OpenAI. Nothing it made is shipped. |
| **The app** | |
| ![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white) | The app, its command line (`oknos`) and every script. |
| ![uv](https://img.shields.io/badge/uv-DE5FE9?style=flat-square&logo=uv&logoColor=white) | Installs and runs it: `uv run oknos start`. |
| ![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white) | The small server, on `127.0.0.1` only. |
| ![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white) | The learner's record: one file on their own computer. |
| ![JavaScript, no build](https://img.shields.io/badge/JavaScript-no_build_step-F7DF1E?style=flat-square&logo=javascript&logoColor=black) | The front end: plain JavaScript and CSS on design tokens, no framework, nothing to compile. Charts are inline SVG. |
| ![Noto Serif](https://img.shields.io/badge/Noto_Serif-headings_and_Greek-1e2a32?style=flat-square&logo=googlefonts&logoColor=white) | The serif of the headings, the Greek and the wordmark, shipped with the app (SIL Open Font Licence). |
| ![ffmpeg](https://img.shields.io/badge/ffmpeg-007808?style=flat-square&logo=ffmpeg&logoColor=white) | Joins a podcast episode into one mp3, and mixes the films' sound. |
| ![faster-whisper](https://img.shields.io/badge/faster--whisper-local-555555?style=flat-square) | Optional: transcribes speaking recordings on the learner's computer. |
| ![Tesseract](https://img.shields.io/badge/Tesseract-OCR,_local-555555?style=flat-square) | Optional: reads the text of a photo or a scanned page on the learner's computer, so an agent does not have to. |
| ![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-CI-2088FF?style=flat-square&logo=githubactions&logoColor=white) | Runs the guard, the tests and `oknos validate` on Ubuntu and Windows. |

**Also runs with** any agent that reads [`AGENTS.md`](AGENTS.md) or the skills in [`.agents/skills/`](.agents/skills/):

<p align="center">
  <img src="https://img.shields.io/badge/Claude_Code-D97757?style=flat-square&logo=claude&logoColor=white" alt="Claude Code">
  <img src="https://img.shields.io/badge/Codex-1e2a32?style=flat-square" alt="Codex">
  <img src="https://img.shields.io/badge/GitHub_Copilot-CLI-1e2a32?style=flat-square&logo=githubcopilot&logoColor=white" alt="GitHub Copilot">
  <img src="https://img.shields.io/badge/Antigravity-experimental-4285F4?style=flat-square&logo=googlegemini&logoColor=white" alt="Antigravity, experimental">
  <img src="https://img.shields.io/badge/Gemini_CLI-untried-8E75B2?style=flat-square&logo=googlegemini&logoColor=white" alt="Gemini CLI, not tried yet">
</p>

Claude Code and Codex are the two it is used with every day, and scheduled runs start either one. GitHub Copilot's CLI reads `AGENTS.md` and the skills as they are; it was tried with two chat turns and one coach run. Antigravity was tried with a chat turn and one coach run, and stays experimental. Gemini CLI reads `AGENTS.md` once its `context.fileName` setting points there; it has not been tried with Oknos yet.

## Develop it

The commands, how the code is laid out, how a release is made and the documents behind it are in [docs/DEVELOPING.md](docs/DEVELOPING.md). A coding agent starts from [AGENTS.md](AGENTS.md): tell yours what you want to change. What changed in each release is in [CHANGELOG.md](CHANGELOG.md).

## Contributing

Fixes to the Greek are as welcome as fixes to the code, and you can make them with or without an agent. Found a mistake in a lesson? [Open a content issue](https://github.com/soulipaco/oknos/issues/new?template=content.yml): the ⚑ button in the app only reaches your own coach. How to check and send a change is in [CONTRIBUTING.md](CONTRIBUTING.md); questions go to [Discussions](https://github.com/soulipaco/oknos/discussions), security problems to [SECURITY.md](SECURITY.md), and everyone follows the [Code of Conduct](CODE_OF_CONDUCT.md).

## Licences and thanks

<p>
  <a href="LICENSE"><img src="https://img.shields.io/badge/code-MIT-1f5f8b?style=flat-square&labelColor=1e2a32" alt="Code: MIT licence"></a>
  <a href="content/open/LICENSE.md"><img src="https://img.shields.io/badge/content-CC_BY--SA_4.0-1f5f8b?style=flat-square&logo=creativecommons&logoColor=white&labelColor=1e2a32" alt="Content: CC BY-SA 4.0"></a>
  <img src="https://img.shields.io/badge/voice_clips-CC_BY--SA_4.0-1f5f8b?style=flat-square&logo=creativecommons&logoColor=white&labelColor=1e2a32" alt="Shipped voice clips and podcasts: CC BY-SA 4.0">
  <img src="https://img.shields.io/badge/films-CC_BY--SA_4.0-1f5f8b?style=flat-square&logo=creativecommons&logoColor=white&labelColor=1e2a32" alt="Films and their sound: CC BY-SA 4.0">
</p>

- Code: MIT ([`LICENSE`](LICENSE)). Content in `content/open/` (the course, the book, the pictures): CC BY-SA 4.0 ([`content/open/LICENSE.md`](content/open/LICENSE.md)). The films and their sound: CC BY-SA 4.0.
- The open content's voice clips (`content/open-voice/`) and the book's podcast episodes (`content/open-podcasts/`) were made with Google's voices (Cloud Text-to-Speech, Gemini TTS) and are shared under CC BY-SA 4.0.
- Verb forms and the word index use the English Wiktionary's Greek entries (CC BY-SA), as extracted by [kaikki.org](https://kaikki.org).
- Noto Serif, the app's serif and the wordmark's source, is under the SIL Open Font Licence ([`web/fonts/OFL.txt`](web/fonts/OFL.txt)).
- The name comes from Pausanias, *Description of Greece* 10.29.
