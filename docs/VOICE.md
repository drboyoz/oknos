# The Greek voice

Oknos reads Greek aloud from **clips made ahead of time**. The app knows what it will say (words, example sentences, dialogue lines, listening passages, every word you can tap), so each text is made once, by the first voice service in your list that works, and kept in `learner/voice/`. Anything without a clip (a word the coach added today) is read by your browser's own voice, as before. In the app, **Settings → Voice** (`?settings=voice`) is where you can hear each service, see what it costs and change the order.

The open content comes with its clips already made (below), so a fresh clone sounds good with no key at all. The private book and the coach's own items are spoken by your own service, on your own computer. Only the Greek text goes to a voice service, never your answers, your writing or your progress.

## Clips shipped with the open content

Every text of the open packs (`content/open/`, the open book included) has a clip in `content/open-voice/`: 2,206 clips, about 34,000 characters, about 16 MB in the repository (7 KB a clip on average). They are made with **Google Chirp 3 HD**, Kore for the narrator and female speakers and Orus for male ones, the voice of the published films: Google's Cloud terms let its audio be used in applications, while Azure's free tier and edge-tts do not. Licence CC BY-SA 4.0, like the texts (`content/open-voice/README.md`).

The app looks for a clip in this order:

1. `learner/voice/`, your own clips;
2. `content/open-voice/`, the shipped ones (the same file names: role and text);
3. none: your browser's voice reads the text.

`oknos voice status` counts the shipped clips with your own. `oknos voice build` does not remake a shipped clip when your first ready service is Google (it would be the same voice) or when no service is set up. When your first service has other voices (Azure, edge, OpenAI), it makes those texts too, so each speaker keeps one voice across the open content and the book; your clip then wins over the shipped one.

After a change to the open content's Greek, the maintainer remakes what is missing. Until then the browser's voice reads the new text, and `oknos validate content/open` (also in CI) prints a note, not a failure; the tests check only that the shipped clips and `index.json` agree:

```
uv run python scripts/ship_voice.py --check                       # what is missing or stale
uv run python scripts/ship_voice.py --secrets learner/secrets.env # make the missing clips (Google key, Chirp 3 HD)
uv run python scripts/ship_voice.py --secrets learner/secrets.env --provider gemini  # with Gemini TTS instead
uv run python scripts/ship_voice.py --secrets learner/secrets.env --prune  # and delete unused ones
```

**Published audio is Google's, a learner's own may be anyone's (2026-11-26).** The maintainer's rule: everything the repo ships is made by a Google voice, their own clips, podcasts and the films' `voice-local/` by ElevenLabs v4. The shipped clips stay Chirp 3 HD (no daily limit, so the whole open content takes an hour; Gemini's 100 requests a day would take weeks, and its gain was measured on long dialogue, not single words); the films' `voice/` is Gemini TTS, as would be any published podcast. Only a service whose terms let its audio be published may make shipped audio (`publishable` in `voice.py`: Google's). ElevenLabs' use policy forbids passing its output on under terms more permissive than its own, which CC BY-SA would do, and forbids training models on it; Azure's free tier gives output rights to the paid tier only; edge-tts is unofficial. `index.json` names who made each clip (`p`; absent means Chirp), the films' `voice/made_with.json` likewise, and `oknos guard` (the tests, CI, the pre-push hook) fails if any of them is not Google's. A clip made by the other Google service is made again, so the set speaks with one voice; Gemini's paid Tier 1 allows 100 requests a day, and a run that meets the limit stops and goes on the next day with the same command.

Chirp 3 HD now and then sends back silence for a short word (92 of the first 2,206 clips, all short words or letter pairs). The script checks every clip, by its loudness with ffmpeg or else by its length, and asks again, then as `word.`, `«word»` or `word!`, which sound the same (24 clips; `said` in `index.json`); `--recheck` finds silent clips among those already made. What stays silent is listed under `browser` in `index.json` and read by the browser's voice (none today; κι came out on a later try). A test fails on a clip too short to hold speech.

**Two or more Greek sentences are read one by one (2026-11-30).** Chirp 3 HD read a clip such as "Στις έντεκα και μισή. Θα είμαι στον σταθμό με τον Νίκο." in one breath, in 3.5 seconds, too fast for a learner, and it takes no pause marks for `el-GR`. So `Google.make` cuts a Greek text into its sentences (`voice.sentences`: at `.`, `;`, `!`, `…`, never after an abbreviation such as `κ.` or `π.χ.`), makes each at pace 0.9, and joins them with 0.55 s of silence into one clip; the maintainer chose this by ear over the old clip and over Gemini TTS. It holds for every Google clip of Greek: shipped, a learner's own, a podcast's Greek line. `--redo-sentences` made the 469 shipped clips of two or more sentences again.

Never the private book (`content/private/`) or the coach's packs (`learner/generated/`): those are never shipped.

## The services

From the listening test of 2026-11-22 (ten sentences from the open book, the same eight voices for each; ranked by the maintainer's ear):

| Service | Voices | Sound | Cost and terms |
|---|---|---|---|
| **Azure Speech** (Microsoft, official) | Athina, Nestoras | best | Your own key. Free tier F0: 500,000 characters a month; the whole book is about 150,000 the first time. The free tier makes 20 clips a minute. |
| **edge-tts** (Microsoft, unofficial) | Athina, Nestoras | best (the same voices) | Free, no account. The Edge browser's read-aloud service, used from outside the browser: Microsoft can slow it or close it, and the clips are for your own computer only. Only with your yes (`"edge_tts_ok": true` in `learner/profile.json`), and never for the coach's own texts (SPEC §9). |
| **Google Cloud Text-to-Speech** | Chirp 3 HD Kore, Orus | very good, just behind Microsoft | Your own key; 1 million characters free a month (billing must be on; the free trial covers it). **The default for a new learner**, and the voice of the shipped clips. |
| **OpenAI** | gpt-4o-mini-tts (coral, ash) | good, a slight accent | Your own key; pay as you go, about one or two dollars for the whole book. |
| **Gemini TTS** (Google, added 2026-11-26) | Kore, Orus | not in that test; the films' published voice since 2026-11-26 | Your own Gemini API key (paid tier, prepaid credit); a few cents for the whole book, but about 100 clips a day. ffmpeg makes its audio mp3. Publishable. |
| **ElevenLabs v4** (added 2026-11-26) | Crhysa, Christos (Greek library voices) | not in that test; preferred by the maintainer for podcasts | Your own key and paid plan (from $6 a month); its monthly credits are a hard cap, about 0.4 a character. **Your own use only**: never shipped. |
| Your browser's voice | on Windows, Stefanos | robotic | Always there; it reads whatever has no clip. |

Tested and not offered: OpenAI tts-1-hd (unclear Greek), Chatterbox Multilingual and F5-TTS-Greek (local models, no better than the browser's voice here). OpenAI's TTS models (gpt-4o-mini-tts, tts-1) shut down on 2027-01-06.

**For the podcasts only: Gemini TTS** (Google's Gemini API, `GEMINI_API_KEY` from aistudio.google.com/apikey in a project with billing and prepaid credit; the paid tier does not use the text for training). It won a second blind test of seven setups on podcast excerpts on 2026-11-25 (17 of 20, against 12.5 for Azure line by line): two speakers acted together, a described style per person, Greek inside a Turkish sentence. About $0.20 a 14-minute episode until 2026-12-31, then about $0.40. It never makes the app's clips (`voice.podcast_providers()`); the podcast's own list is `podcast.providers` in the profile. Google Chirp 3 HD has the same 30 voices (14 female, 16 male) by name in Greek, Turkish and English, and is the fallback. How an episode is cast: `docs/PODCASTS.md`, "The voices".

**For the podcasts only: ElevenLabs v4** (elevenlabs.io, `ELEVENLABS_API_KEY`, a paid plan for its library voices). On 2026-11-25 the maintainer heard it beside Gemini and preferred it (v4 > Gemini > ElevenLabs v3), so their podcast list is ElevenLabs, then Gemini, then Chirp 3 HD. Up to ten people are acted in one request, each in a native Greek or Turkish voice of its library; the plan's monthly credits are a hard cap (about 0.4 a character, measured).

For the podcast lessons (`docs/PODCASTS.md`) each keyed service also speaks Turkish and English: Azure Emel and Ahmet (tr), Ava and Andrew (en); Google Chirp 3 HD Kore and Orus (tr-TR, en-US); OpenAI coral and ash. Those clips are kept in `learner/voice/tr/` and `learner/voice/en/`; edge-tts never makes them, as the scripts are the agent's own texts.

Each character in the book's dialogues gets a voice of their kind (Zeynep and Katerina the female voice, Giorgos and Stelios the male one; `src/oknos/speakers.json`), so a dialogue sounds like two people.

## Setting a service up

Paste each key in the app, in **Settings → Keys** (`?settings=keys`, `src/oknos/keys.py`): a row per key with what it is for, a link to where to get it, Save, Test and Remove. The app writes them to `learner/secrets.env` (git never tracks `learner/`), one per line, keeping the file's other lines and comments, and the voice and podcast code use a saved key at once, with no restart. You can still edit that file by hand. A key is never shown again, only whether it is set and its last four characters; a key set in the environment wins over the file, and its row says so. Keys are only ever sent to their own service.

**Test** makes the cheapest call that proves the key works, all free listings: Google's Greek voices, Azure's voice list for the region (key and region together), OpenAI's models (a restricted key with only Audio may not list them: that counts as working), Gemini's models (this does not check billing) and ElevenLabs' subscription (it says the credits left). It shows the service's own reason when the key is refused. The endpoints answer only the app's own page (the chat's `Origin` check), and not in the demo.

- **Google:** console.cloud.google.com → start the free trial → create a project → enable *Cloud Text-to-Speech API* → Credentials → Create credentials → API key, restricted to *Cloud Text-to-Speech API* → `GOOGLE_TTS_API_KEY=…`
- **Azure:** azure.microsoft.com/free with a Microsoft account → create a *Speech* resource, region West Europe, pricing tier *Free F0* → Keys and Endpoint → `AZURE_SPEECH_KEY=…` and `AZURE_SPEECH_REGION=westeurope`
- **OpenAI:** platform.openai.com/api-keys → new secret key, Restricted with *Audio* on → `OPENAI_API_KEY=…`
- **Gemini (podcasts):** aistudio.google.com/apikey → Create API key, in a project with billing → add prepaid credit (ai.studio/projects) → `GEMINI_API_KEY=…`; then `"podcast": {"providers": ["gemini", "google"]}` in `learner/profile.json`.
- **ElevenLabs (podcasts):** elevenlabs.io → a paid plan (Starter or higher; the API cannot use library voices on Free) → Profile → API Keys → Create, with Text to Speech, Voices read and User read → `ELEVENLABS_API_KEY=…`; then `"podcast": {"providers": ["elevenlabs", "gemini", "google"]}` in `learner/profile.json`.
- **edge-tts:** nothing to set up; your agent asks for your yes once.

The order is `voice.providers` in `learner/profile.json` (the Voice screen changes it). A new learner starts with `["google"]`. Any service in the list makes your own clips; for example `["elevenlabs", "google"]` makes them with ElevenLabs and, when its credits run out, with Google. A shipped clip is made again for you only when your first service is not one of Google's (it would sound different).

## Making the clips

```
uv run oknos voice status          # the services, the keys present (yes/no), this month's characters, clips made
uv run oknos voice build           # make every missing clip (resumable; the first time takes a few hours)
uv run oknos voice build --wait    # wait out each service's pace (Azure's free tier: one clip every 3 s)
uv run oknos voice build --limit 50
uv run oknos voice build --redo edge   # make again, with the other services, what one service made
uv run oknos voice sample google   # the Voice screen's two test sentences, with one service
```

The build lets the first service's family (Azure and edge are one family: the same voices) make everything it can over a few rounds, because a refusal is often only throttling; the next service in the list fills in only what is left, so one speaker does not change voice halfway through a dialogue. Free quotas are left at 90%. Without `--wait`, a clip whose service is still pacing itself goes to the next one: with Azure first and edge second, edge then makes most clips. A clip that takes too long fails and goes to the next service: 45 seconds for edge (a connection to it once hung for hours), 60 for the others. Run one build at a time: two at once make the same clips twice and write over each other's `index.json` (which service made what). `daily-prep` runs `oknos voice build` after it writes new items, so tomorrow's words are already spoken well.

The code is `src/oknos/voice.py` (services, chain, cache, quota) and the `/voice` route in `src/oknos/server.py`; the app's `speak()` in `web/app.js` tries the clip first. The shipped clips are made by `scripts/ship_voice.py`.

## The voice chat

The clips above are the app reading Greek. The **voice chat** is a conversation: the mic button in the chat panel (beside the text box) starts a spoken session with a Greek tutor, on the learner's own Codex sign-in, through Codex's realtime voice (`src/oknos/voicechat.py`; Codex marks these methods experimental and does not document them).

- **Off until the learner says yes**: the first tap shows a card that says plainly where the voice goes (to OpenAI, through their Codex sign-in), that it uses the Codex plan's budget (OpenAI counts it as $0.05 a minute) and that it is experimental. The yes is `voice_chat.enabled` in `profile.json`, also in Settings → Agents, with the tutor's voice (`voice_chat.voice`: Codex's realtime "v2" voices, marin by default; a voice Codex refuses falls back to its own).
- **How the audio goes**: the browser sends the microphone to the app's server as 24 kHz mono PCM16, a tenth of a second at a time; the server passes it on to Codex, and the tutor's voice comes back the same way and plays in the browser. Codex's WebRTC transport (the browser talking to OpenAI directly) is refused on a ChatGPT sign-in with codex-cli 0.171 ("AVAS requires OpenAI-Alpha: quicksilver=v2"), so the audio goes through Codex's own connection. It is half-duplex: while the tutor speaks the microphone sends silence, so the tutor never hears itself from the speakers; the learner speaks after it.
- **What the tutor knows**: the learner's level and current lesson, and what is on their screen when the session starts; each screen they move to is passed on quietly (as a note that starts no reply: Codex ends a realtime session on a "developer" message). The learner speaks first; the tutor answers in slow Greek, one or two sentences, with help in Turkish or English and at most one correction a turn.
- **What is kept**: the transcript of both sides, as a chat thread (`learner/chats/`, `"mode": "voice"`), so it is in the chat's history; never the audio. A session that ends with no words leaves nothing. At the end the panel shows the minutes, Codex's usage meter before and after (the 5-hour window and the week), and "Save the words": the tutor-save run, which turns new words and recurring errors into review cards, only when the learner taps it.
- **What it costs**: Codex gives no figure for one realtime session (`account/usage/read` returns none for it) and its usage meter moves in whole percents, so Oknos counts for itself: a line per session in `learner/voice-chat/usage.jsonl` (the minutes, the meter before and after). Settings → Agents and the end card show the last 7 days: sessions, minutes, the estimate at OpenAI's $0.05 a minute, and the meter as the last session left it.
- **When it cannot work** (no Codex, signed out, at the limit, a Codex update that changed the methods), the panel says so in a line and the text chat goes on. A session ends by itself after 30 minutes.

Checked on 2026-12-02 with codex-cli 0.171 on a ChatGPT Plus sign-in, with a throwaway learner: a shipped Greek clip ("Τι κάνεις το βράδυ;") played into the microphone was heard exactly, the tutor answered by voice in Greek with Turkish help, and a screen change during the conversation reached it. The usage meter did not move for two short sessions (it counts whole percents).
