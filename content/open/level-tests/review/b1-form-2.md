# Review: B1 level test, form 2

Drafted by Sonnet, reviewed by Opus on 2026-12-05, against `docs/design/EXAM-AND-LEVEL-TESTS.md` §5 (direction B, B1) and §6.2, the blueprint `exams/level-b1.json`, the real exam `exams/b1-keg.json` (its tasks and `beyond_a2`), the chapter `b1-bridge` and lessons 1–24, `items/words-a1|a2|b1.json`, and the reviewed form 1 (`items/b1-form-1.json`, `review/b1-form-1.md`). The Centre for the Greek Language's sample papers were not opened.

## What was checked
- A blind solve of all 36 scored questions (reading 18: matching 4, true/false 4, gap text 4, comparison table 6; listening 18: notes 9, comparison table 9) from the texts, the `tts` strings, the rows and the options alone, written down outside the repository before any `answer` or `explain` was read, then compared with the keys. Every cell was filled by hand and checked against its accepted list as `checking.check_typed` reads it (case and a leading article ignored, accents tolerated, nothing else normalised).
- The drafter's traps: twelve years since nursing school against ten at the hospital, a twelve-hour shift against four days; three years in the village against seven at this school; the opening first set for 3 March and the hour first set at eight; the students' card at eight euros; the DVDs' two for one week; last year's twenty euros at the taverna; Lina's first thought of eight o'clock.
- Each key for a second defensible answer; each distractor for a reason it is wrong; each `explain` (en, tr) for whether it quotes the words that decide.
- Every Greek text for correctness and naturalness, the B1 grammar against `b1-bridge` and lessons 22–23, the speaker turns of the three-person discussion, the photo against its `ask` and model answer, the words the book does not teach.
- Word counts against §6.2 and against forms 1 and 3; `oknos validate` of the pack and of all open content; `tests/test_levels.py` with `tests/test_lookup_coverage.py`.

## Blind solve
36 of 36 answers agreed with the keys. But the blind solve flagged 6 questions, cells or texts:
- Giannis's job: his brother «είναι καθηγητής στο λύκειο», a planted trap for the «Δουλειά» row, and the key refused «καθηγητής». The book's word list glosses both ο δάσκαλος and ο καθηγητής as "teacher" / "öğretmen", so a learner going by the book could defend «καθηγητής» for a man who teaches; the trap tested a distinction the book never draws.
- The same text: «Μετά ζήτησα να μετακομίσω στην Πάτρα και εδώ δουλεύω επτά χρόνια» (he works at a school outside Patras, and a teacher asks for a transfer, not to move), and the brother's advice to work in the centre «επειδή εκεί οι μισθοί είναι υψηλότεροι» (a state teacher's pay does not depend on the neighbourhood). «Όταν οι γονείς μου λένε ευχαριστώ» read as "my parents" without the accent of «μού».
- Notes: the row «Ανοίγει κάθε μέρα στις … το πρωί» against the talk's «κάθε μέρα εκτός από την Κυριακή», and the story hour refused «Σάββατο στις 11», a natural note within the rubric's three words.
- Discussion: the second speaker (Thodoris) was known only by elimination, and the talk is one `tts` voice; and the times refused «21:00», «20:00», «19:30», the way many write times, as did Rena's «σπίτι της Ρένας».
- Days: the accepted list held «τέσσερα μέρες», «τέσσερα ημέρες», which are not Greek.
- Gap text: «Κάθε σπίτι θα πάρει τέσσερις κάδους» and then «Οι κάδοι θα μπουν έξω από κάθε πολυκατοικία»: every home's bins outside every block.

The traps were kept: each row's own words decide them («Εδώ στο νοσοκομείο δουλεύω τα τελευταία δέκα χρόνια», «Δουλεύω στο σχολείο πέντε μέρες», «αποφασίσαμε ότι θα ανοίγουμε στις εννιά», «φέτος … γύρω στα είκοσι πέντε»). No key was wrong.

## Key and teaching fixes (7)
- Comparison: the brother now «δουλεύει σε μια τράπεζα» and says Giannis should change jobs, as the bank pays more. The job row keeps «δάσκαλος» and its variants, and does not take «καθηγητής»: with no brother who is one, only a learner who swaps the text's word writes it. The explain says why (a primary-school teacher is a δάσκαλος; a καθηγητής teaches at a secondary school or a university).
- Comparison: the ungrammatical «τέσσερα μέρες…» forms are gone from Eleni's days; the counting form «τέσσερα» alone is kept.
- Notes: the row is now «Ανοίγει στις … το πρωί».
- Notes: the story hour also accepts «Σάββατο στις 11», «Σάββατο στις έντεκα», «Σάββατο 11:00», «Σάββατο (το) πρωί».
- Discussion: Lina ends her turn «Εσύ τι λες, Θοδωρή;» and Thodoris his «Εσύ, Ρένα;», so each of the three is named as they first speak.
- Discussion: the times accept «21:00», «20:00», «19:30» (and «9 / 8 το βράδυ»); Rena's place «σπίτι της Ρένας», «στης Ρένας»; Thodoris's «ταβέρνα της γειτονιάς».
- Photo model: «Ίσως έλυσε ένα πρόβλημα, γιατί συνήθως η δουλειά … θέλει υπομονή» followed from nothing in the picture, and «θα ήθελα να δουλεύω εδώ …, ενώ δεν θα ήθελα να έχω πολλή γραφειοκρατία» contradicted itself. It now reasons from the picture («Ίσως η γυναίκα ήρθε για ένα πιστοποιητικό, γιατί κρατάει την ταυτότητά της στο χέρι») and gives a reason and a reservation («αν και ίσως θα κουραζόμουν να κάθομαι όλη μέρα»). The explain's example follows the prompt («σε ένα τέτοιο γραφείο»).

The picture matches the `ask`: the woman with a bag on her shoulder (a book in it) and an ID card, the person behind the desk handing her a paper, the plant, the sunny window with a public building.

## Greek fixes (9)
- Discussion: «Αυτό είναι πολλά για μένα» is now «Είναι πολλά για μένα».
- Comparison: «Όταν οι γονείς μου λένε ευχαριστώ» is now «Όταν οι γονείς των μαθητών μού λένε ευχαριστώ».
- Comparison: «Μετά ζήτησα να μετακομίσω στην Πάτρα και εδώ δουλεύω επτά χρόνια» is now «Μετά ήρθα σε αυτό το σχολείο και δουλεύω εδώ επτά χρόνια».
- Comparison: the false fact about teachers' pay in the centre is gone with the brother's new job.
- Notes: «που ξανανοίγει μετά από τρεις μήνες έργα» is now «που ξανανοίγει αφού έμεινε κλειστή τρεις μήνες για έργα».
- Notes: «στο ίδιο κτίριο όπως πάντα» is now «στο ίδιο κτίριο, όπως πάντα».
- Gap text: every block of flats gets the four bins, placed «μπροστά στην είσοδο».
- Warm-up model: «αν και ήταν δύσκολη, βγήκε πολύ νόστιμη» (the pie difficult) is now «αν και ήταν δύσκολο».
- Writing model: «έμεινα έξι νύχτες … δεν έμεινα ικανοποιημένος» is now «δεν ήμουν ικανοποιημένος»; «θα απευθυνθώ στον Σύλλογο Καταναλωτών» and «να με ενημερώσετε γραπτώς για τις ενέργειες που θα κάνετε», above the level, are now «θα ζητήσω βοήθεια από μια ένωση καταναλωτών» and «Παρακαλώ να μου απαντήσετε γραπτώς». 145 words.

Checked and kept: the passive «εφαρμόζεται» (key) against «εφαρμόζει», «ανακαινίστηκε»; reported speech «ο γιατρός μού είπε ότι πρέπει να κινούμαι», «με ρώτησε αν θέλω», «Της απάντησα ότι δεν μπορώ», «μου λέει ότι θα έπρεπε»; «Αν είχα περισσότερα χρήματα, θα ταξίδευα» (the bridge's unreal condition); «Αν και πονούσαν», «Ό,τι κι αν γίνει», «Όποιος θέλει», «Όσοι έχουν», «ώστε να», «χωρίς να καταλάβει», «Αν μας πει …, θα πάμε»; the role-play's «Αν χαμηλώνεις …» (habitual, every night: correct, and the model says the same). The rubrics are form 1's wording; they were not compared with an official paper.

## Words beyond the book
ασανσέρ is in the book's list. ανακύκλωση, βάρδια (the gap and comparison texts, not keys) are fair at B1: the environment and work are B1 exam topics, and both are glossed. The gap keys εφαρμόζεται and να ξεχωρίζουν are in no chapter or list; the gaps are decided by grammar (voice after «Το νέο σύστημα», «να» after «πρέπει»), which is what the B1 gap task tests, and both are glossed. πέρυσι and φέτος (the discussion) are absent from the book, as form 1's review noted.

## Lengths
One rule for the three B1 forms: **every reading text, the gap text included, is 150–200 words** (§6.2), and half length halves the questions, not the texts, as form 1's review set for the comparison. The gap task keeps 4 gaps at about 37 words a gap (the exam's is 7 gaps in 150–200 words). This form's gap text was 118 words; it is now 153, with two sentences that add no place a bank word could fit (the rest of the rubbish goes in the green bins as before; the employees will visit each block in the first month). Form 3's is now 150. **Form 1's is 89 and must be lengthened to the floor** for the three forms to be parallel (§6.2: lengths within 10%); it was not edited here. Other lengths: matching notices 15–22 words, the true/false text 156, the comparison pair 165 and 154, the notes talk 302 (the specification's 300), the discussion 370 (350–400).

## Parallel with forms 1 and 3
Same task order, counts and points. Each table has a planted distractor per cell, two of them plans changed in the talk (as form 1's departure and form 3's start date). This form's comparison rows (a job, years, days) are the easiest to write of the three, since each answer is one word or number; its discussion is the longest (370 words). Judged even within the borderline band.

## Validate
`oknos validate content/open/level-tests`: valid; a note that 3 tappable words of this form find no meaning (κουραζόμουν, περάσουν, υπόλοιπα), all forms of glossed or listed words from the new sentences. The glossary patch for them (and form 3's three) is kept outside the pack, as this review does not edit `glossary.json` (forms only: κουραζόμουν → κουράζομαι, περάσουν → περνάω, υπόλοιπα → υπόλοιπος, and form 3's three; every lemma is already explained). With the patch applied in memory, the pack has 2096 of 2096 tappable words explained. No question-count note for `level-b1`. `oknos validate content/open`: valid; the expected note that open texts have no shipped clip. `tests/test_levels.py` with `tests/test_lookup_coverage.py`: all pass except the two lookup-coverage tests, which fail on exactly the six forms the patch maps (forms 2 and 3 together).

## Left for a person
- Apply the glossary patch (six forms) to `content/open/level-tests/glossary.json`.
- Lengthen form 1's gap text to about 150 words (the rule above).
- The book's list glosses ο δάσκαλος and ο καθηγητής both as "teacher" / "öğretmen"; a word-list fix ("primary-school teacher" / "ilkokul öğretmeni"; "secondary-school teacher, professor" / "ortaokul-lise öğretmeni, profesör") would teach the distinction.
- The listening texts are single `tts` strings; the discussion's three speakers are told apart by the names they say. Voicing with two or three voices (`scripts/ship_voice.py`) is not done.
- The rubrics were not compared with an official paper.

## Count
Greek fixes: 9. Key and teaching fixes: 7 (no key was wrong; 1 planted trap replaced because the book cannot support it, 1 row reworded, 3 accepted lists completed or cleaned, the discussion's speakers named, the photo model reasoned from the picture). Text lengthened: the gap text, 118 to 153 words.
