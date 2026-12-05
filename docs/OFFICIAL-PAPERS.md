# The official exam papers

The real exams publish their past papers. A mock exam made from a real paper is the closest thing to the exam day: its tasks, its length, its difficulty and its official answers. Oknos can turn them into timed mocks, **on the learner's own computer**. The repository ships the way to do it, never the papers.

This page says what the papers are, what their publishers allow, what the module does, and how to switch it on.

## 1. What the papers are

| Exam | Publisher | What is published | Where |
|---|---|---|---|
| **A2 + history and culture** (long-term residence) | Ministry of Education (Γενική Γραμματεία Επαγγελματικής Εκπαίδευσης…), with the Centre for the Greek Language | For each session since 2010: the written paper (history, listening, reading, writing), the answer key (with the listening transcripts), the listening recording (MP3) and the oral paper (photos, role-play cards). Free PDF and MP3 links, no sign-in. | https://gsvetlly.minedu.gov.gr/ellinomatheia, under "Θέματα Προηγούμενων Εξετάσεων"; files under `…/publications/ellinomatheia/themata/` |
| **Ελληνομάθεια B1** | Centre for the Greek Language (ΚΕΓ) | Two sample series (Α and Β) per level as free PDFs, listening audio for some, **no answer keys**. Real past papers only as a printed book that is sold. | https://www.greek-language.gr/certification/node/12.html |

The three most recent A2 + history sessions (checked 2026-12-05): 2022, 2024 and 2026A. One session's four files are about 70–80 MB (the MP3 is 50–60 MB of it): written paper 3–4 MB, key 0.6–1.8 MB, oral paper 7–11 MB. In the 2026A file names the PDFs end in a Greek capital alpha (2026Α) and the MP3 in a Latin A (2026A).

## 2. What their publishers allow

Checked on 2026-12-05. This is our reading of the pages, not legal advice.

**The Ministry (A2 + history).** The exam page lists the papers with no notice about their use. The site has no terms or copyright page; its footer and privacy page say only that the Secretariat holds the rights to the site. The terms of www.minedu.gov.gr (updated 25 May 2021) cover only that domain and say nothing about reuse. No licence is given, so ordinary copyright applies (Law 2121/1993; exam papers are not the "official texts" its art. 2 §5 leaves free). What follows from that:

- **downloading the papers to study from**: what the free links are for, and private copying is allowed by art. 18 of Law 2121/1993;
- **turning them into practice on one's own computer, for one's own study**: not addressed; as private use that is never passed on, low risk;
- **this repository**: ships the code and the instructions, never a line of a paper. It reproduces nothing.

**The Centre for the Greek Language (B1).** Its copyright page (updated 17 Feb 2025) forbids republishing or reproducing the site's content, whole or in part, summarised, paraphrased or adapted, by any means, without the Centre's prior written permission. Its concern is publication, but its words also cover adapting. So for B1 the module **does not convert** the sample papers: the skill shows the learner where they are, to download (with their yes) and work through as published, on paper or on screen. Converting them would need the Centre's written permission.

So the module converts **the A2 + history papers only**. The rules that keep it private:

- the papers and everything made from them stay in `content/private/official-<exam>/`, which git ignores; `oknos guard` (in the tests, CI and the pre-push hook) fails if anything there is ever tracked;
- the app shows their questions only from the learner's own copy, never from the repository; the Exam screen's card about them is the app's own words;
- nothing is downloaded without the learner's yes to the size and the source;
- a learner's install is never published (see the guardrails in `AGENTS.md`).

## 3. What the module does

Say **"set up the official papers"** to your agent (Claude Code, Codex, or another that reads `AGENTS.md`). The `official-papers` skill (`.agents/skills/official-papers/SKILL.md`):

1. finds the current papers on the Ministry's page and tells you which sessions there are, how big they are and where they come from; nothing is downloaded before your yes;
2. downloads the chosen sessions into `content/private/official-a2ltr/papers/`;
3. converts each paper into items, reading the PDFs' text on your computer (`oknos extract`, pdftotext) and looking at a page itself only where the text is not enough (an answer marked with a circle, a photo):
   - every item is tagged with the exam task it is (`exam_task`) and the level (A2), so it counts for readiness;
   - listening items play their part of the official MP3 (audio ranges), with the transcript from the key;
   - the photos of the oral paper go with the speaking task;
   - each task's worked example (question 0, printed with its answer) becomes a **sample**, not a scored question;
4. checks every auto-marked question against the official answer key: the key's answer is taken, the agent solves the question again from the paper alone, and where they disagree it re-checks the conversion; what it cannot reconcile is marked `needs_review` and left out of the mock;
5. writes **one mock per paper** in the pack (`mocks/a2ltr-<session>.json`), with the real sections, times and points. An older paper that splits a unit's points differently from today's format carries its own split (a section's `points`), so it is scored as it was marked.

The pack says `"mock_only": true` in its `pack.json`. That means:

- its items **never** appear in daily sessions, "Practise", "Practise exam tasks" or a lesson, so a mock is your first sight of them, and its answers are first attempts: the evidence readiness counts (`docs/SPEC.md` §5.3);
- its mocks are listed on the Exam screen by themselves, newest paper first, next to any mock your coach writes (`learner/coach/mocks/`);
- once you have taken a mock, its questions may come back as reviews, like any mistake.

The Exam screen has a card about the official papers. Before they are installed it explains them and how to switch the module on. After, it shows a few of the papers' worked examples, from your own copy.

## 4. The coach's own mocks

When the coach writes a mock (the `mock-exam` skill), it follows the anatomy of the real papers: the same sections, task types, number of questions, times and marking, at the papers' difficulty. With the official papers installed it takes them as its model and never repeats their questions.

## 5. By hand

Without an agent: download the files from the Ministry's page yourself; read them and work through them on paper, with the answer key. Converting them into a mock by hand is possible (the item formats are in `schemas/`, written by `oknos schema`, and a mock is a small JSON file: see `src/oknos/coachfiles.py`, `MockDef`), but it is long work: about 100 questions per paper.
