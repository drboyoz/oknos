# Review: B1 level test, form 3

Drafted by Sonnet, reviewed by Opus on 2026-12-05, against `docs/design/EXAM-AND-LEVEL-TESTS.md` §5 (direction B, B1) and §6.2, the blueprint `exams/level-b1.json`, the real exam `exams/b1-keg.json` (its tasks and `beyond_a2`), the chapter `b1-bridge` and lessons 1–24, `items/words-a1|a2|b1.json`, and the reviewed form 1 (`items/b1-form-1.json`, `review/b1-form-1.md`). The Centre for the Greek Language's sample papers were not opened.

## What was checked
- A blind solve of all 36 scored questions (reading 18: matching 4, true/false 4, gap text 4, comparison table 6; listening 18: notes 9, comparison table 9) from the texts, the `tts` strings, the rows and the options alone, written down outside the repository before any `answer` or `explain` was read, then compared with the keys. Every cell was filled by hand and checked against its accepted list as `checking.check_typed` reads it (case and a leading article ignored, accents tolerated, nothing else normalised).
- The drafter's flag: the gap keys λειτουργεί and προβάλλεται, which could swap by grammar.
- The drafter's traps: eighteen (the certificate) against twelve, four hours as a pupil against one now, seven hours in the first year against two now, the neighbour who helps both; the start first set for 8 July; the second child's hundred euros; Wednesday as Christos's office day, once a month as Dina's.
- Each key for a second defensible answer; each distractor for a reason it is wrong; each `explain` (en, tr) for whether it quotes the words that decide.
- Every Greek text for correctness and naturalness, the B1 grammar against `b1-bridge` and lessons 22–23, the speaker turns of the three-person discussion, the photo against its `ask` and model answer, the words the book does not teach.
- Word counts against §6.2 and against forms 1 and 2; `oknos validate` of the pack and of all open content; `tests/test_levels.py` with `tests/test_lookup_coverage.py`.

## Blind solve
36 of 36 answers agreed with the keys. But the blind solve flagged 6 questions, cells or texts:
- Gap 3 and 4: «η αίθουσα {3}» and «κάθε ταινία {4}» are both singular, so λειτουργεί and προβάλλεται could swap by grammar and only sense («η αίθουσα προβάλλεται») ruled the swap out, while the active distractor «προβάλλουν» was ruled out by agreement alone: the passive, the point of the gap, was never tested.
- True/false statement 4, «Ο αφηγητής δεν έχει ακόμη κιθάρα που να είναι δική του», was the text's own words («Δεν έχω ακόμη δική μου κιθάρα»): matching, not reading.
- Comparison: Dimitris says «όσα έμαθα στο σχολείο δεν φτάνουν», which made «στο σχολείο» a defensible answer to «Πώς ξεκίνησε να μαθαίνει», though he learned at a φροντιστήριο. The same row refused natural answers: «με μαθήματα» for him; «ίντερνετ», «με το ίντερνετ», «χωρίς φροντιστήριο» for Katerina; and «δυο ώρες».
- Discussion: after her loneliness, Maria said «Τώρα δουλεύω στο τραπέζι της κουζίνας», a second problem (no desk) for the row «Ποιο είναι το πρόβλημά της». The problem cells refused «νιώθει μοναξιά», «τα έργα», «πέφτει το ίντερνετ».
- The matching task's father and the comparison's learner were both called Δημήτρης, two people with one name in one reading part.
- Photo `ask`: the bag is on the floor beside the woman's chair, not under it.

The traps were kept: each row's own words decide them («όταν ήμουν δώδεκα χρονών», «Διαβάζω μία ώρα την εβδομάδα», «τώρα … διαβάζω μόνο δύο ώρες», «ξεκινά τη Δευτέρα δεκαπέντε Ιουλίου», «Εγώ … δουλεύω από το σπίτι τέσσερις μέρες»). The drafter's guesses for the picture were right: the waiter puts down meatballs and chips, there are olives, white cheese and two dips, and a book sticks out of the woman's bag. No key was wrong.

## Key and teaching fixes (9)
- Gap text: now «Σήμερα ο κινηματογράφος {3}» and «όλες οι ταινίες {4}», with «προβάλλονται» in the bank for «προβάλλεται». λειτουργεί is the only singular verb for {3}; at {4} the plural active «προβάλλουν» agrees but makes the films the ones who show something, with no object, so the passive «προβάλλονται» is the one answer and the voice is what is tested, as in forms 1 and 2. The explain says so.
- True/false 4 is now «Ο αφηγητής παίζει ακόμη με την κιθάρα κάποιου από την οικογένειά του» (true), against «προς το παρόν χρησιμοποιώ την κιθάρα της αδελφής μου»: the reader must link the sister to the family. Two true, two false, as before.
- Comparison: «όσα έμαθα στο σχολείο» is now «όσα έμαθα στο φροντιστήριο».
- Comparison: the cells accept «με μαθήματα», «σε μαθήματα», «με δασκάλα», «πήγαινε σε φροντιστήριο» for Dimitris; «ίντερνετ» and its forms, «με εφαρμογή στο κινητό», «χωρίς φροντιστήριο», «χωρίς δάσκαλο» for Katerina; «δυο», «δυο ώρες».
- Discussion: Maria's later line is now «Κι εγώ, αν είχα παρέα στο σπίτι, θα δούλευα πιο ευχάριστα. Τώρα δεν μιλάω με κανέναν μέχρι το βράδυ»: the same problem, said again, with the bridge's unreal condition.
- Discussion: the problem cells accept «νιώθει μοναξιά», «είναι μόνη (της)», «δεν βλέπει κανέναν»; «τα έργα», «θόρυβος από τα έργα / τον δρόμο»; «πέφτει το ίντερνετ», «διαδίκτυο», «κακή σύνδεση»; the days «δυο».
- Matching: the father is now Παύλος.
- Photo `ask` (en, tr): the bag is «on the floor by her chair».
- Explains: the comparison's «(the four hours were at school)» is now «when he was a pupil»; the discussion's list of what is only imagined names the new line (company at home).

## Greek fixes (4)
- Discussion: Dina's «Πριν, το γραφείο ήταν κοντά στο σπίτι μου, γι' αυτό τώρα κερδίζω μόνο είκοσι λεπτά» (the office has not moved) is now «Το γραφείο είναι κοντά στο σπίτι μου, γι' αυτό κερδίζω μόνο είκοσι λεπτά».
- Gap text: an open-air cinema has no «αίθουσα»; it is «ο κινηματογράφος».
- Gap text: «Οι ταινίες αρχίζουν» right after «όλες οι ταινίες» is now «Το πρόγραμμα αρχίζει».
- Notes: «γιατί οι ώρες στην αυλή είναι πολλές» (a sports centre by the beach) is now «γιατί θα είναι πολλές ώρες έξω και ο ήλιος είναι δυνατός».

Checked and kept: the passive «θα χωριστούν», «περιλαμβάνεται», «γίνονται»; reported speech «μού είπε ότι η ηλικία δεν έχει σημασία, αρκεί να εξασκούμαι», «μου είπαν ότι θα το εξετάσουν»; «αν και ντρεπόμουν», «Αν και δουλεύεις μόνη»; «Αν είχα περισσότερο χρόνο, θα έγραφα», «αν είχα πιο ήσυχη γειτονιά, θα δούλευα»; «Αν δεν το λύσουν, θα αναγκαστώ»; «Σε όποιον έχει ένα όνειρο», «ό,τι κι αν γίνει», «ώστε να είναι όλα ασφαλή». The models (warm-up, photo, role-play, the friendly e-mail of 152 words) are at the level and match their prompts. The rubrics are form 1's wording; they were not compared with an official paper.

## Words beyond the book
χορτοφάγος (a matching key's link), θερινό σινεμά and προβάλλω are in the book's lists; η λειτουργία is, λειτουργώ is not, but it is explained and decided by agreement. φροντιστήριο is in no chapter or list and is a key word: it is the word every learner in Greece meets for a private language school, it is glossed, and the cell now also takes «μαθήματα», so it is fair at B1. κυλικείο and υπότιτλοι (the gap text, not keys) are fair and glossed; τραπεζομάντιλο appears only in the photo model and is a transparent compound (τραπέζι + μαντίλι). ηλικιωμένος, βάφω, φυτεύω and οθόνη in the added sentences are already explained by a list or a glossary.

## Lengths
The rule for the three B1 forms, set in `review/b1-form-2.md`: every reading text, the gap text included, is 150–200 words (§6.2), with 4 gaps. This form's gap text was 104 words; it is now 150, with sentences that add no place a bank word could fit (the residents painted the chairs, planted flowers and fixed the screen with the help of an old man who once worked there; children under twelve go in free). Form 1's gap text (89) is left to be lengthened. Other lengths: matching notices 14–19 words, the true/false text 152, the comparison pair 153 and 165, the notes talk 294, the discussion 361.

## Parallel with forms 1 and 2
Same task order, counts and points; the gap task now tests voice at one gap in all three forms (οργανώνει / οργανώνεται, εφαρμόζεται / εφαρμόζει, προβάλλονται / προβάλλουν). This form's comparison has the hardest row of the three («Πώς ξεκίνησε να μαθαίνει», a short description rather than a number), offset by its long accepted list; its notes have one changed plan (the start date), against two in form 2. Judged even within the borderline band.

## Validate
`oknos validate content/open/level-tests`: valid; a note that 3 tappable words of this form find no meaning (Έβαψαν, έφτιαξαν, φύτεψαν), forms of explained words from the added sentences. The glossary patch for them is kept outside the pack with form 2's (forms only: Έβαψαν → βάφω, έφτιαξαν → φτιάχνω, φύτεψαν → φυτεύω); with it applied in memory, the pack has 2096 of 2096 tappable words explained. No question-count note for `level-b1`. `oknos validate content/open`: valid; the expected note that open texts have no shipped clip. `tests/test_levels.py` with `tests/test_lookup_coverage.py`: all pass except the two lookup-coverage tests, which fail on exactly the six forms the patch maps (forms 2 and 3 together).

## Left for a person
- Apply the glossary patch (six forms, with form 2's) to `content/open/level-tests/glossary.json`.
- Lengthen form 1's gap text to about 150 words.
- The listening texts are single `tts` strings; the discussion's three speakers are told apart by the names they say («Ναι, Χρήστο», «Εσύ, Ντίνα»), and Christos's second turn only by elimination. Voicing with three voices (`scripts/ship_voice.py`) is not done.
- The rubrics were not compared with an official paper.

## Count
Greek fixes: 4. Key and teaching fixes: 9 (no key was wrong; the gap rebuilt so that grammar decides and the passive is tested, 1 statement reworded so that reading decides, 2 sentences removed that made a second answer defensible, 2 accepted lists completed, a name changed, the photo `ask` and two explains corrected). Text lengthened: the gap text, 104 to 150 words.
