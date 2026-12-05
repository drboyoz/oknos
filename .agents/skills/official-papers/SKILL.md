---
name: official-papers
description: Set up the official exam papers on this computer. After the learner's yes to the size and the source, download the real past papers of the A2 + history exam from the Ministry's page, convert each one into exam-tagged items checked against the official answer key, and make one timed mock per paper for the Exam screen. The papers stay private on this computer. Use when the learner says "set up the official papers", "use the real exam papers", "add the past papers", "resmî sınavları kur", "gerçek sınav kâğıtlarını ekle", "geçmiş yılların sorularını ekle", or when the Exam screen's card sent them.
---

# The official papers

The real past papers make the best mocks: the real tasks, length, difficulty and official answers. This skill puts them on the learner's computer as a private pack whose items are **kept for its mocks**: they never appear in practice, so each mock is a first sight and its answers count as readiness evidence.

**First read `docs/OFFICIAL-PAPERS.md`** (what the publishers allow, what the module does) and `docs/COACHING.md` §5 (the quality rules). The rules here are not optional:

- **Only the A2 + history papers are converted.** The Centre for the Greek Language forbids adapting its B1 samples without written permission. For B1, only tell the learner where the samples are (`https://www.greek-language.gr/certification/node/12.html`), offer to download them as they are into `content/private/official-b1-keg/papers/` (with their yes, as below) for them to work through on paper, and stop there.
- **Nothing is downloaded before the learner's yes** to the sessions, the size and the source (SPEC §9).
- **Everything goes under `content/private/official-a2ltr/`**, which git ignores. Never copy a paper's text, a question or a transcript into a tracked file, a commit, a chat log, `learner/generated/` or your final message beyond a few words.
- With a learner who is not technical, do all of it yourself and tell them in plain words what changed (AGENTS.md, "Two kinds of people").

## 1. What is there, and the yes

1. Look at what is installed: `content/private/official-a2ltr/` (`papers/`, `items/`, `mocks/`). Run `uv run oknos report` and note `mocks` (defined, runs).
2. Read the Ministry's exam page, `https://gsvetlly.minedu.gov.gr/ellinomatheia`, section "Θέματα Προηγούμενων Εξετάσεων". For each session find its four files under `https://gsvetlly.minedu.gov.gr/publications/ellinomatheia/themata/`: the written paper (ΓΡΑΠΤΗ ΕΞΕΤΑΣΗ), the answer key (ΛΥΣΕΙΣ ΘΕΜΑΤΩΝ), the listening MP3 (ΚΑΤΑΝΟΗΣΗ ΠΡΟΦΟΡΙΚΟΥ ΛΟΓΟΥ) and the oral paper (ΠΡΟΦΟΡΙΚΗ ΕΞΕΤΑΣΗ). File names have Greek letters and spaces: URL-encode them; a session letter may be Greek (Α) in one file and Latin (A) in another. Check each with a HEAD request for its size.
3. Offer the **three most recent sessions** not yet installed (the format changes slowly; older papers differ more). Say in one short message, in their language: which sessions, the total size (about 75 MB a session, most of it the MP3), that the source is the Ministry's own page, that the files stay on this computer and Oknos never shares them, and what they get (one timed mock per paper with the official answers). Wait for a clear yes.

## 2. Download

- Into `content/private/official-a2ltr/papers/`, keeping the original file names. Check each file's size against the HEAD request and that a PDF starts with `%PDF` and an MP3 plays (`ffprobe`).
- Create the pack's `pack.json` once if it is missing:

```json
{"id": "official-a2ltr",
 "title": {"el": "Επίσημα θέματα Α2 + ιστορία", "en": "Official A2 + history papers", "tr": "Resmî A2 + tarih sınav kâğıtları"},
 "version": 1, "levels": ["A2"], "visibility": "private", "licence": "private, official exam paper",
 "source": "Ministry of Education (gsvetlly.minedu.gov.gr/ellinomatheia), A2 + history papers <sessions>, downloaded with the learner's yes on <date>. Never to be tracked.",
 "exam_blueprints": ["a2ltr"], "mock_only": true}
```

`"mock_only": true` is what keeps the items out of practice. Never leave it out.

## 3. Read the papers locally

Spend tokens only where you must:

- `uv run oknos extract <file> --print` reads a PDF's text layer on this computer (pdftotext; copy a file to an ASCII name first if a tool chokes on the Greek name). The written papers and keys have a text layer; read it, not the page images.
- Look at a page yourself (render it: `oknos extract` lists what it could not read as `LOOK YOURSELF`; or any PDF renderer you have) **only** where the text is not enough: which option the key marks with a circle or bold, a table whose layout the text loses, the photos.
- Listening: the key usually prints the transcripts. To find where each part starts and ends in the MP3, use `ffmpeg -af silencedetect` and, if it is installed, `uv run --group speech oknos transcribe`'s engine (faster-whisper) with segment times on a copy of the MP3; check the edges of each range by ear or transcript.

## 4. Convert each paper into items

Write `content/private/official-a2ltr/items/<session>.json` (session in lower case, `2026a`), ids `<session>-<unit letter>-<name>` (`2026a-l-dialogue-03`). Follow the blueprint `exams/a2ltr.json` and the schema (`uv run oknos schema` writes it to `schemas/`; `src/oknos/packs.py` has the rules):

- every item `level: "A2"` and an `exam_task` of the blueprint (`a2ltr.history.match|mcq|era`, `a2ltr.listening.fill|mcq|places`, `a2ltr.reading.gapbank|notices_tf`, `a2ltr.writing.email_formal|email_friendly`, `a2ltr.speaking.personal|pictures|roleplay`);
- the type the paper's task really is: `match`, `mcq` (one item per question), `categorise`, `gap_bank` (one item per gapped text, the whole bank including its spare words), `true_false` (one item per notice or text), `write` (`words` as the paper says, `must_include` its points), `speak` (one per part, a short model answer in simple A2 Greek you write, `useful` phrases, realistic `seconds`). A task that fits no type: the closest one, said in a short parenthesis in the rubric's `en`/`tr`;
- the Greek exactly as printed (repair only extraction damage); rubric `el` as printed, `en` and `tr` your own translations;
- `source`: `{"doc": "<PDF name>", "page": n, "key": "<key PDF name>", "key_page": n, "part": "...", "paper": "<session as printed>"}`;
- **listening**: copy the MP3 into the pack as `audio/a2ltr-<session>-listening.mp3`; each item gets `stimulus.audio`, `start`/`end` (seconds: from the part's instructions to the end of what the exam plays, both plays included where it plays it twice), `plays` (how often the learner may start that range: **1 when the range already holds both plays**, 2 only when it holds a single play), and `tts` (the transcript of that part). Items of one recording share one range: in a mock they share the plays;
- **photos** (the oral paper's photos, picture options): extract them into `pictures/<session>-<name>.webp` (under ~150 KB) and give the item `stimulus.pictures` (one or two; two are labelled α and β). A picture that is an option becomes a few Greek words, said in the rubric's parenthesis;
- **the worked examples** (question 0, ΠΑΡΑΔΕΙΓΜΑ, printed with its answer) are never scored items. Put one per task in `samples/<session>.json`: `[{"paper": "2026Α", "task": "<exam_task>", "rubric": {"el", "en", "tr"}, "question": "<as printed>", "answer": "<as printed>"}]`. The Exam screen shows a few of them, from this copy, because the paper itself prints them answered.

## 5. Check every answer against the official key

For every auto-marked question: take the answer from the key; then solve the question yourself from the paper alone; compare.

- They agree: done.
- They differ: re-check the conversion (option order, letters α/β/γ, which statement, the gap numbers). A conversion error: fix it. The conversion is right: **the key wins**; keep the item `ok` and record `"solver_disagreed": true` in `source`.
- You cannot reconcile them (the key is unreadable or ambiguous, or names something not in the paper), or a listening range cannot be pinned down: set `"status": "needs_review"` and the reason in `source.review`. The app leaves such an item out of the mock; tell the learner how many there are.

## 6. One mock per paper

Write `content/private/official-a2ltr/mocks/a2ltr-<session>.json`:

```json
{"id": "a2ltr-2026a", "blueprint": "a2ltr", "created": "2026-05-23",
 "title": {"en": "Official paper 2026A", "tr": "Resmî sınav 2026A"},
 "note": {"en": "The 23 May 2026 paper, with its official answers.", "tr": "23 Mayıs 2026 sınavı, resmî cevaplarıyla."},
 "sections": [{"unit": "history", "items": ["official-a2ltr/2026a-h-match", "..."]},
              {"unit": "listening", "items": ["..."]}, {"unit": "reading", "items": ["..."]},
              {"unit": "writing", "items": ["..."]}, {"unit": "speaking", "items": ["..."]}]}
```

`created` is the session's date; the id equals the file name; every scored item of the paper in paper order. **An older paper may split a unit's points differently** (2024's reading: 10 + 10 over two true/false tasks, no gapped text): give that section the paper's own split, `"points": {"a2ltr.reading.notices_tf": 20}`, every task it has, adding up to the unit's points; the app scores the section with it. Leave it out when the paper matches the blueprint. The app lists these mocks on the Exam screen by itself, newest first, with the real times and points. Nobody writes them into `learner/coach/mocks/`.

## 7. Validate and finish

1. `uv run oknos validate content/private/official-a2ltr` until it reports no problem. Its notes count each task's questions against the blueprint: where a paper differs (older papers do), say so in the mock's `note`.
2. `uv run oknos guard` and `git status`: nothing under `content/private/` may be tracked or staged. If anything is, stop and fix that first.
3. `uv run oknos reload`.
4. Tell the learner, in a few lines: how many papers are installed, how many questions each gave, how many wait for review; that the mocks are on the Exam screen (`<app_url>?exam`), each section with the real time, the clock running if they leave; that these questions never appear in practice until they have taken the mock; and to say "mark my mock" afterwards (the `mock-exam` skill, §5).

## When a new session is published

The `watch` skill notices new calls; a new paper appears on the same page a few weeks after the exam. When the learner asks for it (or says yes when you offer it), run this skill again for that one session.
