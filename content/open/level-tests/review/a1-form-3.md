# Review: A1 level test, form 3

Drafted by Sonnet, reviewed by Opus on 2026-12-05, against `docs/design/EXAM-AND-LEVEL-TESTS.md` §5 (direction B, A1) and §6.2, the blueprint `exams/level-a1.json`, the chapters `intro` and lessons 1–12, `items/words-a1.json`, and form 1 with its review note (the standard).

## What was checked
- A blind solve of all 31 scored questions from the stimulus, prompt and options alone, written down before any `answer` or `explain` was read, then compared with the keys.
- Every Greek string against what lessons 1–12 show (every Greek string of the 13 chapters, their word blocks included) and against the A1 word list. The future: lessons 7–12 teach θα + six verbs as ready-made forms for *I* and *you* only (θα πάω/πας, also θα πάμε; θα είμαι/είσαι; θα φάω/φας; θα δω/δεις; θα φύγω/φύγεις; θα δώσω/δώσεις) and «θα κάνει ζέστη / κρύο» (lesson 10). No third person, no θα πάτε, no θα κάνεις.
- Every text against forms 1 and 2 and against the chapters (shared runs of five words or more).
- Each key for a second defensible answer; each distractor for a reason it is wrong; each `explain` (en, tr) for whether it quotes the words that decide.
- The picture against its model answer; word counts, line counts and option counts against form 1 and the specification.
- `oknos validate` of the pack (also with the committed `glossary.json` only) and of all open content; `tests/test_levels.py` and `tests/test_lookup_coverage.py`.

## Blind solve
31 of 31 answers agreed with the keys. The blind solve still found 4 faulty items:
- Metro, statement 1: the notice gave departures at 8:00 and 8:30, so «Το μετρό … φεύγει στις οχτώ και μισή» was only partly true.
- Metro, statement 2: «Με το μετρό κάνει μισή ώρα» from the Omonia station to Piraeus is lesson 10's dialogue, so it could be answered without reading the notice. The notice was also form 1's situation (the metro) in the same part.
- Dialogue q5: «Πόσα ευρώ δίνει ο Νίκος αύριο;» asked in the present about a future the dialogue gave as «Πόσα θα δώσεις;».
- Places: two of five dialogues said their place («Ταξί!», «Τι ωραίο πάρκο!»), and the places were listed in the order of the dialogues, so the key was the diagonal 0, 1, 2, 3, 4.

The review also found the dialogue easier than forms 1 and 2: two questions with no trap and short lines (53 words).

## Key and teaching fixes (12)
- Market: «Φράουλες: 4 ευρώ το κιλό, 2 κιλά 7 ευρώ» and the statement «Δύο κιλά φράουλες κάνουν εφτά ευρώ» (true), so one statement needs a line read whole; the cucumber statement (lesson 11's own «… κάνουν ένα ευρώ το κιλό») is gone. Keys T, F.
- Card: «Ο Λευτέρης δουλεύει στον Πειραιά» first, «Ο Λευτέρης είναι γιατρός» second (keys T, F), explain to match.
- The metro notice is now a doctor's hours: «Δευτέρα, Τετάρτη, Παρασκευή: 9:00 – 1:00. Τρίτη και Πέμπτη: 5:00 – 8:00 το βράδυ.», with «Την Τρίτη το πρωί η γιατρός είναι εδώ» (false) and «Την Πέμπτη η γιατρός είναι εδώ το βράδυ» (true): days must be matched to rows, as in form 1's bakery.
- Gap text: the distractor «χθες» (also form 2's, before review) is now «Κυριακή», wrong for a reason the explain states: «μέχρι την Κυριακή» fits the grammar, but the letter says «Την Κυριακή δεν δουλεύω».
- Places: 2–3 lines each (70 words, form 1 71); only the park is named. The bus station (form 2 has a bus dialogue) is now a school («Καλημέρα, παιδιά! Σήμερα γράφουμε στα ελληνικά. — Καλημέρα, κυρία!»). The taxi is decided by a place to go, its price and «Κάνει μισή ώρα»; the restaurant by an order of rice; the library by «αυτά τα δύο βιβλία» and «Η κάρτα σας». The places are listed in a new order (key 3, 5, 2, 0, 4); the theatre and the hospital are unused.
- The dialogue (q1–q5, five fixes) is new: Ayşe drives to Thessaloniki tomorrow to see Lydia. Traps: the bus Nikos suggests against her car, six in the morning against one o'clock (when she arrives), Sunday against Friday (when Lydia works until). The questions are in the present («Πού πάει…;», «Τι ώρα φεύγει;», «Μέχρι ποια ημέρα…»); the keys sit at 1, 2, 0, 2, 0.
- Message: 39 words, under the 40–60 of the specification. It now says «μικρή και κόκκινη, όχι μαύρη» and «από τις εννιά μέχρι τις πέντε» (44 words), so the last gap has a time to tell apart; the explain says nine is when she starts.
- Picture model: «μια μπλε βαλίτσα» is now «Έχει μια βαλίτσα. Η φίλη της έχει μια κόκκινη τσάντα και περιμένει», which the picture shows.

## Greek and level fixes (12)
- Futures not taught in the dialogue: «Τι θα κάνεις αύριο;», «Θα πάτε με το μετρό;». The new one has only θα πάω, θα φύγω, θα είμαι, θα είσαι, θα δώσεις.
- Futures not taught in the questions: «Πού θα πάει», «Με ποιον θα πάει», «Πώς θα πάνε», «Τι θα φάει». They are now in the present, which Greek uses for a planned tomorrow.
- «Πόσα ευρώ δίνει ο Νίκος αύριο;»: gone with q5.
- «Ο Πειραιάς δεν είναι ακριβός!» (an odd thing to say of a city after a lunch price): gone.
- A1-list-only words carried the clues of the places and the dialogue: «δέντρο», «σαλάτα», «εβδομάδες», «παίζουν». Gone.
- «μπλε» (A1 list only) in the picture model: now «κόκκινη» (lesson 8).
- «Χρώμα:» (in neither the lessons nor the A1 list) as a gap label: now «Πώς είναι:» (lesson 8's «Πώς είναι η τσάντα σας;»).
- «Παγκράτι» (not in the book) in the writing model: now Καλλιθέα, the book's.
- The business card was written as a letter («Δουλεύω στον Πειραιά, στο γραφείο μου. … Είμαι εκεί από τις 9:00…»): now a card's lines (name, Μηχανικός, «Γραφείο στον Πειραιά», days and hours, Κινητό).
- The voice message ended with a written signature read aloud («Φιλιά, Ελένη») after a filler about the weather (form 2's notice): now «Φιλιά!», and the weather line is gone.
- «Το Σάββατο πάω στη λαϊκή» was form 1's dialogue line, here in the gap text and the speaking model: now «Το Σάββατο διαβάζω και ακούω ραδιόφωνο» (lessons 3, 9) and «Το Σάββατο τρώω με τους φίλους μου».
- «Μένω στην Αθήνα, στην Καλλιθέα» was form 1's speaking model: the writing model now says «Το σπίτι μου είναι στην Καλλιθέα».

Checked and kept: «ταξί», «βιβλιοθήκη», «εστιατόριο» (placed by the word blocks of lessons 9–10), «πάρκο» (lessons 3, 10), «Τι θα θέλατε;» (lesson 7), «Μέσα έχει…» (lesson 8's «Τι έχει μέσα;»), «κατεβαίνει» (lesson 10's κατεβαίνω), «Σάββατο και Κυριακή κλειστά» (sign usage, as form 1's «Ανοιχτό»), «βαλίτσα» (A1 list; the picture shows one), «στη Λυδία» for "to Lydia's".

## Parallel to forms 1 and 2
| | form 1 | form 2 | form 3 |
|---|---|---|---|
| notices (words, mean) | 23.6 | 21.6 | 21.4 |
| gap text | 51 | 60 | 57 |
| voice message | 44 | 47 | 44 |
| places | 71, 2–3 lines | 72, 2–3 lines | 70, 2–3 lines |
| dialogue | 60, 9 lines | 63, 9 lines | 68, 9 lines |
| writing model | 28 | 32 | 26 |

Options: 3 per question, banks of 8 and 7, 7 places, as in form 1. Traps: two in the message (σπίτι, μαύρη) plus a second time, three in the dialogue, one place named. True/false keys: 5 true, 5 false, in no fixed pattern. Outside names, instruction verbs and glossed labels, the words neither in lessons 1–12 nor in the A1 list are regular forms of taught words (ανοιχτή, κλειστή, κλειστά, βιβλία, πίνετε, βλέπετε, κατεβαίνει, το αυτοκίνητό).

## Validate
`oknos validate content/open/level-tests`: valid; the only note is another form's (`b1-form-1`, 114 words without a meaning). With the committed glossary alone this form's words all have a meaning (377 of 377 with form 2), so it needs no glossary patch. `oknos validate content/open`: valid, with the usual note about open texts without a shipped clip. No question-count notes. `tests/test_levels.py` passes; `tests/test_lookup_coverage.py` fails on the untracked, still-unreviewed `b1-form-1.json` (114 words without a meaning), not on this form.

## Left for a person
- The item id `a1f3-read-metro` now holds the doctor's notice. Renaming it to `a1f3-read-doctor` means changing `mocks/a1-form-3.json` too, which this review did not touch.
- The market's «2 κιλά 7 ευρώ» is a deal: a learner who multiplies 2 × 4 may mark the true statement false. The part's technique line («decided by the text alone») covers it; say if it is too sly for A1.
- «στη Λυδία», «στη γιαγιά» (form 2) for "at someone's place" are colloquial and not taught as such; the meaning is clear from σε + a person.
- The listening texts are single `tts` strings; the two-voice dialogues and shipped clips (`scripts/ship_voice.py`) are not made.
- Form 1's places task also lists the places in the order of its dialogues (key 0–4); it was not changed here.

## Count
Greek fixes: 12 (10 Greek and level, 2 repeats of form 1). Key and teaching fixes: 12 (no blind-solve disagreement; 4 items with a second reading, a memory answer or a giveaway, the 5 re-keyed dialogue questions, and the market, card, gap, message and picture changes).
