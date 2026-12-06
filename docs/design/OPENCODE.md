# OpenCode as a fifth agent (plan, 2026-12-06)

Status: **built on 2026-12-06** (`src/oknos/opencode.py`, `docs/DEVELOPING.md` "OpenCode"). The maintainer's answers to the open choices are at the end. Two things changed from the plan while building: OpenCode's model is one field, `opencode.model`, for its chat and its runs (the `runs.model` choices are Claude Code's), and a run stopped by a free model's limit, which turned out to come and go, goes on in the same session, at most twice.

OpenCode is an open-source coding agent with a terminal, a desktop app and a command-line program. Unlike the other four, it is not tied to one vendor's models: it talks to many providers, and its own service (OpenCode Zen) offers a few **free models that need no account and no key**. That makes it the first agent with which a learner with no subscription at all can use Oknos's chat and an occasional run.

Everything below was found on 2026-12-06 with **OpenCode 2.4.5** (the CLI bundled with the OpenCode desktop app, on Windows 11), from its own `--help`, its official docs (opencode.ai/docs, the V2 pages) and live probes in a throwaway folder outside the repository (`%TEMP%\oc-probe`: a small git repository with `AGENTS.md`, `learner/` holding a fake `secrets.env`, `content/private/`, `docs/` and a skill in `.agents/skills/`). No paid model was called; every probe used a free Zen model with the machine's `OPENAI_API_KEY` removed from the environment.

## What works and what does not

| Question | Answer | How we know |
|---|---|---|
| One-shot, non-interactive | `opencode run [message]`; the message may also come on **stdin** | probe |
| Streaming JSON | `--format json`: one JSON object per line, see "The events" | probe |
| Resume a conversation | `--session <id>` continues it; an unknown id **creates** a session with that id | probe (a second turn remembered the first) |
| Choose the model | `-m provider/model` (e.g. `opencode/hy4-flash-free`) | probe |
| Free models without a sign-in | yes: `opencode/*-free` and `opencode/big-pickle`, cost 0 | probe |
| Free limits | **per model, unpublished.** After about 20 short probes `deepseek-v4.1-flash-free` answered `provider.free-limit` (HTTP 429, retry after about 3.3 hours); the other free models still answered. Other OpenCode use on this computer the same day may have counted too | probe |
| Fences for one run without touching the learner's own config | yes: `OPENCODE_CONFIG_CONTENT` (a JSON config in the environment) **wins over** the project's `opencode.json`, `OPENCODE_CONFIG` and `OPENCODE_CONFIG_DIR` | probe, each with an allow-everything config |
| …but only with `--standalone` | **Critical.** By default `opencode run` hands the work to the user's shared background server (on Windows `127.0.0.1:28894`), which was started with its own environment: there the run's `OPENCODE_CONFIG_CONTENT` is ignored and a write outside was **allowed**. `--standalone` starts a private server for the call (about 5–7 s more) and the rules hold | probe |
| Writes only under `learner/` and `content/private/` | yes, by path rules on the `edit` action (covers write, edit, patch) | probe |
| Shell, web, MCP, subagents, images, code mode | each is an action; denied by one `*` rule, and a fully denied tool disappears from the model's list | probe |
| Reading `learner/secrets.env` refused | yes with a `read` rule, also for `..`, `.\`, upper case and a relative path | probe |
| `grep` fenced by path | **no.** `grep`'s resource is the search pattern, not the folder: a grep for `FAKE_KEY` in `learner/` printed the fake key although `read` of the file was denied. So `grep` must be denied outright | probe |
| Reads `AGENTS.md` | yes, from the project (and `CLAUDE.md` where a folder has no `AGENTS.md`); `OPENCODE_DISABLE_PROJECT_CONFIG=1` turns that off | probe (a marker rule in `AGENTS.md` was obeyed, and not with the switch) |
| Finds `.agents/skills/` | yes (also `.claude/skills/`), through its `skill` tool | probe |
| Usage and cost | each `step_finish` event carries `tokens` (input, output, reasoning, cache read/write) and `cost` in dollars; `opencode session export <id>` and `opencode stats --json` give totals | probe |
| Greek | on the free models: **Hy4 flash Free** good (a Turkish explanation of a tense error, right correction), **Nemotron 3.5 Super VL Free** fair (one typo), **MiMo V2.6 Flash Free** poor (garbled), **DeepSeek V4.1 Flash Free** fine in English (its Greek not tried before its limit) | one probe each; not a real test of Greek |
| Voice | none headless; the voice chat stays on Codex | |

### The rules, as they behave

OpenCode V2 rules are a list of `{"action", "resource", "effect"}` with effect `allow`, `deny` or `ask`; **the last rule that matches wins** (not the most specific); `*` matches across folders; no matching rule means `ask`. OpenCode's own defaults allow everything (only `*.env` reads ask), so every fence must come from Oknos's rules, and they start with a deny of everything.

- A path **inside the working folder** is matched as a relative path (`learner/*`); an absolute path in a rule did **not** match it. A path **outside** it needs an `external_directory` rule as well as the `edit` rule, and is matched absolutely (both `C:/…/*` and `C:\…\*` worked).
- Denied calls fail with `Permission denied: edit` (or `read`, `grep`, `external_directory`) and the run goes on.
- `opencode_worktree_remove` stays in the tool list, but is refused as an `edit` (probe: a real worktree survived).
- In `run`, an `ask` is never reached with a deny-everything first rule. What a non-interactive run does with an `ask` is not documented and was not needed.

### The events (`--format json`)

Every line has `type`, `timestamp` and `sessionID`; most have a `part`:

- `step_start`;
- `text`: `part.text`, the **whole** text of a part (no word-by-word deltas: the chat shows each paragraph at once, not letter by letter);
- `tool_use`: `part.tool` (`read`, `write`, `edit`, `glob`, `skill`, `webfetch`, …), `part.state.status` (`completed` or `error`), `state.input` (`path`, `pattern`, `url`, `content`), `state.output` or `state.error`;
- `step_finish`: `part.reason` (`tool-calls`, `stop`), `part.cost` (dollars) and `part.tokens` (`input`, `output`, `reasoning`, `cache.read`, `cache.write`);
- `error`: `error.type` (e.g. `provider.free-limit`), `error.message`, `retryAfterMs`; the program then exits with 1.

The events do not name the model; Oknos always passes `-m`, so it knows.

### Where things live

- The program: the desktop app's CLI is `%LOCALAPPDATA%\Programs\ai.opencode.desktop\resources\opencode-cli.exe`, with a shim `opencode.cmd` (and a bash `opencode`) in `~\bin`. Through a `.cmd` a multi-line argument breaks and Stop would kill only `cmd.exe`, so Oknos looks for the real `.exe` first and passes the prompt on stdin. The npm package (`opencode-ai`) and the V2 installer put it elsewhere; `find_agent` checks those too.
- Config `~\.config\opencode\`, data and sessions `~\.local\share\opencode\opencode.db`, logs `~\.local\share\opencode\log\` (`opencode debug paths`).
- Sign-ins: `opencode auth list` (never `auth export`, which prints secrets). On this computer: none, but it sees `OPENAI_API_KEY` in the environment (the machine's, not Oknos's), and a model under `openai/` would be **billed per token** to it. Oknos therefore removes the paid API keys from OpenCode's environment, as it does `GEMINI_API_KEY` for Antigravity.
- Every chat and run is a session in the learner's own OpenCode history. Runs are made with `--archived` so they stay out of the lists; chats are not, so the learner can go on in a terminal with `opencode -s <id>`.

## The design

### The chat (reads only)

`opencode run --standalone --format json -m <model> [--session <id>]`, the message on stdin, from the repository's root (so it may read the content to check something), with:

- `OPENCODE_CONFIG_CONTENT`: deny `*`; allow `read` and `glob`; deny `read` of `learner/secrets.env` and `*secrets.env`. So no write, edit, shell, grep, web, skill, subagent or MCP. (If the learner folder is outside the repository, nothing in it is readable at all: `external_directory` stays denied.)
- `OPENCODE_DISABLE_PROJECT_CONFIG=1` and `OPENCODE_DISABLE_CLAUDE_CODE=1`: `AGENTS.md` (71 KB) and the maintainer's Claude files are not read into every turn, which would spend a free model's allowance. The first turn carries the chat's own rules, as for Copilot.
- `OPENCODE_DISABLE_AUTOUPDATE=1`, and the paid keys removed from the environment.
- Thread ↔ session: the first event's `sessionID` is kept in the thread; later turns pass `--session`. "Go on in a terminal": `opencode -s <id>`.
- Replies: `text` events go out as text, `tool_use` as a tool line (`Read: COACHING.md`), the last `text` is the reply.
- Errors: `provider.free-limit` → "the limit" message; when the model is a free one, the turn is tried **once** on the next free model in the recommended list, and the reply says which model answered.

### Runs (writes only in the learner folder and `content/private/`)

`opencode run --standalone --archived --format json -m <model>`, the prompt on stdin, from the repository's root (it reads `AGENTS.md` and finds the skills, as Claude Code and Copilot runs do), with `OPENCODE_CONFIG_CONTENT`:

```json
{"permissions": [
  {"action": "*", "resource": "*", "effect": "deny"},
  {"action": "read", "resource": "*", "effect": "allow"},
  {"action": "glob", "resource": "*", "effect": "allow"},
  {"action": "skill", "resource": "*", "effect": "allow"},
  {"action": "edit", "resource": "learner/*", "effect": "allow"},
  {"action": "edit", "resource": "content/private/*", "effect": "allow"},
  {"action": "read", "resource": "learner/secrets.env", "effect": "deny"},
  {"action": "read", "resource": "*secrets.env", "effect": "deny"}
]}
```

plus `webfetch` and `websearch` allowed only for the skills that read the web (`ONLINE`), and, for a learner folder outside the repository, `external_directory` and `edit` allowed on its absolute path. No shell and no grep: the app does the `oknos` steps around the run exactly as for Codex, Antigravity and Copilot (`codex_prepare` before, `codex_check` after, one fix round with `--session <id>`, then `reload`). Denied calls are collected from `tool_use` errors into the run's `denied`. As a second line of defence the app compares `git status` before and after, as for Antigravity (`outside_writes`): cheap, and it covers a fence OpenCode might change in a later version.

**Which agent runs:** OpenCode runs only when the learner chooses it for runs (Settings → Agents), like Copilot; a scheduled run never uses it unless named (`oknos run --agent opencode`), like Antigravity, because a free model's limit is unpublished and a daily prep is 65–110 turns. The confirm sheet and the Coach screen say which model runs and, for a free one, that a long run may stop at its limit.

### Settings → Agents

- `opencode` joins the choices for the chat and for runs (`chat.AGENTS`), named "OpenCode".
- A new field, **OpenCode's model** (`opencode.model` in the profile), a list: the recommended free models first (marked free), then what `opencode models` lists for the providers the learner has signed in to (read once when the Agents tab opens; the agents check already takes a second). Default `opencode/hy4-flash-free`.
- A note under it: free models need no account; what you type in the chat goes to OpenCode's service and the model's provider; a paid model is billed by its provider; sign-ins are made in OpenCode itself (`opencode auth login`), never in Oknos.

### What is counted (`usage.py`)

`measure` learns the `step_finish` events: tokens summed into the usual four (input, output, cache read, cache write; reasoning added to output) and `cost` summed into `usd`. `turns` is the number of steps. The model is the `-m` Oknos passed. `BASIS["opencode"] = "opencode"`: OpenCode's own figure, which is 0 on a free model and on a ChatGPT or Copilot sign-in ("usage counts against your plan, so these models show no cost") and a real price on an API key. The Settings table says "free model" when the model ends in `-free` or is `big-pickle`.

### Which models to recommend (free first)

1. **`opencode/hy4-flash-free`**: the best Greek of the free ones tried, and zero retention per OpenCode's docs. The default for the chat and for short runs.
2. **`opencode/deepseek-v4.1-flash-free`**: zero retention per the docs; the fallback when Hy4 is at its limit.
3. Not recommended: MiMo V2.6 Flash Free (garbled Turkish), and Big Pickle, Flint 40B Free and the Nemotron models, whose providers may keep or train on what is sent (the docs' exceptions), because the chat carries the learner's own words.
4. For the daily prep and other long runs: a model on a plan the learner already pays for, signed in inside OpenCode: **ChatGPT Plus/Pro** ("Sign in with ChatGPT", counted against the plan, like Codex) or **GitHub Copilot** (device sign-in). Not tried here: both need the maintainer's own sign-in. Anthropic has no sign-in in OpenCode except "Claude Agent", which runs Claude Code itself, so a Claude learner should simply choose Claude Code.

The free models' list and terms change ("free for a limited time"); the zero-retention statements above are from the docs' summary as read on 2026-12-06 and must be re-read word for word before the build quotes them.

## Files the build will touch

**Built against the new run machinery.** The cost-tracking work (landing on `main` on 2026-12-06) rewrites `execute` around `runsteps.py` and `watchgate.py`: every agent gets the app's `oknos` steps, one shared fix round and the daily-prep and watch gates; `codex_prepare`, `codex_check` and `_oknos` move to `runsteps.py`; `agent_command` gains `--tools`, `--model`, `--effort`; `settings.py` gains `runs.model`, `runs.model_light`, `runs.effort`, `runs.app_steps` and `runs.watch_gate`; `AGENTS.md`'s "Current state" moves to `docs/STATE.md`. OpenCode's runs plug into that path the way Codex and Copilot will, never into the old `codex_prepare` / `codex_check`. OpenCode's run model then comes from `runs.model` (and `runs.model_light`) when the runs' agent is OpenCode, so the separate `opencode.model` field is for the chat only, or is dropped if `chat.model` is widened to every agent. The chat part (`chat.py`, untouched by that work) is built first; `scheduling.py` and `settings.py` wait until it has landed, then the branch is rebased on `main`.

- `src/oknos/scheduling.py` (and `runsteps.py` where it names agents): `AGENTS` gains `opencode`; `find_agent` (the desktop app's `.exe`, the V2 installer's and npm's places, `.exe` before `.cmd`); `opencode_config(online)`, `opencode_env()`, `agent_command`; in the run: the prompt on stdin, `outside_writes`, the denied calls, the reply and failures from the events, the fix round through `--session`; `activity` and an `opencode_label`; `runs_agent` (only when chosen, never scheduled unless named).
- `src/oknos/chat.py`: `NAMES`, `RESUME`, `_opencode` (the turn), `opencode_chat_config()`, the free-limit fallback, the error kinds.
- `src/oknos/usage.py`: `step_finish` in `measure`, `BASIS`.
- `src/oknos/settings.py`: `opencode.model`, and the model list in `status`.
- `src/oknos/actions.py`, `src/oknos/server.py`, `src/oknos/cli.py`: the agent lists and messages (`--agent opencode`), the confirm sheet's line on free limits.
- `web/app.js`, `web/coach.js`, `web/chat.js` and the TR/EN strings: the name, the model field and its note, the plan line on the Coach screen.
- Tests (in the style of the Copilot ones, with a stand-in for `opencode`): `tests/test_agent_features.py` (the run's command and rules, stdin, the steps and the fix round, denied calls, an archived session, never scheduled unless named), `tests/test_chat.py` (read-only rules, the session kept and resumed, the free-limit fallback once, the paid keys removed), `tests/test_settings.py` (the new field), `tests/test_usage.py` (`step_finish` tokens and cost), and a unit test that the rules deny `grep`, `shell` and `*` first and allow `edit` only on the two folders.
- Docs: `docs/DEVELOPING.md` ("OpenCode", with these probes), `docs/AGENT-PLANS.md` (OpenCode's plans: free Zen models, OpenCode Go at $10 a month, sign-ins), `docs/STATE.md` (the state paragraph, which moves there from `AGENTS.md`), `AGENTS.md` (the agents list and "Also runs with"), `README.md`'s "Also runs with" row, `CHANGELOG.md` `[Unreleased]`.
- Live once in stage 2: a chat turn and a second turn that remembers, and a `tutor-save` or `mark` run with nothing to do, on a throwaway learner and another port (never 8642).

## Open choices for the maintainer

Answered on 2026-12-06: (1) yes; (2) the default model was left to the build: Hy4 flash Free, with other sessions using OpenCode the same day, so limits were expected; (3) scheduled runs never use OpenCode unless named; (4) runs read `AGENTS.md`; (5) no ChatGPT sign-in in OpenCode: the ChatGPT plan stays with Codex.

The questions as they were asked:

1. **Go ahead with OpenCode for the chat and for runs**, fenced as above?
2. **The default model:** `opencode/hy4-flash-free` (recommended), or another?
3. **Scheduled runs:** never unless named (recommended, as for Antigravity), or allowed when chosen for runs?
4. **`AGENTS.md` in runs:** read it (recommended: the same as the other agents, the skills lean on it) or leave it out to spare a free model's allowance (about 18k tokens on every turn)?
5. **Your own sign-in:** should the build also try OpenCode with your ChatGPT Plus or Copilot account? That needs you to sign in once in OpenCode (`opencode auth login`), and it spends that plan's allowance, not money.
