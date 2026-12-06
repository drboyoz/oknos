---
name: mock-exam
description: Put together a timed mock exam in the real format of the learner's exam (Ελληνομάθεια B1 or A2 + history), section by section, from fresh coach-written items modelled on the official papers; after the run, mark the writing and speaking so the result reaches the readiness screen. Use when the learner says "give me a mock exam", "a practice test", "test me like the real exam", "deneme sınavı", "beni gerçek sınav gibi dene", or when the plan schedules a mock.
---

# Mock exam

A mock exam is the only evidence the app has that the learner can do the exam **in the time**, without feedback, all at once. It is also the strongest evidence for readiness, because every item in it is a first sight. So it must look and feel like the real paper, and every answer must be beyond doubt.

**First read `docs/COACHING.md`** (§5 the quality rules, §12 the mock files).

## 1. Choose the exam and the sections

1. Run `uv run oknos report --for mock-exam` (the sections this skill reads; in a headless run the app has already written it to a file: read that instead). Note `profile.target_exam`, `readiness`, `coverage` and `mocks` (mocks already defined, and past runs).
2. **Which exam.** Use the plan's target (`coach/plan.json` `exam`) or `profile.target_exam`. If it is `undecided`, ask which one, in one line.
3. **Which units.**
   - A full mock has every unit of the blueprint.
   - A partial mock (for example only reading and listening) is fine when the plan asks for it, or when a unit cannot be made yet (say why).
   - The app takes the time for each section from `exams/<id>.json`. You do not set it.
4. **If a mock of the same exam is already defined and not taken** (`mocks.defined` without a finished run), do not write another one. Point the learner to it.

## 2. The anatomy of the real papers

A mock is only evidence if it is the real exam in miniature: the same sections in the same order, the same task types, the same number of questions, the same time, the same marking, **at the same difficulty**. The blueprint (`exams/<id>.json`: `units[].tasks[]` with `types`, `questions`, `points`, `words`, and each unit's `minutes` and `technique`) holds the numbers; this section says what the papers look like.

**If the official papers are installed** (`content/private/official-a2ltr/`, see `docs/OFFICIAL-PAPERS.md`), they are your model, and they are already mocks of their own: the Exam screen lists one per paper. Before writing anything:

- point the learner to an official mock they have not taken (`mocks.defined` with `"official": true` and no finished run). A coach mock is for when every official paper has been taken, or for the part the plan wants trained again;
- read one or two of the converted papers (`items/<session>.json`) for their texts' length, vocabulary and traps, and imitate those, **never their questions**: their items stay first sights for their own mocks, and a copy would also bring the paper's text into a pack you write. Never put an official item key into a coach mock;
- where an older paper differs from the newest, follow the newest.

**A2 + history (`a2ltr`)**, as in the 2022, 2024 and 2026A papers (the blueprint follows 2026A). One booklet, in this order, then the oral exam on another day:

| Section | Minutes | Tasks (questions) | What it looks like |
|---|---|---|---|
| History and culture | 25 | match sentence halves (10, with spare endings); multiple choice α/β/γ (10); put people and events in their era: ancient, Byzantine, 1800–1900, 1900–2000 (10) | short factual sentences, all from the official history and culture text; dates and names are the traps |
| Listening | 25 | a voice message: fill 5 gaps from a bank with spare words; a dialogue heard twice: 10 multiple choice; short dialogues: where each one happens (5, with spare places) | everyday Greek at normal speed; numbers, days, times and prices decide most answers |
| Reading | 30 | a gapped text (an e-mail, advice, an article) with a word bank: 6 gaps, spare words, the word must fit the grammar too; ten short notices: 14 true/false statements | real-looking notices: opening hours, offices, pharmacies, appointments, with days and times that differ by one |
| Writing | 40 | a semi-formal e-mail with required points; a friendly e-mail or invitation; 40–60 words each, with the opening and closing given | every required point counts more than grammar |
| Speaking (oral) | 12 per pair | questions about yourself; describe and compare two photos (α and β); a role-play with the other candidate | two examiners, recorded; the points split is not published |

Every task opens with a worked example (0) printed with its answer; your mock gives the rubric and, if useful, the example in `prompt` ("Παράδειγμα: …"), never as a scored question. Pass: 50 of 100 and at least half the points in four of the five units.

**Ελληνομάθεια B1 (`b1-keg`)**: four skills of 25 points, each needing 60%. Read the blueprint's tasks (reading: matching, a comparison table of 12 cells, true/false, a gapped text; listening: notes in a table, multiple choice, true/false over 300–400-word recordings; writing: two texts, the second about 150 words; speaking: warm-up, a monologue with reasons, a role-play with argument). The Centre for the Greek Language's sample papers may be read but not adapted (`docs/OFFICIAL-PAPERS.md` §2): write your own in their format.

## 3. Write the items: the real format, one fresh set

Write all items into `<learner_dir>/generated/coach-mock/items/<today>-<exam>.json`, with ids starting `<today>-mock-`. Create the pack's `pack.json` once (COACHING §4), with `"id": "coach-mock"`.

**Match the blueprint task by task** (`exams/<id>.json` → `units[].tasks[]`):

- the same item `type` as the task's `types`, the `exam_task` tag of that task, and `level` equal to the exam's level;
- **the same number of questions** as `questions`. For example, A2-LTR reading part 2 is 14 true/false statements over ten notices: write it as several `true_false` items whose statements add up to 14. B1 reading part 2 is one table of 12 cells. `oknos validate` counts the questions per task for a pack's mocks; count yours the same way;
- **the real lengths:**
  - A2-LTR writing is 40–60 words;
  - B1 reading texts are 150–200 words and B1 writing is 150 words;
  - B1 listening is about 300 words (notes) and 350–400 words (a discussion between two or three people);
- **the real difficulty:** distractors that are near misses (the next day, the other time, a word of the same family), spare options in every bank and matching task, statements that are false because the text says something slightly different. A mock easier than the exam gives false confidence;
- **rubrics** in the exam's own Greek wording, with `en`/`tr`. During a mock the app shows only the rubric's translation, never the translation of a text or statement;
- **listening:** `stimulus.tts`, `plays` as the exam plays it (twice for the A2 dialogue). One recording with several questions: every item of that part has the same `tts`, so they share the plays;
- **speaking:** one `speak` card per part, with the part's `exam_task`; `seconds` realistic (60–120 per part); photos described in words in the prompt (you have no photos to show);
- **topics from the learner's life** (COACHING §2);
- **everything new.** Do not reuse items the learner has seen (`covered`, `recent_wrong`), nor an official paper's questions.

**Self-check every item twice** (COACHING §5.2). In a mock the learner gets no feedback until the end, so a wrong key silently costs points and misleads readiness. Mark anything doubtful `needs_review` and replace it.

## 4. Write the mock file

Write `<learner_dir>/coach/mocks/<id>.json`, where `<id>` is `<today>-<exam>` and equals the file name:

```json
{"id": "2026-11-20-a2ltr", "blueprint": "a2ltr", "created": "2026-11-20",
 "title": {"en": "Mock exam 1 (A2 + history)", "tr": "Deneme sınavı 1 (A2 + tarih)"},
 "sections": [
   {"unit": "listening", "items": ["coach-mock/2026-11-20-mock-l1", "coach-mock/2026-11-20-mock-l2"]},
   {"unit": "reading", "items": ["coach-mock/2026-11-20-mock-r1"]}
 ]}
```

- `sections` follow the paper's order. Each `items` list is in paper order, with full item keys (`<pack>/<id>`).
- Every item's `exam_task` must belong to that section's unit.

Then:

- `uv run oknos validate <learner_dir>/generated/coach-mock`;
- `uv run oknos validate <learner_dir>`;
- `uv run oknos reload`.

The exam screen now shows the mock. Until it is taken, its items stay out of daily sessions.

## 5. Tell them how it works

In their language, in a few lines:

- it is in the app, on the exam screen (`<app_url>?exam`);
- each section has the real time, and **the clock keeps running if they leave**, as in the exam. Coming back in time continues; coming back late closes the section with what was saved;
- there is no feedback until they hand in a section. They can go back and change answers within it;
- writing and speaking are marked by you afterwards: "tell me 'mark my mock' when you're done".

## 6. After the run

When `mocks.runs` shows a finished run (or the learner says they are done):

1. Mark its writing and speaking submissions with the `mark` skill. In each feedback file set `score.exam` to the blueprint id and `score.task` to the item's `exam_task`, with `points` and `out_of` on that task's scale (for example A2-LTR e-mail: out of 10; B1 writing part B: out of 13). The app scales them into the unit.
2. Run `uv run oknos reload`, then the report again. Read `mocks.runs[0]`: the points per section, `would_pass`, unanswered items, and any `time_away` section.
3. **Tell them the result honestly**, per section, against the pass line:
   - what cost the most points;
   - whether time was the problem (unanswered items) or knowledge (wrong answers);
   - one change for the next weeks.

   Then update the plan (the `plan` skill, §4), since this is the best evidence there is.

An official mock (`"official": true`) is marked the same way: its writing and speaking are yours to mark, its reading, listening and history the app scores against the official key.
