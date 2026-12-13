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
uv run oknos schedule list|add|remove|repair       # scheduled coach runs (asks the learner first)
uv run oknos extract [<file>] [--json]      # text of the inbox files, read locally (PDF, Office, CSV, OCR of photos)
uv run oknos usage [--json]                # what the agent runs and chat turns cost (learner/usage.jsonl)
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
  - Quest mode lives under `web/quest/` with its own English and Turkish JSON, Defter styles, SVG and scripts. The existing static mount serves `/quest/`. Start at `#book` or try `?course=oknos-book#level/A2/lesson-15/words`. `voyage.js` saves the opener, filter and scroll in browser history. The main app consumes an optional `#quest/` fragment at boot for selections its ordinary URLs do not express (`arrive.js`). Only explicit study actions can switch courses. `quest.projection` reads progress, episodes, attempts and level tests. Call `quest.remember` on new sources of completion evidence so a later lapse cannot erase a finish. The verb target defaults and minimum sample live in `quest.py`.
  - The Progress screen (`?progress`): `progress.py` reads the record for `GET /api/progress` (and the home's strip, `progress.strip`); its charts are drawn in `web/app.js` (`renderProgress`, the `pg*` functions) as inline SVG, styled in the last section of `web/style.css`.
  - The Settings screen: `settings.py` (the profile keys the app may change, each checked; read-only facts such as which keys are present). The shell around every screen (sidebar, phone tab bar, the More sheet) is `appBar`/`mountShell` in `web/app.js`: a screen that calls `appBar()` gets it, a study session or a mock exam does not.
  - The chat beside the app: `chat.py` (which agent, the screen described from the catalog, one streamed turn with `claude -p`, `codex exec` or `agy -p`, the reply's `<<oknos {...}>>` actions, conversations in `learner/chats/`) and `web/chat.js` (the panel, loaded by `app.js`, which gives it `chatContext` and the report form). `OKNOS_CHAT_CMD` (a JSON list) stands in for the agent in the tests.
  - The voice chat: `voicechat.py` runs one `codex app-server` per session (JSON-RPC over stdio: `initialize`, `thread/start` read-only, `thread/realtime/start` with the websocket transport), passes the microphone on (`POST /api/voicechat/audio`, 24 kHz PCM16 → `thread/realtime/appendAudio`), streams the tutor's audio and transcript to the panel (`GET /api/voicechat/events`, NDJSON), saves the transcript as a chat thread, and reads Codex's usage meter before and after. `web/chat.js` taps the microphone with an AudioWorklet and plays the PCM back. `OKNOS_VOICE_CMD` (a JSON list) stands in for `codex app-server` in the tests (`tests/test_voicechat.py`, a fake that behaves as Codex 0.171 did: v2 voices, a refusal sent as an error message, a developer message ending the session).
  - The Coach screen (`?coach`): `actions.py` is the list of what the coach can do (each action: its skill, cost, time, input, the screen its result is on, extra instructions for a headless run), with the catalogue, the confirm sheet's facts and the home's one suggestion. `jobs.py` runs one: the server writes `learner/coach/jobs/<id>.json` and starts `python -m oknos job <id>` as its own process, which runs the skill through `scheduling.execute` (the headless command, one run at a time through `coach/.agent-run.lock`, the stream-json log read for the activity line and the summary). With Claude Code a run gets `--allowedTools` with `Write`/`Edit` only under the learner folder and `content/private/`, and no `acceptEdits`, so a write elsewhere is refused. Codex runs `exec --json --sandbox workspace-write -C learner/` (`scheduling.codex_flags`); its sandbox cannot start the app's Python, so `scheduling.execute` does the `oknos` steps around it (`codex_prepare` writes `coach/run/` first; `codex_check` validates after, one `exec resume` round of fixes, then `reload`). Antigravity (experimental) runs `agy -p <prompt> --output-format stream-json --settings <deny rules>` in the learner folder (`scheduling.agy_settings`, `agy_flags`): no commands, `write_file` denied on every repository entry but the learner folder and `content/private/` (`fenced_paths`), the keys file unreadable; the same `codex_prepare`/`codex_check` wrap with a `--conversation` round of fixes; `_git_state` before and after and `outside_writes` fail the run on any change elsewhere in the repository; `agy_usage` reads the weekly quota (`agy -p /usage --output-format json`, no turn) before and after; `agy_env` drops `GEMINI_API_KEY`/`GOOGLE_API_KEY` so it never uses the paid API. Which agent: `scheduling.runs_agent` (`runs.agent`, else Claude Code, else Codex; `scheduled=True` skips a chosen Antigravity). `OKNOS_AGENT_CMD` (a JSON list) stands in for the agent in the tests (`tests/test_agent_features.py`). The screen is `web/coach.js`; its confirm sheet (`window.oknos.openAction`) is also what the home card, the writing and exam screens and the chat's `run` cards open.
  - A run's routine steps: `runsteps.py` (before: `prepare` writes `coach/run/`, `daily_parts` decides what a daily prep must do; after: `check`, one round of fixes, `after` reloads, builds the voice and renders within the free quotas) and `watchgate.py` (a scheduled exam-dates check runs its agent only when an official page changed). `report.for_skill` is `oknos report --for <skill>`. The settings are `runs.model`, `runs.model_light`, `runs.effort`, `runs.app_steps` and `runs.watch_gate`; `docs/AGENT-PLANS.md` lists each change and how to undo it.
  - What the agents cost: `usage.py`. `scheduling.execute` (every run) and `chat.turn` (every chat turn) call `usage.measure` on the agent's own events (Claude Code's `result`, Codex's `turn.completed`, Antigravity's `result.usage`, Copilot's credits from `--usage-output-file`) and `usage.record` appends a line to `learner/usage.jsonl`; `usage.backfill` adds the runs already in `learner/logs/runs/` once (by job id or log offset), `usage.summary` makes the sums for `GET /api/usage` and Settings → This computer (`usageGroup` in `app.js`). The Codex chat now runs with `--json` so its tokens can be read. What a free plan allows is `docs/AGENT-PLANS.md`.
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
- `CHANGELOG.md`: what each release changed, and the milestones before versioning.
- `docs/prompts/`: the phased prompts used to build the app.

## The README's screenshots

The README's pictures (`docs/img/app-*.webp`, `docs/img/hero-{light,dark}.webp`, `docs/img/loop-{light,dark}.webp`, `docs/img/film-preview.webp`) and the social preview (`docs/brand/social-preview.png`) come from one script, run in a fresh clone (only the open content, no private material):

```
uv run --with playwright --with pillow python scripts/readme_images.py
```

It refuses to run while `content/private/` holds anything, and it never touches `learner/`. It makes a throwaway learner folder with 24 days of simulated practice (`scripts/simulate.py`), an English profile and a coach's note; adds a demo coach pack (copies of the open exam-format items, answered once, about half right) so the exam screen has evidence to show; runs the app on port 8690 with that folder; has the demo learner aim at A2 + history, take the reading and listening parts of the A1 level test early, and hand in an e-mail, which it marks as the `mark` skill would (a feedback file and three exercises from its errors, written by the script: no agent runs); photographs the screens in light and dark with headless Chrome or Edge; makes the three-step loop (the e-mail written, marked, its mistakes practised) and film 1's preview, both animated WebP; composes the hero and the social preview from the screenshots; then stops the app and deletes the folder (`--keep` keeps it, `--port` picks another port). Playwright and Pillow are used only here, through `uv run --with`. The diagrams (`docs/img/*.svg`) and the brand files come from `scripts/make_brand.py`; its developer diagrams (`by-the-numbers`, `harness`, `run-steps`, `who-made-what`, `how-it-is-built`) count chapters, pictures, clips, skills, tests and commits from the checkout itself, so remake them (`make_brand.py developer`) when those change; `run-steps` draws the measured daily-prep figures of `docs/AGENT-PLANS.md` (`PREP_RUNS`), which change only when a new measurement is made. Never take screenshots from a real learner folder.

GitHub does not read the social preview from the repository: it keeps the file uploaded in Settings → General → Social preview. When the script makes a new `social-preview.png`, compare it with GitHub's copy (the `og:image` of the repository page) and upload it again only if it differs.

## Making a release

Oknos uses [semantic versioning](https://semver.org/): `MAJOR.MINOR.PATCH`, and while it starts with 0 a minor release may change how things work and a patch release only fixes. The first release is 0.5.0 (2026-12-03). The version is written in two places, `pyproject.toml` and `__version__` in `src/oknos/__init__.py` (and `uv.lock` follows); `tests/test_health.py` fails if the two differ or if `CHANGELOG.md`'s newest release is another one. The running app shows it at `/health`, in `oknos health` and in Settings → This computer.

Changes land on `main` as they always did. A release is a point on `main` with a name:

1. **Collect.** Move what is under `## [Unreleased]` in `CHANGELOG.md` into a new `## [X.Y.Z] - YYYY-MM-DD` entry (Added, Changed, Fixed; plain words, what a learner or a contributor notices), and leave `[Unreleased]` empty. Update the compare links at the foot.
2. **Bump.** Set `version` in `pyproject.toml` and `__version__` in `src/oknos/__init__.py`, then `uv lock` so `uv.lock` agrees.
3. **Check.** `uv run oknos guard`, `uv run pytest`, `uv run oknos validate content/open`. When the screens changed, remake the README's pictures (below) and the developer diagrams (`make_brand.py developer`), so the numbers match the release.
4. **Commit** on a short branch (`Release X.Y.Z`), fast-forward `main`.
5. **Only with the maintainer's yes:** push `main`, tag it and publish the GitHub Release, whose notes are the changelog entry:

   ```
   git tag -a vX.Y.Z -m "Oknos X.Y.Z"
   git push origin main vX.Y.Z
   gh release create vX.Y.Z --title "Oknos X.Y.Z" --notes-file <the entry as a file>
   ```

   A release is public and announced to everyone watching the repository, so an agent never pushes a tag or publishes a release on its own. The tag also publishes the Docker image (`.github/workflows/docker.yml`): `ghcr.io/soulipaco/oknos:X.Y.Z`, `:X.Y` and `:latest`, for amd64 and arm64 ([docs/DOCKER.md](DOCKER.md)).

## The public demo

A live demo runs on Render's free plan, at https://oknos-demo.onrender.com (linked from the README). `render.yaml` at the repository's root describes it: Render builds `deploy/demo/Dockerfile` from this repository (`.dockerignore` leaves `learner/` and `content/private/` out) and rebuilds it on every push to `main`. To set it up once: on render.com, New → Blueprint, pick this repository, Apply.

The image runs `scripts/demo_server.py`. While the image builds, it makes a demo learner (`--make-seed`; `scripts/demo_learner.py`, the same one the README's screenshots use: 24 days of simulated practice with the open content only, ending the day it is made). At start it serves a copy of that learner, so a start takes seconds (the free plan sleeps after 15 minutes without visitors), with `OKNOS_DEMO=1` and `OKNOS_HOST=0.0.0.0`, on Render's `PORT`. After 24 hours up it makes a fresh learner first, then swaps the app over to it. It refuses to run while `content/private/` holds anything, and it never touches `learner/`.

`OKNOS_DEMO` (`paths.DEMO`) is for the demo only, never a learner's own install. Every visitor shares one learner, so the app keeps nothing a visitor types: writing is not saved (only that it was done), recordings, flags and `reload` are refused or ignored, the shared profile is never changed, each visitor's language travels with their requests (the `X-Oknos-Lang` header) and stays in their browser, and so does "welcome film seen". A line at the top of every screen says it is a demo and links to GitHub. `tests/test_demo.py` covers it.

To try it locally, in a fresh clone: `uv run python scripts/demo_server.py --data <a scratch folder> --port 8661`.

## Antigravity

Google's Antigravity installs a command-line program, `agy` (on Windows in `%LOCALAPPDATA%\agy\bin`), signed in with the learner's Google account; it spends the plan's weekly Gemini quota and never money unless AI credits were bought and turned on. What Oknos uses, and what was found on 2026-12-02 with agy 1.5.17 (the full analysis with the probes is in the maintainer's notes):

- Headless: `agy -p <prompt> --output-format stream-json` prints `init` (with `conversation_id`), `step_update` (tools, `text_delta`) and `result` (`status`, `response`); `--conversation <id>` resumes. `--settings` takes a JSON object of settings for this run only. Skills and `AGENTS.md` are found by walking up from the working folder.
- Permissions: deny rules (`read_file(path)`, `write_file(path)`, `command(*)`, `read_url(*)`, `execute_url(*)`, `mcp(*)`) hold in every mode and cover a folder and what is under it. Nothing else keeps a headless run in its folder: auto, accept-edits and default modes all wrote outside it, inside the repository and next to it, and `--sandbox` let a command write outside. Regex rules for files are ignored, and deny outranks allow, so "only this folder" can only be said by denying everything else by name. Its `search_web` tool cannot be turned off.
- Quota: `agy -p /usage --output-format json` answers without a turn. Short probes of 15–25k tokens took about 2% of a week each; a real tutor-save run (under a minute, the skill and COACHING.md read) took 7%.
- Voice: Antigravity's voice mode (Gemini Live, `/voice live`) is only in its interactive terminal and desktop app, not in print mode, `agy acp` or the SDK, so the voice chat stays on Codex.

The tests stand in for `agy` (`tests/test_agent_features.py`, `tests/test_chat.py`); on 2026-12-02 a live chat turn and a live tutor-save run (port 8666, a throwaway learner) worked: the reply streamed and the history offers `agy -r <id>` (a second turn, `--conversation`, is covered by the tests only), the run ended ok with nothing written outside and the quota read before and after.

## GitHub Copilot

GitHub's Copilot CLI installs a program, `copilot` (on Windows `winget install GitHub.Copilot` puts it in `%LOCALAPPDATA%\GitHubCopilotCLI`; npm and Homebrew work too), signed in once with `copilot login` (a browser page on GitHub). VS Code puts a stand-in of the same name on the PATH (`…\bin\copilot-shim\copilot.exe`) that only says how to install the real one; `scheduling.find_agent` skips it. It is paid by AI credits (1 credit = $0.01, by tokens; GitHub's plans include some). What Oknos uses, and what was found on 2026-12-04 with copilot 1.0.120 on a Free-plan account, whose only model was `mai-code-2-flash` (auto):

- Headless: `copilot -p <prompt> --output-format json` prints one JSON event per line: `session.start` (`data.sessionId`), `assistant.message_delta` (`deltaContent`), `assistant.message` (`content`, `toolRequests`), `tool.execution_start` / `tool.execution_complete` (`toolName`, `arguments`, `success`, `error.message`), and a last `{"type": "result", "sessionId", "exitCode"}`. `--session-id <uuid>` names a new session and `--resume <id>` goes on with one, also with `-p`. `--usage-output-file` writes what the session spent (`totalNanoAiu`, 10^9 = 1 credit); `--max-ai-credits` caps a session (30 at least).
- Permissions: file access stops at the working folder (plus `--add-dir`); a write, a command or a URL needs an allow rule, and in `-p` mode anything that would ask is refused; deny rules win over every allow (`copilot help permissions`). A run starts from the repository's root, so it finds `AGENTS.md` and `.agents/skills/` itself (both were used in a probe), with `--allow-tool write(<learner>/**)`, `write(<content/private>/**)`, and `--deny-tool shell`, `memory`, `read(<learner>/secrets.env)` and `url` unless the skill reads the web. In the probes a write next to the allowed folder, a write at the repository's root, the denied read and every command were refused, and the model's attempts to get round a refusal (a PowerShell write, a delete-and-add patch) were refused too. With no shell, the app runs the `oknos` steps around it as for Codex, with one `--resume` round of fixes.
- The chat runs from the repository with `--no-custom-instructions` (so `AGENTS.md` is not sent with every turn) and denies `write`, `shell`, `url`, `memory` and the keys file; each turn is capped at 30 credits.
- Live on 2026-12-04 (a throwaway learner, port 8663): two chat turns (the reply streamed, the second remembered the first through `--resume`) and a mark run with nothing to mark (0.4 minutes, 1.17 credits, a Turkish summary, nothing written outside the learner folder).

The tests stand in for `copilot` (`tests/test_agent_features.py`, `tests/test_chat.py`).

## OpenCode

OpenCode is an open-source agent that talks to many providers. Its own service (OpenCode Zen) has a few free models that need no account and no key, so a learner with no subscription can still use the chat and a short run. It installs a program `opencode`: the desktop app keeps its CLI at `%LOCALAPPDATA%\Programs\ai.opencode.desktop\resources\opencode-cli.exe` and puts a shim `opencode.cmd` in `~\bin`; npm (`opencode-ai`) and the V2 installer put it elsewhere. `opencode.find` (`src/oknos/opencode.py`) takes the real `.exe` before a `.cmd`, because through a `.cmd` a long argument breaks and Stop would end only `cmd.exe`. The prompt always goes on stdin. What Oknos uses, and what was found on 2026-12-06 with OpenCode 2.4.5 (the probes are in `docs/design/OPENCODE.md`):

- Headless: `opencode run --standalone --format json -m <provider/model>` prints one JSON event per line, each with `sessionID`: `text` (`part.text`, a whole part, not word by word), `tool_use` (`part.tool`, `part.state.status`, `input`, `output` or `error`), `step_finish` (`part.cost` in dollars, `part.tokens`) and `error` (`error.type`, e.g. `provider.free-limit`; the exit code is then 1). `--session <id>` goes on with a session, and an unknown id creates one. `--archived` keeps a run out of the learner's session lists.
- **`--standalone` always.** Without it `opencode run` hands the work to the user's shared background server (on Windows `127.0.0.1:28894`), which ignores the call's environment: a write outside was allowed there.
- Permissions: a list of `{"action", "resource", "effect"}` in `OPENCODE_CONFIG_CONTENT`, which wins over the user's and the project's config files. The last match wins and OpenCode's own defaults allow everything, so Oknos's rules start with a deny of `*`. A path inside the working folder is matched relatively (`learner/*`); a path outside needs an `external_directory` rule too and is matched by its full path. `grep`'s resource is the search pattern, not the folder, so a grep in `learner/` printed a fake key that `read` refused: `grep` is denied. A fully denied tool disappears from the model's list.
- The chat runs from the repository with `OPENCODE_DISABLE_PROJECT_CONFIG=1` (no `AGENTS.md` in every turn) and allows only `read` and `glob`, never `learner/secrets.env`. The first turn carries the rules; the thread keeps OpenCode's session id, and the history offers `opencode -s <id>`. A free model at its limit hands the turn once to the next free model (`opencode.FREE_MODELS`), and the reply says which one answered.
- Runs start from the repository's root (they read `AGENTS.md` and find `.agents/skills/` through the `skill` tool) with `read`, `glob` and `skill` allowed, `edit` only on the learner folder and `content/private/`, and the web only for the skills that read it. No shell: the app runs the `oknos` steps around the run, as for Codex and Copilot, with the fix round through `--session`. OpenCode runs only when chosen for runs, and a scheduled run never uses it unless named (`oknos run --agent opencode`): a free model's limit is unpublished.
- The environment loses every `*_API_KEY` (and AWS's keys): OpenCode would otherwise offer, for example, `openai/…` billed per token to a key it finds there. A learner who wants a paid model signs in inside OpenCode (`opencode auth login`). `OPENCODE_DISABLE_AUTOUPDATE` and `OPENCODE_DISABLE_CLAUDE_CODE` are set too.
- Models: `opencode/hy4-flash-free` by default (the best Greek of the free ones tried); `opencode/deepseek-v4.1-flash-free` after it. The free models' limit (`provider.free-limit`, HTTP 429, with a `retryAfterMs` of hours) comes and goes: on 2026-12-06, on a day other sessions used OpenCode too, a request of 16k tokens was refused and one of 53k a moment later was answered. So a run stopped by it goes on in the same session (`--session`, "go on from where you stopped"), at most twice: on the same model, then on the other free one; the chat hands the turn once to the other free model.
- Usage: each `step_finish`'s tokens and cost; basis `free` on a free model, else `opencode` (OpenCode's own figure: 0 on a plan's sign-in, a real price on an API key).

The tests stand in for `opencode` (`tests/test_opencode.py`, `tests/test_chat.py`, `tests/test_agent_features.py`). Live on 2026-12-06 (a throwaway learner folder outside the repository): two chat turns on `hy4-flash-free` through `chat._opencode` (the second went on in the same session, cost 0), and a `mark` run with nothing to mark through `scheduling.execute`: its first call hit the free limit, the run went on in the same session and ended ok in 0.5 minutes with a Turkish summary, nothing written outside the learner folder, cost 0.
