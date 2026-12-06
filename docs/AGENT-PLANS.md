# What your agent's plan can do for Oknos

Oknos's daily study needs no agent. The agent prepares tomorrow's exercises, marks writing, checks exam dates, answers in the chat beside the app, and writes podcast scripts. That work runs on the learner's own agent and plan: Claude Code, Codex, Antigravity, GitHub Copilot or OpenCode. This page says what each plan allows, and how far that goes for Oknos. It covers the free plan, the cheapest paid plan, and which model costs what for each kind of work.

- **Plans and prices** come only from the vendors' own pages, read on **2026-12-06**. They change often: the date matters.
- **What Oknos uses** comes from the maintainer's own runs, counted by the app (`learner/usage.jsonl`, Settings → This computer → "What your agents cost").
- **Every figure marked *estimate*** is ours. It is worked out from those two sources, not stated by any vendor.

## The short answer

| If you install… | On the free plan | The cheapest paid plan that runs Oknos every day |
|---|---|---|
| **Claude Code** | Not available. Claude Free does not include Claude Code. | **Claude Pro**, $20 a month. *Estimate:* a daily prep every day fits, on Sonnet or Haiku 5.5. |
| **Codex** | Unclear. OpenAI's pages disagree on whether the CLI is in Free and Go. | **ChatGPT Plus**, $20 a month. *Estimate:* a daily prep every day fits, on Sol or Terra. |
| **Antigravity** | Yes, with a small weekly quota on one model (Gemini 4 Hydrogen). *Estimate:* chat and an occasional run, not a daily prep. | **Google AI Pro**, $19.99 a month (quota refreshed every five hours). |
| **GitHub Copilot** | Yes, with an unstated monthly allowance of AI credits and automatic model choice. *Estimate:* runs are cheap on its small model, but the allowance is not published. | **Copilot Pro**, $10 a month (1,500 AI credits). *Estimate:* a daily prep every day on a small model; about 6 a month on Claude Haiku. |
| **OpenCode** | Yes, with no account at all: OpenCode Zen's free models, each with its own unpublished limit. *Estimate:* the chat and a short run, not a daily prep. | **OpenCode Go**, $10 a month, or a model on a plan you already have (ChatGPT, Copilot), signed in inside OpenCode. |

What to tell a new learner:

- **Codex or Claude Code on a $20 plan** is the simple, safe choice for a daily prep every evening.
- **On no budget at all,** install **GitHub Copilot** (free, CLI included), **Antigravity** (free, CLI included) or **OpenCode** (free models, no account needed). Use them for the chat and for a run now and then: a check-in, marking a piece of writing.
- **Leave the daily prep off** on a free plan, or run it a few times a week. The app works without it: the books, the reviews and the open packs are all there.

## What Oknos's agent work costs, measured

These are the maintainer's runs from 2026-11-20 to 2026-12-06. They were all on Claude Code with **Opus 5 (1M context)**, the model it chose by default, on a **Claude Max** plan.

**Why Opus 5 and not Opus 5.5** (found 2026-12-07): Oknos's runs and chat use the command-line Claude Code (`~/.local/bin/claude.exe`), not the copy inside the Claude desktop app. On this machine the command-line one had stayed at 2.1.233 while the desktop app's was 2.1.335. Version 2.1.233 does not know Opus 5.5: its default and its `opus` alias both meant Opus 5, and `--model claude-opus-5-5` was refused ("2.1.280 or newer is required"). It was updated to 2.1.337 the same day; since then the default and `claude-opus-5-5` both run Opus 5.5. **Every Opus figure on this page is Opus 5.** The Opus 5.5 figures are estimates on the same token counts, not measurements; the maintainer chose not to measure again.

- **What the dollars mean:** Claude Code's own `total_cost_usd`. That is what the same tokens would cost at Anthropic's API prices. **On Max nothing was billed per token.** The plan's limits are what got used up.
- **Measured vs estimated:** runs before 2 December were logged as plain text, so their cost is estimated from their minutes.

| Work | Runs | Minutes each | Turns | Tokens each (output / context read again / context written) | API-equivalent each |
|---|---|---|---|---|---|
| Daily prep (`daily-prep`) | 5 measured, 9 estimated | 21–42 (avg 31) | 65–110 | 85k / 13.5M / 300k | $8.70–16.10 (avg $11.90) |
| Exam dates (`watch`) | 1 measured, 2 estimated | 4 | 27 | 12k / 1.5M / 109k | $4.00 |
| Check-in (`coach`) | 1 | 20 | 83 | 79k / 12.7M / 243k | $10.70 |
| **All runs, 17 days** | 18 | | | | **≈ $143, ≈ $8.40 a day** |

**Where the money goes.**

- What a run writes is small: about 85k output tokens.
- The expense is the context read again on every turn: 13.5 million cached tokens over about 90 turns. The context starts at about 58k tokens, mostly `AGENTS.md` (71 KB), and grows to about 150k on average.
- So the bill follows the number of turns times the size of the context, more than how much it writes. A shorter run, a smaller start, or a cheaper model all cut it.

**Measured on other agents, smaller runs** (from `docs/DEVELOPING.md`):

- **Copilot:** a marking run with nothing to mark took 0.4 minutes and 1.17 AI credits (on Copilot Free's automatic model, MAI Code 2 Flash).
- **Antigravity:** a tutor-save run with nothing to save took 0.9 minutes and **7% of the free weekly quota**. Short probes of 15–25k tokens took about 2% each.
- **Codex:** no run measured yet.
- **OpenCode:** two chat turns on Hy4 flash Free cost nothing (1,671 and 316 input tokens, the second reading 1,536 from the cache).

**Not measured yet: the chat.** No chat turn was counted before 2026-12-06. From now on each turn has its own line. *Estimate* until then: a chat turn on Claude Code with Sonnet costs a few cents to about $0.20, API-equivalent. The first turn of a thread costs most, because it writes the context to the cache.

**The voice chat** is priced by OpenAI: "Voice in Desktop uses your existing Codex usage budget at $0.05 per minute" ([Codex pricing](https://learn.chatgpt.com/docs/pricing)). That page names the desktop app, not the `codex app-server` route Oknos uses. We assume the same rate and count it as $0.05 a minute.

## Which model for which work

The same work at each model's API price, *estimated* by putting the measured token counts of the Opus runs through each model's price. In practice the turns and tokens would differ, and a smaller model may take more turns or do the work less well. The dollars are API prices per run, a way to compare models; on a subscription they show only how hard the plan's limits are used.

| Model (price per million: input / cache read / output) | Daily prep | Exam dates | Check-in |
|---|---|---|---|
| Claude Opus 5 (Claude Code's own figure, measured) | $11.90 | $4.00 | $10.70 |
| Claude Opus 5.5 ($4 / $0.20 / $20) | $6.80 | $1.40 | $6.05 |
| **Claude Sonnet 5.5** ($2 / $0.10 / $10) | **$3.40** | $0.70 | $3.00 |
| **Claude Haiku 5.5** ($0.10 / $0.01 / $0.50 up to 100k tokens a prompt; $0.50 / $2.50 above it) | **$0.24–1.19** | **$0.04–0.21** | $0.21–1.07 |
| Claude Haiku 4.5 ($1 / $0.10 / $5) | $2.40 | $0.40 | $2.15 |
| OpenAI gpt-6.1-sol ($2 / $0.10 / $10) | $2.95 | $0.54 | $2.66 |
| **OpenAI gpt-6.1-terra** ($1 / $0.05 / $5) | **$1.48** | $0.27 | $1.33 |
| OpenAI gpt-6-luna ($0.10 / $0.01 / $0.50) | $0.22 | **$0.03** | $0.20 |
| Gemini 4 Hydrogen ($1.50 / $0.075 / $7.50) | $2.10 | $0.36 | $1.90 |
| Copilot's MAI Code 2 Flash ($0.05 / $0.005 / $0.25, promotional) | $0.10 | $0.02 | $0.10 |

Sources: [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing), [OpenAI API pricing](https://developers.openai.com/api/docs/pricing), [Gemini API pricing](https://aistudio.google.com/docs/pricing), [Copilot models and pricing](https://docs.github.com/en/copilot/reference/copilot-billing/models-and-pricing). Cache writes are priced at the one-hour rate where a price list gives one.

**Haiku 5.5 is a range** because its price rises five-fold for a prompt over 100k tokens. A daily prep's context starts near 58k and averages about 150k, so most of its turns would pay the higher rate unless runs are made shorter. Above 100k the page gives input and output only ($0.50 / $2.50); for the cache we assumed Anthropic's usual ratios (a cache read a tenth of input, a one-hour write twice it). The low end is every turn under 100k, the high end every turn over it. Even the high end is a tenth of what Opus 5 cost, and a third of Sonnet 5.5.

**Our recommendation, by kind of work** (*estimate*, untested on most of these models):

- **Daily prep, check-in, marking, a podcast script, capture.** These write and judge Greek, so they need a strong model. Use **Sonnet 5.5** on Claude Code; on the same token counts it costs about a quarter of what Opus 5 costs. On Codex, use **Terra**, or Sol for the best Greek.
  - **Claude Haiku 5.5** costs a tenth of Haiku 4.5 per token. Tried on 2026-12-06 (below), its daily prep cost $0.03 but its exercises had wrong answer keys and one taught the wrong case: not for exercises. **Sonnet 5.5** was the best of the three and is Oknos's default for runs.
  - Opus 5 or 5.5 is best kept for writing chapters (maintainer work, not a learner's).
  - Luna and MAI Code 2 Flash are cheap enough for a daily prep, but nobody has checked their Greek. Try one, then look at the items before trusting it.
- **Exam dates (`watch`)** reads official pages and copies dates. A small model is enough: **Haiku 5.5**, **Luna**, or Copilot's default. Better still, run no agent at all until a page changes (see below).
- **The chat:** Sonnet, the app's default for Claude Code. Use Haiku 5.5 for quick word questions.
- **A level test or a mock exam** is made rarely and must be right. Use the strongest model the plan has.

Oknos lets the learner choose the chat's model and, since 2026-12-06, the model for runs (Settings → Agents: `runs.model`, Sonnet 5.5 by default, and `runs.model_light`, Haiku 5.5 for the exam-dates check); exams use Opus 5.5. See "What was changed to cut the cost" below.

## Each agent's plans, from the official pages (read 2026-12-06)

### Claude Code (Anthropic)

- **Free: no Claude Code.**
  - "The free claude.ai plan does not include Claude Code access" ([setup](https://code.claude.com/docs/en/setup)).
  - [claude.com/pricing](https://claude.com/pricing) marks Claude Code "No" for Free.
- **Pro:** $20 a month, or $17 a month billed yearly. "More usage than Free" every five hours and every week. Opus, Sonnet and Haiku.
- **Max:** $100 a month, "5x Pro usage". **Ultra:** $200 a month, "10x Pro usage every week".
- **Limits:** none is given in messages or tokens, only multiples of Pro. All use of Claude and Claude Code counts toward the same five-hour and weekly limits ([support article](https://support.claude.com/en/articles/11145838)).
- **Default model:** Opus 5.5 on Pro, Max, Ultra and the API ([model config](https://code.claude.com/docs/en/model-config)). The 1M-context models need usage credits on Pro.
- **Headless runs.** `claude -p` is documented "for scripts and CI/CD" and for "a scheduled job" ([headless](https://code.claude.com/docs/en/headless)).
  - The [legal page](https://code.claude.com/docs/en/legal-and-compliance) says an end user may sign in to the unmodified Claude Code binary with their own subscription. That is what Oknos does: it starts the learner's own `claude`, on the learner's own sign-in.
  - Subscription limits "assume ordinary, individual usage". The consumer terms forbid automated access unless Anthropic "otherwise explicitly permit[s] it"; we read the documented `-p` mode as that permission, but nothing official names a nightly scheduled run on Pro.
  - **To watch:** the docs say `--bare` "will become the default for `-p` in a future release". `--bare` does not use the subscription sign-in, so when that happens Oknos's runs will need a flag to keep using it.
- ***Estimate* for Oknos on Pro.**
  - The maintainer's Max plan carried a daily prep on Opus every evening alongside full-time development, with no limit hit in two weeks.
  - Pro has a fifth of Max's usage. On Sonnet a daily prep uses about a quarter of what it does on Opus, and on Haiku 5.5 a tenth or less, so **a daily prep every day, a weekly `watch` and some chat should fit Pro**.
  - A day of heavy chat or a long check-in may meet the five-hour limit. The runs simply fail and say so; nothing is charged.

### Codex (OpenAI)

- **Free and Go: unclear for the CLI.**
  - The [help article](https://help.openai.com/en/articles/11369540) says "Codex is included across ChatGPT plans, including Free and Go" and lists the CLI among the ways to sign in.
  - The [pricing page](https://learn.chatgpt.com/docs/pricing) gives Free ($0) and Go ($8 a month) only GPT-6 Luna "in the desktop app", with no numbers, and first lists the CLI for Plus.
  - Try `codex exec` once on a Free account before promising anything.
- **Plus:** $20 a month. Local messages every five hours, by model (OpenAI's own estimates): Sol 15–180, Terra 35–285, Luna 350–3,000. "Weekly limits may also apply." Extra use can be bought as ChatGPT credits.
- **Pro:** $100, $200 or $500 a month, "no five-hour limit".
- **Default model:** "a recommended model". The CLI page's picture shows `gpt-6.1-sol`, and OpenAI's advice for Free and Go is GPT-6 Luna. Codex's `--json` output reports tokens but not the model, so Oknos prices Codex runs at gpt-6.1-sol's API price and labels them "our estimate".
- **Headless runs.** `codex exec` "reuses saved CLI authentication" and is meant for "scheduled jobs" among others ([non-interactive mode](https://learn.chatgpt.com/docs/non-interactive-mode)).
  - The warning against signing in with ChatGPT "for public or open-source repositories" is about CI runners sharing `auth.json`. It does not cover a learner's own computer.
- ***Estimate* for Oknos on Plus.**
  - A daily prep is one `codex exec` call, plus one fix round when the app's checks find a problem. That is one or two messages, but long ones, so count it at the low end of each range.
  - **A daily prep every day fits Plus on Sol or Terra.** It leaves the rest of the five-hour window for chat and a run or two.
  - The weekly limit is not published, so a learner who also codes with Codex may meet it.

### Antigravity (Google)

- **Free: yes, the CLI included.**
  - The Individual tier at $0 has a "Baseline agent quota refreshed weekly" across "the Antigravity app, CLI, IDE extensions, and Python SDK" ([pricing](https://antigravity.google/pricing)).
  - The model is **Gemini 4 Hydrogen only** ([models](https://antigravity.google/docs/models/)). No numbers are published for any plan.
- **Google AI Pro:** $19.99 a month. The quota refreshes "every five hours until the weekly limit is reached", and Gemini 4 Neon and Carbon are added. Claude Sonnet and Opus 5.5 come only with a paid (not trial) plan ([plans](https://antigravity.google/docs/plans), [Google One](https://gemini.google/us/subscriptions/)).
- **AI Ultra:** $99.99 or $199.99 a month.
- **Headless runs:** allowed in so many words. The terms permit "using the Antigravity CLI in headless mode" ([terms](https://antigravity.google/terms/) §6, [FAQ](https://antigravity.google/docs/faq/)).
- ***Estimate* for Oknos on Free**, from the maintainer's probes: 1% of the week is very roughly 10–15k tokens, so the week is about 1–1.5 million.
  - **A daily prep is not possible:** one would take far more than a week's quota.
  - About **50–100 chat turns a week** (1–2% each).
  - **A few small runs:** marking one piece of writing, saving a chat's words (7% for an empty one).
  - Runs on Antigravity are marked experimental in Oknos.

### GitHub Copilot

- **Free: yes, the CLI included.**
  - "All plans include Copilot CLI" ([plans](https://docs.github.com/en/copilot/get-started/plans)).
  - Models are chosen automatically: "access to models is available through auto model selection only". The maintainer's Free account got MAI Code 2 Flash.
  - The monthly allowance of AI credits is not stated on any official page.
- **Pro:** $10 a month, 1,500 AI credits ($15). **Pro+:** $39 a month, 7,000 credits, with premium models including Opus.
- **Credits:** 1 AI credit = $0.01, spent per token at each model's rate ([models and pricing](https://docs.github.com/en/copilot/reference/copilot-billing/models-and-pricing)). They reset on the first of each month and do not carry over.
- **Headless runs:** `copilot -p` is documented for scripts and CI ([run programmatically](https://docs.github.com/en/copilot/how-tos/copilot-cli/automate-copilot-cli/run-cli-programmatically)).
- **Oknos's own limits on Copilot:**
  - It caps a run at 300 credits and a chat turn at 30.
  - A run's line in "What your agents cost" is in real credits, not an estimate.
- ***Estimate* for Oknos.**
  - On MAI Code 2 Flash a daily prep's tokens cost about 10 credits. Even a small free allowance could carry one most days, but that model's Greek is untried.
  - On Copilot Pro with Claude Haiku 4.5 (about 240 credits a prep), 1,500 credits make **about 6 daily preps a month**. With a small model, a daily prep every day.

### OpenCode

- **Free: yes, with no account.** OpenCode's own service, Zen, offers free models ([Zen](https://opencode.ai/docs/zen)): on 2026-12-06 among them DeepSeek V4.1 Flash Free, Hy4 flash Free, MiMo V2.6 Flash Free, Nemotron 3.5 Lightning and Super VL Free, Big Pickle and a few alphas, most "free for a limited time". They work only in OpenCode itself.
  - **Limits:** not published. Each free model has its own: on 2026-12-06 one answered `provider.free-limit` after about 20 short probes (other OpenCode use on the same computer that day may have counted), with a wait of about 3.3 hours; the others went on answering.
  - **What is kept:** the docs say Zen's providers keep nothing and train on nothing, except some free models (Big Pickle, Flint 40B Free and the Nemotron trial among them). Oknos suggests only Hy4 flash Free and DeepSeek V4.1 Flash Free, which are not among the exceptions, because the chat carries the learner's own words.
- **OpenCode Go:** $10 a month. **Zen's paid models:** pay as you go per million tokens, credits bought with a fee of 4.6% + $0.31.
- **Your own plans:** OpenCode can sign in to ChatGPT Plus or Pro ("usage counts against your plan, so these models show no cost") and to GitHub Copilot, or take a provider's API key. Oknos never signs in for the learner, and keeps API keys from the environment out of OpenCode's reach so nothing is billed by surprise. The maintainer keeps the ChatGPT plan for Codex.
- **Headless runs:** `opencode run` is documented to "submit a prompt without opening the interactive interface" ([CLI](https://opencode.ai/docs/cli)).
- ***Estimate* for Oknos on the free models:** the chat (a few thousand tokens a turn without `AGENTS.md`) and a short run (marking one piece of writing, saving a chat's words). **A daily prep is not advised:** 65–110 turns would likely meet a free model's limit. Their Greek: Hy4 flash Free was good on a first try, MiMo poor; nobody has checked them at length.

## Work that could run with no agent at all

Some of what the scheduled runs do is plain logic. Done by the app itself, it costs nothing and spares the agent's quota. Items 1, 2, 3 and 5 were built on 2026-12-06 (see the next section); 4 and 6 are still a list.

1. **Skip a daily prep that has nothing to do.** *Effort: small (half a day).*
   - Before starting the agent, the app can check what the skill already checks first.
   - If more than about 40 unseen coach items are waiting, the skill writes nothing anyway.
   - If the learner has been away three days or more, at most five items are written.
   - If nothing waits to be marked and the next podcast already exists, there is nothing else to do.
   - On those days the run need not start at all, which is the largest saving for the least work.
2. **`watch` only when a page changed.** *Effort: small (about a day).*
   - The app fetches the official pages listed in the blueprints and `exams/watch-sources.json`, keeps a fingerprint of their text, and starts the agent only when one changes.
   - Exam pages change a few times a year, so the weekly run (about $4 API-equivalent each time) would run a few times a year.
   - Reading the dates out of the pages without an agent (Greek text, PDFs, tables) is fragile. *Effort: medium to large; not advised.*
3. **The deterministic steps inside daily prep.** *Effort: small; mostly done already.*
   - `oknos report`, `validate`, `reload`, `voice build`, `podcast material next`, `podcast prune`, and transcribing recordings with a model already downloaded are all app commands.
   - Ran by the app before and after the agent (as it already does for Codex, Antigravity and Copilot), they spare the agent turns, and each turn re-reads the whole context.
4. **The home message "your feedback is ready".** *Effort: very small.* The app knows when feedback has arrived, so a run need not write `coach/message.json` for it.
5. **Rendering a podcast whose script exists,** and running the ElevenLabs queue. *Effort: none for the code (`oknos podcast render`, `podcast queue run`); small to schedule.* Neither needs an agent: only writing the script does.
6. **An exam with a yearly pattern but no announced date** (B1 in October). *Effort: very small.* The "date not announced yet" entry `watch` writes could come from the blueprint, with the agent needed only for real dates.

What needs an agent and will keep needing one:

- writing exercises and podcast scripts;
- marking writing and speaking;
- turning a captured letter or a class note into practice;
- the chat;
- making a plan from the record.

## What was changed to cut the cost, and how to undo it (2026-12-06)

The maintainer read the cost-reduction research and asked for all of it. Each change has a switch that gives the old way back, and the commits are named `Cost: …` (`git log --grep "^Cost:"`), so a change can also be reverted alone if the content gets worse. Anyone who notices weaker exercises, marking or podcasts after this date should start here.

**The baseline to compare against** (5 daily preps on Opus 5, 2026-12-02 to 06, measured; `oknos usage`): **$11.88 API-equivalent, 81 turns, 31 minutes** each. The context started at about 57k tokens and averaged 168k; 62% of the turns and 47% of the cost were steps the app can do. A weekly exam-dates check cost about $4 and found nothing new in 3 runs of 3.

| Change | What it does | Switch back | Expected effect (*estimate*) |
|---|---|---|---|
| **The app does the routine steps** (`src/oknos/runsteps.py`) | Before the run the app writes `oknos report --for <skill>`, the podcast material and episode list, and transcribes waiting recordings. After it, it validates (and `podcast check`s a new script), gives the agent one round of fixes in the same conversation (`--resume`), then reloads, builds the voice, renders a new episode within the free quotas and prunes. The agent gets no shell at all. | `runs.app_steps: false` (Settings → Agents, "The app does the routine steps"): Claude Code runs the steps itself, with the commands narrowed. | about 40 fewer turns and 40–45% less a daily prep |
| **A report for each skill** (`oknos report --for <skill>`) | The sections the skill reads, the curriculum cut to the current stage and the ones ahead, long lists capped: 36 KB for a daily prep instead of 113 KB read in pages. The skills name it too. | `oknos report` still prints everything. | 20–25%, overlapping the row above |
| **Only the due parts of a daily prep** | The app decides from the record whether exercises (and how many), marking, the personal episode and a chapter episode are due, and tells the agent to skip the rest (and not to read the podcast or mark skill on a day without them). When nothing is due, no agent starts. | Part of `runs.app_steps`. | 5–10%; a skipped run about 1 day in 14 |
| **A smaller start** | Runs get only the tools they use (`--tools Read,Grep,Glob,Write,Edit`, the web for the skills that read it), no MCP servers and no skills list. `AGENTS.md`'s 58 KB "Current state" moved to `docs/STATE.md`, which every session and run no longer reads on every turn. | Revert the commit. | first turn from about 57k to about 30–35k tokens |
| **Less thinking** | `--effort medium` for runs (`low` for the exam-dates check); mock exams and level tests keep the default. | `runs.effort: high` (Settings → Agents). | 8–10% and some minutes |
| **A model per kind of run** | `runs.model` for most runs (**Sonnet 5.5 by default**, after the comparison below), `runs.model_light` (Haiku 5.5 by default) for the exam-dates check; mock exams, level tests and the official papers ask for Opus by name (`claude-opus-5-5`; until 2026-12-07 they took Claude Code's default, which was Opus 5). The models are asked for by full name (`claude-sonnet-5-5`), with the alias as the fallback: Claude Code 2.1.233's aliases `sonnet` and `haiku` mean Sonnet 5 and Haiku 4.5. An older Claude Code that refuses the full name gets the alias, and `oknos health` says to run `claude update`. | `runs.model: opus` (Settings → Agents). | measured below |
| **The exam-dates gate** (`src/oknos/watchgate.py`) | A scheduled check fetches the official pages first and starts its agent only when one changed, the first time, or every five weeks. A check tapped in the app always runs. | `runs.watch_gate: false` (Settings → Agents). Deleting `learner/coach/watch-fingerprints.json` makes the next run a full one. | about $4 a week to a few runs a year |
| **Narrower commands** | With the old way switched back on, a run may start only the `oknos` subcommands a skill needs; `uv run oknos:*` had let a run rewrite the tracked schemas (`oknos schema`, 2026-12-03 and 06). | — | safety, not cost |

**Not changed:** how often the personal episode is made (the research's change 8, a product choice).

## Which model writes the exercises best (2026-12-06)

The same daily prep, with the changes above, on three copies of the maintainer's record (the same day, the same report; voice and podcast off; `learner/cmp/`, deleted after). Then Claude Opus reviewed the three sets **blind** (set A, B, C) against COACHING §5 and the skill: Greek, answer keys, translations, level and aim, usefulness.

| | Opus 5 (1M), Claude Code's default | **Sonnet 5.5** | Haiku 5.5 |
|---|---|---|---|
| Minutes | 9.0 | 1.7 | 2.4 |
| Turns | 16 | 10 | 10 |
| API-equivalent | $2.59 | **$0.70** | $0.03 |
| Items | 12 | 9 | 8 |
| Greek errors | 2 minor | 1–2 | 1, and 2 words above level |
| Wrong or ambiguous answer keys | 1 | 1 | 3 (one match item with many right answers) |
| Explanations | 5–9 sentences each, with several confident wrong claims | short and right | one teaches the wrong case |
| Errors per 10 items (reviewer) | about 9 | **about 5** | about 11 |
| Teaching value (reviewer, of 10) | 7 | **7.5** | 4 |
| Aim | the widest: a news text, a listening item, the best single item | the exact mistakes of the last three days | only the next lessons, behind an unread chapter |
| Verdict | ready after fixes that touch every item | **ready after small fixes** | not as it is |

Before these changes the same work took **31 minutes, 81 turns and $11.88** on Opus 5 (the average of five real runs). With them, Opus 5 took 9 minutes and $2.59. Its first turn read about 16k tokens of context instead of about 57k.

**So runs use Sonnet 5.5 by default.** It costs about a quarter of Opus 5 here (at Opus 5.5's lower price, estimated, about half), and its set was the most reliable. Haiku 5.5 is not good enough for exercises (wrong keys, a wrong rule taught) but stays the default for copying exam dates, which needs no Greek judgement. This is **one day's comparison of one run per model**: it says which model to start with, not that one is always better. The ⚑ reports on the coming days' coach items are the check, and `runs.model: opus` is the way back.

Opus's long explanations broke COACHING §5's "one or two sentences" with claims no one checks (for example that ποια and ποιο are "two letters apart"); the same reviewer flagged them. That is worth a line in the skill whichever model writes.

**How to check it worked:** the next scheduled preps' lines in `oknos usage` (Settings → This computer) against the baseline above: turns, minutes and dollars, and in the run's log no denied commands and no `oknos` command by the agent. **How to check nothing got worse:** the ⚑ "wrong" and "confusing" reports on coach items over the next two weeks, and the coach's notes.

## What was not confirmed

- Whether Codex's CLI works on ChatGPT Free and Go, and their limits.
- Codex's default model when signed in with ChatGPT.
- Any number for Claude Pro or Max limits, Antigravity's quotas, Copilot Free's monthly credits, or OpenCode's free models' limits.
- An official statement that unattended scheduled runs on a consumer subscription are fine. What exists is the documented headless modes and the terms quoted above.
- How Oknos's runs behave on Opus 5.5: the comparison's Opus leg ran on Opus 5 (an old command-line Claude Code, see the top of the page), and Opus 5.5 was not measured again. Its figures above are the same token counts at its price, not a measurement, and whether the blind ranking would change is not known.

Check this page again before relying on it: the vendors change plans and prices every few months. The figures from your own computer are in Settings → This computer → "What your agents cost", or `uv run oknos usage`.
