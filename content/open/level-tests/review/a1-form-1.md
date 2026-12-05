# Review: A1 level test, form 1

Drafted by Sonnet, reviewed by Opus on 2026-12-05, against `docs/design/EXAM-AND-LEVEL-TESTS.md` §5 (direction B, A1) and §6.2, the blueprint `exams/level-a1.json`, the chapters `intro` and lessons 1–12 and `items/words-a1.json`.

## What was checked
- A blind solve of all 31 scored questions from the stimulus, prompt and options alone, written down before any `answer` or `explain` was read, then compared with the keys.
- Every Greek text against what lessons 1–12 teach (every Greek string of the 13 chapters was searched) and against the A1 word list.
- Each key for a second defensible answer; each distractor for a reason it is wrong; each `explain` (en, tr) for whether it names the words that decide.
- The speaker turns of the dialogues, the picture against its model answer, word counts against the specification.
- `oknos validate` of the pack and of all open content, and `tests/test_levels.py` with `tests/test_lookup_coverage.py`.

## Blind solve
31 of 31 answers agreed with the keys. But 5 questions had a second defensible reading or a broken text, which the blind solve caught: three true/false statements were general while their notice spoke only of today (the café's cheese pies, the kiosk's evening, the metro's hours), "Πού θα είναι η Άννα;" also fits the market, and the shared dialogue's turns were broken (line 4, Nikos's turn, said «Νίκο, θέλεις…» to himself). The review found 2 more: «μέχρι το μεσημέρι» against a notice saying 2:00 ("until midday" reads as 12), and «Είμαστε πέντε άτομα» with έξι in the bank (does Kostas count?). No key changed; the 7 questions were reworded so that exactly one answer is defensible.

## Key and teaching fixes (8)
- The shared dialogue (q1–q5) is now 9 lines in strict turns, Anna, Nikos, Anna…: Anna invites, Nikos says he works in the evening, Anna moves nine to ten and names the metro, Nikos repeats «Στις δέκα, στην Ομόνοια».
- q3 is now «Πού περιμένει η Άννα τον Νίκο;» (options: market, home, metro). The market is a distractor with a stated reason: it is where they go, not where they meet.
- Café, kiosk and metro: the statements now say «Σήμερα…», so the notice alone decides.
- Bakery: «μέχρι τις δύο» instead of «μέχρι το μεσημέρι».
- Voice message: «Στο πάρτι είμαστε πέντε, μαζί με εσένα», so έξι is wrong for a reason the feedback states. The gap label is «Στο πάρτι είμαστε: {4}».
- Café statement 1 now asks about Sunday against «από τη Δευτέρα μέχρι την Κυριακή», so it needs reading, not matching.
- Gap text explain: it now says why κόκκινο and πάντα fit no gap.
- Every `explain` of a changed item was rewritten to quote the words that decide, in English and Turkish. The q2 one no longer has Nikos agreeing to a time he only repeats, and the places one no longer mentions medicine.

## Greek and level fixes (17)
Seven were Greek or naturalness fixes:
- «το πρωί είμαι ελεύθερος»: lesson 4 teaches ελεύθερος only as "single", so the line read as "in the morning I'm single". It is now «Το Σάββατο το πρωί δεν δουλεύω».
- «αγοράζω φρούτα και μήλα» (apples are fruit) is now «ντομάτες και μήλα».
- The voice message opened with «Όχι το Σάββατο, την Παρασκευή», answering nothing. It is now «Το Σάββατο δουλεύω, αλλά την Παρασκευή κάνω ένα μικρό πάρτι».
- «το καφέ»: the A1 list has καφέ only as "brown", so tapping it said brown. It is now «η καφετέρια», glossed in `glossary.json` (café, kafe).
- In the places recording, the labels «Ένα.», «Δύο.» ran into «Δύο καφέδες, παρακαλώ. Δύο.». They are now «Διάλογος ένα.» … «Διάλογος πέντε.», as the answer rows say.
- «ένα ευρώ και είκοσι» is now «ένα ευρώ και είκοσι λεπτά», the book's way of saying a price (lesson 7).
- «Ορίστε τρία ευρώ» is now «Ορίστε, τρία ευρώ». The kiosk card now asks for the greeting its en/tr «ask» already asked for («Πείτε καλημέρα»), and the model uses the «Θα ήθελα…» its useful phrases offer.

Ten replaced forms and words not taught by lesson 12:
- να + subjunctive does not appear once in lessons 1–12. «θέλεις να πάμε», «θέλει να πάει», «θέλει να πάτε» and «θέλω να πάω» are now «Έρχεσαι κι εσύ;» (lesson 10), «πάω», «πάμε» (lesson 7) and «έρχομαι».
- Impersonal έχει is not taught. «Σήμερα δεν έχει τυρόπιτες» is now «δεν έχουμε», «Εδώ έχει νερό…» is now «Έχουμε νερό…», «Στο περίπτερο έχει…» is now «Το περίπτερο έχει…», and «Έχει ωραία πορτοκάλια» is now «Αγοράζουμε πιπεριές και φράουλες» (πορτοκάλια is not in the list either).
- καφέδες (the -έδες plural is not in lesson 11's table) is now «Έναν ελληνικό και έναν φραπέ» (lesson 7).
- πηγαίνει is now πάει. Συγγνώμη (not taught) is dropped. Σύνταγμα is now Ομόνοια, the book's station (lesson 10).
- «Τα λέμε» is not taught. It is now «Φιλιά, Λυδία» (lessons 10, 12) or «Γεια!».
- κάθε μέρα is now «από τη Δευτέρα μέχρι την Κυριακή».
- άτομα (the list has άτομο only inside a retired compound) is now «είμαστε πέντε».
- φαρμακείο is in neither the lessons nor the list. The unused place is now «στο νοσοκομείο» (lesson 4), and q3's distractors are the market and home.
- Speaking models: γυναίκα, μαγαζί, μπορούμε and an impersonal έχει are now κοπέλα, πωλήτρια (lessons 8, 12), γραφείο, «Πάμε το Σάββατο;» and «Οι τυρόπιτες είναι στον πάγκο» (lesson 11). The picture prompt «Πού είναι οι άνθρωποι;» is now «Πού είναι;». The personal model uses the book's Αϊσέ, Σμύρνη, Καλλιθέα and Πειραιάς. The picture's seller is a woman, so «η πωλήτρια».
- Writing prompt: «πού θα είστε» (θα είστε is not shown) is now «πού περιμένετε τον Νίκο», with must_include and the model answer to match. The model answer is 28 words.

Checked and kept: «κι εγώ» / «κι εσύ» (lessons 2, 7, 8), «πάνε» (lesson 9 table), «θα είμαι» (lesson 8), «Θα ήθελα» (lesson 7), ανοιχτός / κλειστός, σινεμά, πάρτι, τραπέζι, ξενοδοχείο, κοντά, μαμά, φρούτο and εισιτήριο (A1 list).

## Level after the fixes
Leaving out the rubrics, the running Greek words of the texts, statements, options, prompts and models that are neither in lessons 1–12 nor in the A1 list are only these:
- names: Άννα, Μάρα;
- regular inflections of taught or listed words: ανοιχτό, εισιτήρια, έχουμε, αγοράζεις, φρούτα, ψωμιά, δίνει, βλέπετε;
- the instruction verbs Πείτε, Γράψτε and ρωτήστε;
- the label «Διάλογος» and καφετέρια, both glossed.

No unglossed content word is new, well above the 95% line.

## Validate
`oknos validate content/open/level-tests`: valid, tap-a-word 253 of 253 words have a meaning. `oknos validate content/open`: valid; the expected note that 22 open texts of this pack have no shipped clip yet. Question counts match the blueprint: notices 10, gap text 6, voice message 5, places 5, dialogue 5, one note, three speaking cards. Notices are 10–30 words, the gap text 52 (50–70), the voice message 44 (40–60), the dialogue 9 lines (8–12).

## Left for a person
- «Η Μαρία θα είναι στο σπίτι το μεσημέρι» keeps θα είναι. Lesson 8 shows θα είμαι / θα είσαι, and είναι is taught, so it was judged transparent; say if it should be rephrased.
- «Τι κάνεις;» is not taught as a phrase, though both its words are; kept as the commonest greeting.
- The shop signs say «Ανοιχτό» / «κλειστό» whatever the shop's gender (sign usage); the statements agree with the noun (ο φούρνος … ανοιχτός, η καφετέρια … ανοιχτή).
- The listening texts are single `tts` strings with dashes. The specification wants two voices for dialogues when the form is voiced (`scripts/ship_voice.py`). That step is not done here.
- Outside this form: `words-a1.json` has καφέ only as "brown", so «στο καφέ» anywhere else in the app still shows that meaning. Lesson 4 teaches ελεύθερος only as "single".
- The listening part opens with the places task (easiest), not the blueprint's listed order (message first); the specification asks for easiest first, so it was kept.

## Count
Greek fixes: 17 (7 Greek and naturalness, 10 level). Key and teaching fixes: 8 (no key changed; 7 questions reworded so only one answer is defensible, plus the gap explain's distractor reasons).
