# Review: A1 level test, form 2

Drafted by Sonnet, reviewed by Opus on 2026-12-05, against `docs/design/EXAM-AND-LEVEL-TESTS.md` §5 (direction B, A1) and §6.2, the blueprint `exams/level-a1.json`, the chapters `intro` and lessons 1–12, `items/words-a1.json`, and form 1 with its review note (the standard).

## What was checked
- A blind solve of all 31 scored questions from the stimulus, prompt and options alone, written down before any `answer` or `explain` was read, then compared with the keys.
- Every Greek string against what lessons 1–12 show (every Greek string of the 13 chapters, their word blocks included) and against the A1 word list; every future form against the six verbs lessons 7–12 teach.
- Every text against forms 1 and 3 and against the chapters (shared runs of five words or more), so that no notice, text, dialogue or card repeats another form's or a chapter's.
- Each key for a second defensible answer; each distractor for a reason it is wrong; each `explain` (en, tr) for whether it quotes the words that decide.
- The picture against its model answer; word counts, line counts and option counts against form 1 and the specification.
- `oknos validate` of the pack (also with the committed `glossary.json` only, to be sure this form needs nothing from the other reviewer's glossary edits) and of all open content; `tests/test_levels.py` and `tests/test_lookup_coverage.py`.

## Blind solve
31 of 31 answers agreed with the keys. The blind solve still found 3 faulty items:
- Weather: «Αύριο θα κάνει ζέστη» and «Την Κυριακή θα κάνει πάλι κρύο» are the same day if the notice is read on a Saturday, so «Την Κυριακή θα κάνει ζέστη» had a second reading.
- Office: «Το τηλέφωνο είναι 210 640 25 81» against «… 25 18» tested matching digits, not Greek.
- Places: three of the five dialogues said their place outright («Το λεωφορείο…», «στο πανεπιστήμιο», «εδώ, στο γραφείο»), and the places were listed in the order of the dialogues, so the key was the diagonal 0, 1, 2, 3, 4 (the app does not shuffle categories).

The review found more: the shared dialogue was form 1's dialogue with new nouns (an invitation, «Έρχεσαι κι εσύ; — Ναι, έρχομαι!», «Στις δώδεκα; — Όχι, όχι στις δώδεκα. Στις δύο.», «Την Κυριακή το πρωί δεν δουλεύω», «Με το μετρό; — Όχι, με το λεωφορείο»), the writing task was a second reply to an invitation (form 1's situation in the same part), and the true/false keys ran T, F four notices in a row.

## Key and teaching fixes (12)
- Weather: the notice now names the days («Το Σάββατο θα κάνει ζέστη. Την Κυριακή θα κάνει κρύο.»), so Sunday is one day.
- Office: the digit statement is now «Σήμερα το γραφείο είναι ανοιχτό» (false by «Σήμερα κλειστό»), placed first; the keys read F, T.
- Shop: the statements swapped (F, T) so the form's keys are 5 true, 5 false in no fixed pattern; the explain follows.
- Places: each dialogue is 2–3 lines like form 1's (72 words, form 1 71); only the office dialogue names its place («το γραφείο σας»), the others are decided by «εισιτήρια για την ταινία», «Πάτε στην Ομόνοια; … Έχετε εισιτήριο;», «Μαμά … στην κουζίνα, στο ψυγείο» and «φοιτήτρια … σπουδάζω». The places are listed in a new order (key 2, 4, 0, 6, 1). The explain says why the theatre and the hospital are not needed.
- The dialogue (q1–q5, five fixes) is new: Eleni and Petros go to grandmother's on Sunday. The traps are new kinds: the time they eat against the time they leave (στη μία / στις δώδεκα), what Petros buys against what he offers (φρούτα / τυρόπιτες), the metro against the car he suggests, and what Lydia does. The keys sit at 1, 2, 0, 1, 2; every explain quotes the deciding line.
- Gap text: a new letter (see Greek), with a bank whose distractors have a stated reason: «τσάντα» takes την like Κυριακή but «Την τσάντα δεν έχω μάθημα» means nothing; «νωρίς» is not a noun.
- Writing: a new task, not an invitation: Eleni asks «Πώς είναι η καινούργια δουλειά;»; say where you work, which days and hours, and how you get there. New must_include, model (32 words) and explain.
- Picture model: the seller weighs tomatoes and the young woman holds apples, so «Ο πωλητής δίνει ντομάτες σε μια κοπέλα» is now «Ο πωλητής έχει ντομάτες. Μια κοπέλα αγοράζει μήλα.»

## Greek and level fixes (9)
- «πάλι» is in neither lessons 1–12 nor the A1 list: dropped from the weather notice.
- «έρχεστε» (lesson 10 shows only έρχομαι, έρχεσαι): gone with the new writing prompt.
- «στη στάση του λεωφορείου» (the genitive is not taught) is now «στη στάση λεωφορείου», the A1 list's own entry.
- The gap text copied lesson 5 («Ο πατέρας μου είναι γιατρός και η μητέρα μου είναι δασκάλα», «Μιλάω ελληνικά και λίγο αγγλικά») and lesson 11 («… τρία παιδιά»), so its gaps could be filled from memory. It is a new letter: a mother who is a doctor in a hospital, a German father and German at home, a student who goes by bus, a married sister with two children, no lessons on Sunday (60 words).
- «Το λεωφορείο κάνει μία ώρα» was lesson 10's sentence: gone.
- «Η ταινία είναι στις εννιά» was form 1's gap text and writing model (and lesson 10): now «Δύο εισιτήρια για την ταινία … Στις οχτώ ή στις δέκα;».
- Three lines of form 1's dialogue were reused nearly word for word («Έρχεσαι κι εσύ; — Ναι, έρχομαι!», «Όχι, όχι στις …», «… το πρωί δεν δουλεύω»): the new dialogue has none of them.

The new dialogue uses only present forms and «Πάμε», «Τι ώρα τρώμε;», «φεύγουμε», «το αυτοκίνητό σου» (lesson 4's second accent), «δυστυχώς» (lesson 7). «Στη μία» follows lesson 12's tip (not «στις μία»).

Checked and kept: «θα κάνει ζέστη / κρύο» (lesson 10), «Το φέρνουμε στο σπίτι σας» and «Φέρνεις τον υπολογιστή σου» (lesson 9's set phrase «Το φέρνετε στο σπίτι;»), «Πάτε» (lesson 9's table), «υπάλληλος», «εταιρεία», «φοιτήτρια», «παντρεμένη» (lessons 1–4), «Γερμανός», «γερμανικά» (lesson 5), «σινεμά» (A1 list, as in form 1), «στη γιαγιά» for "at grandmother's".

## Parallel to forms 1 and 3
| | form 1 | form 2 | form 3 |
|---|---|---|---|
| notices (words, mean) | 23.6 | 21.6 | 21.4 |
| gap text | 51 | 60 | 57 |
| voice message | 44 | 47 | 44 |
| places | 71, 2–3 lines | 72, 2–3 lines | 70, 2–3 lines |
| dialogue | 60, 9 lines | 63, 9 lines | 68, 9 lines |
| writing model | 28 | 32 | 26 |

The shop notice was lengthened by one line («… από τη Δευτέρα μέχρι το Σάββατο») to bring the notices within 10% of form 1's. Options: 3 per question, banks of 8 and 7, 7 places, as in form 1. Traps: two in the message (Δευτέρα, μετρό), four in the dialogue, one place named. Outside names, instruction verbs and glossed labels, the words neither in lessons 1–12 nor in the A1 list are regular forms of taught words (έχετε, αγοράζεις, φεύγουμε, ανοιχτό, κλειστό, εισιτήρια, φρούτα, γλώσσες, το αυτοκίνητό, το μάθημά) and the φέρνω forms above.

## Validate
`oknos validate content/open/level-tests`: valid; the only note is another form's (`b1-form-1`, 114 words without a meaning). With the committed glossary alone this form's words all have a meaning (377 of 377 with form 3), so it needs no glossary patch. `oknos validate content/open`: valid, with the usual note about open texts without a shipped clip. No question-count notes. `tests/test_levels.py` passes; `tests/test_lookup_coverage.py` fails on the untracked, still-unreviewed `b1-form-1.json` (114 words without a meaning), not on this form.

## Left for a person
- φέρνω appears only as lesson 9's set phrase; the shop and the message use «φέρνουμε», «φέρνεις», «φέρνει». The message's gap is decided by «τον» and the noun even without the verb. Say if it should go.
- «η γιατρός», «η υπάλληλος» take the article of the person: the A1 list has «ο/η γιατρός»; the chapters show the nouns, not always with η.
- The listening texts are single `tts` strings; the two-voice dialogues and shipped clips (`scripts/ship_voice.py`) are not made.
- Form 1's places task also lists the places in the order of its dialogues (key 0–4); it was not changed here.

## Count
Greek fixes: 9 (3 level, 6 repeats of form 1 or a chapter). Key and teaching fixes: 12 (no blind-solve disagreement; 3 items with a second reading or a giveaway, the 5 re-keyed dialogue questions, and the gap, writing, shop and picture changes).
