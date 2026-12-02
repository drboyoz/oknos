# Developing Oknos

You need [uv](https://docs.astral.sh/uv/). Nothing else, not even Python. Agents working in this repo also read `AGENTS.md`.

## Commands

```
uv sync
uv run oknos start          # background server + browser (http://127.0.0.1:8642)
uv run oknos stop
uv run oknos stop; uv run oknos start   # restart: needed after changes to code (src/, web/)
uv run oknos reload         # make the running app pick up new content (packs, chapters, coach files)
uv run oknos health         # install check, including a Greek round trip through SQLite
uv run oknos start --foreground   # server in this terminal, for development
uv run oknos import <mapping> --source <folder>   # private pack from your own material
uv run oknos report                # the learner's record as JSON, which is what the coach reads
uv run oknos validate content/open # check content packs, chapters, the Greek lint and tap-a-word gaps
uv run oknos validate learner      # check coach-written packs and files
uv run oknos words <pack> --write  # map inflected forms to their word in the pack's glossary
uv run oknos raw <pack> --unit lesson-05    # raw imported exercises, for rebuilding
uv run --group speech oknos transcribe      # local transcription of speaking recordings
uv run oknos schedule list|add|remove       # scheduled coach runs (asks the learner first)
uv run oknos extract [<file>] [--json]      # text of the inbox files, read locally (PDF, Office, CSV, OCR of photos)
uv run oknos job <id>              # one run started from the Coach screen (the server starts it; not by hand)
uv run oknos guard                 # check that git tracks nothing private
uv run python scripts/simulate.py  # simulated weeks of use: scheduler, home and readiness numbers
OKNOS_MOCK_SPEED=30 uv run oknos start --foreground   # mock-exam time runs 30x faster
uv run --with fonttools python scripts/make_brand.py  # remake the brand files and the README's pictures
uv run --no-sync python scripts/make_brand.py developer  # only the developer diagrams, with the counts read from the repo
uv run pytest
```

CI runs the guard, the tests and `validate content/open` on Ubuntu and Windows for every push and pull request.

## How the code is laid out

- `src/oknos/`: the FastAPI server, SQLite, pack loading, answer checking, the scheduler (`scheduler.py`), sessions, word lookup (`lookup.py`), the importer (`importer/`) and the CLI.
  - The coach's side: `report.py` (what the coach reads), `coachfiles.py` (the files it writes), `lint.py` (Greek and exam-tag checks), `scheduling.py` and `transcribe.py`.
  - Exam mode: `exams.py` (blueprints and pass rules), `readiness.py`, `mock.py` and `plan.py`.
  - Progression and the book: `curriculum.py` and `chapters.py`, with the open course in `curricula/`.
  - The Progress screen (`?progress`): `progress.py` reads the record for `GET /api/progress` (and the home's strip, `progress.strip`); its charts are drawn in `web/app.js` (`renderProgress`, the `pg*` functions) as inline SVG, styled in the last section of `web/style.css`.
  - The Settings screen: `settings.py` (the profile keys the app may change, each checked; read-only facts such as which keys are present). The shell around every screen (sidebar, phone tab bar, the More sheet) is `appBar`/`mountShell` in `web/app.js`: a screen that calls `appBar()` gets it, a study session or a mock exam does not.
  - The chat beside the app: `chat.py` (which agent, the screen described from the catalog, one streamed turn with `claude -p` or `codex exec`, the reply's `<<oknos {...}>>` actions, conversations in `learner/chats/`) and `web/chat.js` (the panel, loaded by `app.js`, which gives it `chatContext` and the report form). `OKNOS_CHAT_CMD` (a JSON list) stands in for the agent in the tests.
  - The voice chat: `voicechat.py` runs one `codex app-server` per session (JSON-RPC over stdio: `initialize`, `thread/start` read-only, `thread/realtime/start` with the websocket transport), passes the microphone on (`POST /api/voicechat/audio`, 24 kHz PCM16 → `thread/realtime/appendAudio`), streams the tutor's audio and transcript to the panel (`GET /api/voicechat/events`, NDJSON), saves the transcript as a chat thread, and reads Codex's usage meter before and after. `web/chat.js` taps the microphone with an AudioWorklet and plays the PCM back. `OKNOS_VOICE_CMD` (a JSON list) stands in for `codex app-server` in the tests (`tests/test_voicechat.py`, a fake that behaves as Codex 0.171 did: v2 voices, a refusal sent as an error message, a developer message ending the session).
  - The Coach screen (`?coach`): `actions.py` is the list of what the coach can do (each action: its skill, cost, time, input, the screen its result is on, extra instructions for a headless run), with the catalogue, the confirm sheet's facts and the home's one suggestion. `jobs.py` runs one: the server writes `learner/coach/jobs/<id>.json` and starts `python -m oknos job <id>` as its own process, which runs the skill through `scheduling.execute` (the headless command, one run at a time through `coach/.agent-run.lock`, the stream-json log read for the activity line and the summary). With Claude Code a run gets `--allowedTools` with `Write`/`Edit` only under the learner folder and `content/private/`, and no `acceptEdits`, so a write elsewhere is refused. Codex runs `exec --json --sandbox workspace-write -C learner/` (`scheduling.codex_flags`); its sandbox cannot start the app's Python, so `scheduling.execute` does the `oknos` steps around it (`codex_prepare` writes `coach/run/` first; `codex_check` validates after, one `exec resume` round of fixes, then `reload`). Which agent: `scheduling.runs_agent` (`runs.agent`, else Codex, else Claude Code). `OKNOS_AGENT_CMD` (a JSON list) stands in for the agent in the tests (`tests/test_agent_features.py`). The screen is `web/coach.js`; its confirm sheet (`window.oknos.openAction`) is also what the home card, the writing and exam screens and the chat's `run` cards open.
  - The inbox and extraction: `POST /api/inbox` saves a file the learner brings into `learner/inbox/` (an allow-list of types, 25 MB at most), and `extract.py` turns it into text in the background (`oknos extract`): pdftotext or pypdf for PDFs, the Office XML read with `zipfile`, CSV as a markdown table, Tesseract OCR (`ell+eng+tur`) for photos and scanned pages when installed (`OKNOS_TESSERACT`/`OKNOS_PDFTOTEXT` point at the programs, `""` means none). What it cannot read well is listed as `needs_vision`, for the agent to look at itself. Nothing is added to the dependencies: without the programs the agent reads the files itself, as before.
- `exams/`: the exam blueprints, facts about the two public exams with links to the official sources.
- `web/`: plain HTML/CSS/JS with no build step, plus `i18n/` for the English and Turkish UI strings.
- `content/open/`: the tracked content packs, including the open course's book (`open-book/`). `content/private/` (gitignored) holds imported material.
- `scripts/`: the verb-pack builder, the listening-audio generator, the shipped voice clips (`ship_voice.py`, `docs/VOICE.md`), the films' voice, the simulation and the brand files.
- `docs/brand/`: the name, the logo, the icon and the donkey; `docs/img/`: the README's pictures.
  - `docs/brand/animations/`: the three films. The app serves this folder itself at `/films/` (`src/oknos/films.py`: only the pages, `film.js`, `anim.css` and the files in `frames/`, `voice/`, `voice-local/` and `ambience/`), so there is one copy. The films page (`?films`, `?films=<n>`) and the first-launch welcome show a film's page in a frame with `?embed`; `film.js` then hides the page's own header and links, takes the app's language and theme, and tells the app its height and when the film has ended.

## Documents

- `AGENTS.md`: instructions for any coding agent working in this repo.
- `docs/SPEC.md`: the agreed specification. It overrides `docs/DESIGN.md`.
- `docs/DESIGN.md`: the original product and architecture decisions.
- `docs/COACHING.md`: how the agent coaches: the learner, tone, quality rules for generated Greek, and file formats.
- `docs/LESSONS.md`: how the book's chapters are written and reviewed.
- `docs/IMPORTING.md`: importing your own material.
- `docs/MANUAL.md`: running Oknos by hand, with no agent.
- `docs/brand/README.md`: the name and the look.
- `docs/BUILT-WITH-AGENTS.md`: how agents build and run Oknos, who made what, and what no person has checked.
- `docs/prompts/`: the phased prompts used to build the app.

## The README's screenshots

The README's pictures (`docs/img/app-*.webp`, `docs/img/hero-{light,dark}.webp`, `docs/img/film-preview.webp`) and the social preview (`docs/brand/social-preview.png`) come from one script, run in a fresh clone (only the open content, no private material):

```
uv run --with playwright --with pillow python scripts/readme_images.py
```

It refuses to run while `content/private/` holds anything, and it never touches `learner/`. It makes a throwaway learner folder with 24 days of simulated practice (`scripts/simulate.py`), an English profile and a coach's note; adds a demo coach pack (copies of the open exam-format items, answered once, about half right) so the exam screen has evidence to show; runs the app on port 8690 with that folder; photographs the screens in light and dark with headless Chrome or Edge; makes film 1's preview from the film's own player; composes the hero and the social preview from the screenshots; then stops the app and deletes the folder (`--keep` keeps it, `--port` picks another port). Playwright and Pillow are used only here, through `uv run --with`. The diagrams (`docs/img/*.svg`) and the brand files come from `scripts/make_brand.py`; its developer diagrams (`by-the-numbers`, `harness`, `who-made-what`, `how-it-is-built`) count chapters, pictures, clips, skills, tests and commits from the checkout itself, so remake them (`make_brand.py developer`) when those change. Never take screenshots from a real learner folder.

## The public demo

A live demo runs on Render's free plan, at https://oknos-demo.onrender.com (linked from the README). `render.yaml` at the repository's root describes it: Render builds `deploy/demo/Dockerfile` from this repository (`.dockerignore` leaves `learner/` and `content/private/` out) and rebuilds it on every push to `main`. To set it up once: on render.com, New → Blueprint, pick this repository, Apply.

The image runs `scripts/demo_server.py`. While the image builds, it makes a demo learner (`--make-seed`; `scripts/demo_learner.py`, the same one the README's screenshots use: 24 days of simulated practice with the open content only, ending the day it is made). At start it serves a copy of that learner, so a start takes seconds (the free plan sleeps after 15 minutes without visitors), with `OKNOS_DEMO=1` and `OKNOS_HOST=0.0.0.0`, on Render's `PORT`. After 24 hours up it makes a fresh learner first, then swaps the app over to it. It refuses to run while `content/private/` holds anything, and it never touches `learner/`.

`OKNOS_DEMO` (`paths.DEMO`) is for the demo only, never a learner's own install. Every visitor shares one learner, so the app keeps nothing a visitor types: writing is not saved (only that it was done), recordings, flags and `reload` are refused or ignored, the shared profile is never changed, each visitor's language travels with their requests (the `X-Oknos-Lang` header) and stays in their browser, and so does "welcome film seen". A line at the top of every screen says it is a demo and links to GitHub. `tests/test_demo.py` covers it.

To try it locally, in a fresh clone: `uv run python scripts/demo_server.py --data <a scratch folder> --port 8661`.
