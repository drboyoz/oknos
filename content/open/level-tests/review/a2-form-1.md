# Review: A2 level test, form 1

Drafted by Sonnet, reviewed by Opus on 2026-12-05, against `docs/design/EXAM-AND-LEVEL-TESTS.md` §5 (direction B, A2) and §6.2, the blueprint `exams/level-a2.json`, the chapters `intro` and lessons 1–24, `items/words-a1.json` and `words-a2.json`, the official history syllabus (`ylh_ellinikis_istorias_politismou.pdf`, downloaded and read with `oknos extract`) and the open history bank `content/open/open-a2-history/`.

## What was checked
- A blind solve of all 46 scored questions (history 15, listening 15, reading 16) from the stimulus, the `tts` text, the prompt and the options alone, written down before any `answer` or `explain` was read, then compared with the keys.
- Every history fact against the syllabus, every history question against the 40 items of the open history bank for a word-for-word repeat, and every era item for a boundary year.
- Every Greek text against what lessons 1–24 teach (every Greek string of the 25 chapters and their practice items was searched) and against the A1 and A2 word lists, with the forms the drafter was unsure of looked up one by one.
- Each key for a second defensible answer; each distractor for a reason it is wrong; each `explain` (en, tr) for whether it names the words that decide.
- The turns of the doctor's dialogue, the two pictures against the speaking model, word counts against the specification, the true/false balance (5 true, 5 false, kept).
- `oknos validate` of the pack and of all open content, and `tests/test_levels.py` with `tests/test_lookup_coverage.py`.

## Blind solve
46 of 46 answers agreed with the keys. But the blind solve flagged 5 questions: the pharmacy statement «ανοιχτό το απόγευμα» had a second defensible answer (Wednesday is open until 15:00, and the en "afternoon" and tr "öğleden sonra" both cover 14:00–15:00); in the letter, the distractor ήρθες fitted gap 1 by grammar («ήρθες σε ένα καινούργιο διαμέρισμα»), ruled out by sense alone; two true/false statements were decided by matching words, not by reading (the school's «Τα βιβλία είναι μέσα στην τιμή» was the notice without its δεν, the recycling one copied the notice); and in the doctor's dialogue q1 and q2 were answered by the same line while q5's answer was said twice. The review found 3 more history faults: q2 (the day of 1821, with the bank's three dates) repeats the bank's h-mcq-16 word for word, q5 («Τι ζητούσαν οι φοιτητές στο Πολυτεχνείο το 1973;») all but repeats h-mcq-29, and all five era items (Σωκράτης, Μέγας Αλέξανδρος, Άλωση, Τρικούπης, Εμφύλιος) are items of the bank's era tasks. No key was wrong; the faulty questions were reworded or replaced.

## Key and teaching fixes (12)
- Pharmacy: the statement is now «Την Τετάρτη στις επτά το βράδυ το φαρμακείο είναι ανοιχτό» (false): only the row of Tuesday, Thursday and Friday has «17:30–21:00», so the reader must find Wednesday's row.
- Letter: gap 1 is now «Την περασμένη εβδομάδα {1} ένα καινούργιο διαμέρισμα … και τώρα μένω εκεί» with βρήκα, so ήρθες fits no gap (it needs σε before a place, and cannot follow να). The explain gives the reason for each distractor.
- The doctor's dialogue is now 12 lines in strict turns, secretary and Eleni: q1 is answered by line 2 (the appointment), q2 by line 4 (after «Τι έχετε;»), q3 by line 6, q4 by lines 7–8 (Eleni repeats «Αύριο στις επτά και μισή»), q5 by line 9, once. The questions follow the recording.
- q1's key is now «Θέλει να δει τον γιατρό», a paraphrase, not the line's own words. The hospital is now heard («το πρωί ο γιατρός είναι στο νοσοκομείο»), so the distractor is wrong for a reason the feedback states.
- School: the second statement is now «Με την τιμή του μαθήματος παίρνετε και τα βιβλία» (false), a paraphrase of «Τα βιβλία δεν είναι μέσα στην τιμή».
- Recycling: the first statement is now «Ένα πλαστικό μπουκάλι πάει στον κίτρινο κάδο» (true), which needs «για πλαστικό» read and applied.
- History q2 is replaced: «Τι πήρε η Ελλάδα το 1864;» (the Ionian Islands; Crete and Macedonia came after 1913). The same fact is a sentence half in the bank's h-match-05, asked differently.
- History q5 is replaced: «Ποια μέρα θυμούνται οι Έλληνες το Πολυτεχνείο;» (17 November).
- The era task has five new items: Μάρκος Μπότσαρης (1800–1900), Πλάτωνας and Αριστοφάνης (ancient Greece), Ρωμανός ο Μελωδός (Byzantium, 6th century), Εθνικός Διχασμός (1900–2000, 1915–1917). None is on a boundary year, and none gives away a distractor elsewhere in the part (Κωνσταντίνος Παλαιολόγος, a q4 distractor, was avoided as an era item for that reason).
- q4's explain quoted the syllabus's own sentence; it is now in our words.
- Role-play: the Greek card now asks for the greeting its en/tr `ask` already asks for («Πείτε καλησπέρα»).
- Picture model: picture β shows three people, not «πολλοί»; the comparison now says «τρεις».

Every `explain` of a changed item was rewritten to quote the words that decide, in English and Turkish.

## Greek and level fixes (14)
Five were Greek or naturalness fixes:
- «πονάει ο λαιμός μου» is now «με πονάει ο λαιμός μου», the book's form (lesson 21); the options follow it («την πονάει ο λαιμός της»).
- The bank's machines «είναι ανοιχτά όλη μέρα» are now «δουλεύουν όλη μέρα και όλη νύχτα»; a machine is not "open".
- The citizens' office notice «Ανοιχτά από Δευτέρα…» is now «Ωράριο: από Δευτέρα μέχρι Παρασκευή» (ωράριο, lessons 23–24), and its statement names «η Υπηρεσία Πολιτών», not «Το γραφείο».
- The hotel's «Το πρωινό είναι μέσα» is now «μέσα στην τιμή».
- The picture model's «είναι δύο άνθρωποι» is now «υπάρχουν δύο άνθρωποι» (lesson 14).

Nine replaced words and forms not taught by lesson 24:
- «Σας κάνει;» appears in no chapter; it is now «Θέλετε;».
- «Έχετε ώρα πιο αργά;»: lesson 21 teaches αργά only as "slowly" (αργός → αργά), so a tap said slowly. It is now «Έχετε ώρα μετά τις επτά;».
- «Καλή συνέχεια» is not taught; it is now «Γεια σας».
- μετακόμισα (in neither the chapters nor the lists, and a gap's key) is now βρήκα (lesson 19).
- χαρούμενοι (a gap's key, not taught) is now φίλοι; in the picture model, ευτυχισμένοι (A1 list).
- νωρίτερα: lesson 23 teaches «πιο» + adverb, and νωρίς is taught, so «πιο νωρίς».
- γίνεται (the passive comes in the B1 bridge; lesson 22 has it only for age): the writing prompt and model now say «τι ώρα είναι το μάθημα», and the school notice «Για την εγγραφή ελάτε στη γραμματεία».
- Επίσης (B1 bridge) and βοήθεια (neither chapters nor lists) are gone from the model e-mail, now 45 words.
- απόγευμα is in neither the chapters nor the lists: it is gone from the pharmacy statement and the school notice («το βράδυ»), and kept once in the dialogue, glossed.

Checked and kept: «Τηλεφώνησέ μου» (lesson 21 teaches the imperative with a weak pronoun, «δώσε μου», «πες μου»), φέρε / φέρτε (lesson 21's table), «να φέρεις» (lessons 17, 18), «να φέρετε», «να έρθετε» and «Θέλω να έρθεις» (the subjunctive of lesson 18), «Θα ήθελα» (lessons 7–20), λυπάμαι (14), βεβαίως (17, 21), «να ανοίξω λογαριασμό», «να στείλω» (20), δώστε, γράψτε (21), «την περασμένη εβδομάδα» (19), «πιο» + adverb (23).

Glossary entries added to `glossary.json` (add-only): βυζαντινός, επανάσταση, Πολυτεχνείο, αγαπητός, Διχασμός, Μελωδός; the forms Βυζαντινής, Επανάστασης, κάδο, Αγαπητή; the names Ρωμανός, Μπότσαρης, Πλάτωνας, Αριστοφάνης, Επτάνησα. The form's history words now find their meaning in this pack, not only in the open history bank's glossary.

## Level after the fixes
Leaving out the history part, the form's texts, statements, options, prompts and models hold 986 running Greek words. Outside lessons 1–24 and the A1/A2 lists and not a regular inflection of a taught word, only 47 are left (4.8%), every one glossed in this pack: ραντεβού (5 times), ιατρείο, απόγευμα, τάξεις, γραμματεία, κάδος with ανακύκλωση and αδειάζουν, αγαπητή, ίδιο, διαφορετικό, άντρα, and the label «Διάλογος». So the form is at 95% even counting each glossed word as new, and at 100% with them aside. In the history part, the unknown words are names and history terms, all glossed.

## Validate
`oknos validate content/open/level-tests`: valid; a2-form-1 has no tappable word without a meaning (the pack-wide figure is below 100% only because of `b1-form-1.json`, another form being drafted at the same time). No question-count note for `level-a2`: history 5 + 5 + 5, listening 5 + 5 + 5, reading 6 + 10, writing 1, speaking 3. `oknos validate content/open`: valid; the expected note that open texts have no shipped clip yet. Notices are 22–46 words (20–50), the doctor's dialogue 121 words (120–160), the voice message 47, the letter 87.

## Left for a person
- ραντεβού, απόγευμα and ιατρείο are in no chapter and in neither word list. They are glossed here, but a book that reaches A2 without «απόγευμα» or «ραντεβού» has a gap worth closing in a chapter.
- «Τηλεφώνησέ μου» follows lesson 21's pattern, but τηλεφωνώ's imperative is never shown; judged transparent.
- Ρωμανός ο Μελωδός and Εθνικός Διχασμός come from the syllabus's lists of figures and events but are harder than the items they replace; say if a better-known pair is wanted (one that is not already an era item of the bank).
- The match's «Ο Ιουστινιανός έχτισε» + «την Αγία Σοφία στην Κωνσταντινούπολη» together make a short fact that the syllabus states in almost the same words; kept as a fact.
- q5's three dates are the same set as the bank's h-mcq-16, for a different question.
- The rubrics follow the open A2 bank's wording; they were not compared with the official papers (private, not read in this review). The match rubric («Αντιστοιχίστε τα μέρη των προτάσεων») differs from the bank's («Αντιστοιχίστε τις αρχές των προτάσεων με τα τέλη τους»).
- The listening texts are single `tts` strings; the two voices for dialogues and the shipped clips (`scripts/ship_voice.py`) are not done.
- The doctor's dialogue is 121 words, near the 120 floor.
- The drafter's glossary entries that no text now uses (μετακομίζω, χαρούμενος, νωρίτερα) were left in place under the add-only rule and can be removed.

## Count
Greek fixes: 14 (5 Greek and naturalness, 9 level). Key and teaching fixes: 12 (no key was wrong; 3 history questions replaced, 5 other questions reworded so that exactly one answer is defensible and reading decides, the dialogue restructured, plus 3 explain, card and model fixes).
