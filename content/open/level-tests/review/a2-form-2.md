# Review: A2 level test, form 2

Drafted by Sonnet, reviewed by Opus on 2026-12-05, against `docs/design/EXAM-AND-LEVEL-TESTS.md` §5 (direction B, A2) and §6.2, the blueprint `exams/level-a2.json`, the chapters `intro` and lessons 1–24, `items/words-a1.json` and `words-a2.json`, the official history syllabus (`ylh_ellinikis_istorias_politismou.pdf`, downloaded and read with `oknos extract`), the open history bank `content/open/open-a2-history/`, the open A2 practice bank `content/open/open-a2-tasks/`, and forms 1 and 3 with the review notes of A1 forms 1–2 and A2 form 1 (the standard).

## What was checked
- A blind solve of all 46 scored questions (history 15, listening 15, reading 16) from the stimulus, the `tts` text, the prompt and the options alone, written down before any `answer` or `explain` was read, then compared with the keys.
- Every history fact against the syllabus; every history string against the syllabus for a run of five words or more; every question, pairing and era entry against the open history bank, form 1 and form 3.
- Every Greek string against lessons 1–24 (all Greek strings of the 25 chapters and their practice items) and the A1/A2 lists, word by word for the ones not found.
- Every text against the chapters, the other A1 and A2 forms, the open A2 practice bank and the open everyday pack for shared runs of five words or more and for the same situation.
- Each key for a second defensible answer; each distractor for a stated reason; each `explain` (en, tr) for the deciding words.
- The two photos of the speaking card against its `ask` and model; lengths, traps and true/false balance against forms 1 and 3.
- `oknos validate` of the pack and of all open content; `tests/test_levels.py`.

## Blind solve
46 of 46 answers agreed with the keys. The blind solve still flagged 9 questions:
- Gap text: «ωραία» fitted gap 4 («με … θέα») and gap 5 («τα νερά είναι …») by grammar and by sense (the drafter's flag).
- History mcq5: «Μεσοπόλεμος» answered itself from its parts (μέσο + πόλεμος) against a prompt that said "between the two wars" (the drafter's flag).
- Places: dialogue 5 («Πού θέλετε να πάτε; — Στο αεροδρόμιο. Πόσο κάνει;») also fits a ticket desk at the station; dialogue 1 said «κινητό» for the category «στο μαγαζί με τα κινητά».
- Message: the distractor «Σάββατο» was ruled out by «την» alone, and «βρέχει» fitted no gap, so no distractor needed listening.
- Dialogue: q2's six and nine and q3's present and wine were never heard; neither question had a trap.
- Notices: the gym's towel statement and the building's bicycle statement copied the notice; the building's technician statement and the cheese price were decided by matching a day or a digit.

The review found more:
- The Kemal half-sentences reproduced the syllabus's «ο Μουσταφά Κεμάλ οργάνωσε τον τουρκικό στρατό και …» (eight words).
- The bus notice (the line no longer passes the square, the stop moves) is the practice bank's `o2t-r-busline`; the gym notice used the bank's own name, «Δύναμη»; places dialogue 2 shared «ένα εισιτήριο για τη Λάρισα» with the bank.
- The writing task (a friend visits your town for a weekend; what you will do, when she arrives, what to bring) is the situation of `b1-form-1`'s writing task, word for word in places.
- The role-play (buying clothes in a shop, «Έχετε το μεγάλο μέγεθος; … θα το πάρω») was answered by places dialogue 4 of the same form.
- The form said "bring" three times: the message (ομπρέλα), the dialogue (γλυκό) and the writing task.

## Key and teaching fixes (19)
- Gap text: rebuilt so each gap takes one word: «Το δωμάτιο είναι {3}» takes only καθαρό (καθαρός is masculine, ωραία cannot be said of το δωμάτιο), «με {5} θέα» only ωραία; «τα νερά είναι καθαρά» is no longer a gap.
- History mcq5 is replaced: «Μετά το 1974, η γλώσσα του κράτους και του σχολείου είναι…» (η δημοτική; η καθαρεύουσα was the state's language before, ancient Greek never). Its frame no longer repeats the bank's h-mcq-13.
- Places 5 now opens with the driver's «Πού πάμε;»; places 1 says «Το τηλέφωνό μου είναι πολύ παλιό. Θέλω ένα καινούργιο»; places 2 goes to Βόλο.
- Message: «Τετάρτη» (never said) and «επτά» (said, the time of the pizza) are the distractors; both fit a gap by grammar, so listening decides. Gap 5 is now «μπροστά στο {5}» (περίπτερο), not a third "bring".
- Dialogue q2: Maria «δουλεύω μέχρι τις έξι», so six is a heard trap. q3: Nikos offers wine, Maria says «Όχι, κρασί έχω. Φέρε ένα γλυκό».
- History match: «Το 1922 ο στρατός του Μουσταφά Κεμάλ» + «νίκησε τους Έλληνες στη Μικρά Ασία»; «Στο τέλος του 19ου αιώνα» instead of the syllabus's «Στα τέλη του 19ου αιώνα».
- History mcq2: the prompt no longer needs «τον εαυτό τους» («Οι άνθρωποι του Βυζαντίου έλεγαν ότι είναι…»); the explain gives the distractors' reasons.
- The bus notice is replaced by a ferry timetable to Hydra (Sunday has no 8:00 ship; children up to 5 free): two statements that need reading (T, F).
- Gym: renamed «Άλμα»; the towel statement is now «Στην πισίνα το γυμναστήριο σάς δίνει πετσέτα» (false: «φέρτε … την πετσέτα σας»).
- Supermarket: the cheese statement is now «Δύο κιλά ντομάτες κάνουν τέσσερα ευρώ» (true, from «2 ευρώ το κιλό»).
- Building: «Την Τρίτη το βράδυ μπορείτε να πάρετε το ασανσέρ» (false) and «Τρεις μέρες το ασανσέρ δεν δουλεύει» (true, Monday to Wednesday).
- Writing: a new friendly task, not a visit: you missed Anna's birthday party with a fever; say sorry and why, ask about the party, suggest a coffee. New must_include, model (43 words) and explain.
- Role-play: a new card, phoning about a flat from an ad (how many bedrooms, the rent, when to see it), lesson 14's situation and nowhere else in this form.
- Picture model: the man puts a tea on the counter (he does not hand it over); both pictures show the woman's red bag with a book in it, which the model now uses as the thing that is the same.

True/false keys now read T F | F F | T F | T T | F T: 5 true, 5 false, no fixed pattern. Dialogue keys 1, 0, 2, 0, 2. Every changed `explain` quotes the deciding words in English and Turkish.

## Greek and level fixes (17)
- Postcard: Anna wrote «έφτασα», «βρήκα», «πάω» and then «κάνουμε», «πίνουμε», «φάγαμε» with no one else there: all first person singular now.
- Postcard: «καφέ» (the A1 list has it only as "brown") is now «καφετέριες»; «μόνο» (B1 list) is dropped; «Ήθελα πολύ να είσαι εδώ!» is now «Θα ήθελα να είσαι κι εσύ εδώ!»; the key «γυρίσω» (the A2 list has γυρίζω only as "turn") is now «τηλεφωνήσω» (lesson 16, «θα τηλεφωνήσω»).
- Message: «Πρώτα» (in no chapter) is gone; «θα βρέχει» (never shown) is gone; «Τηλεφώνησέ μου αύριο», form 1's ending, is now «Πες μου αύριο αν έρχεσαι» (lessons 21, 22).
- Dialogue: q1's «Θέλει να τον καλέσει» (καλώ is not taught) is now «Θέλει να έρθει ο Νίκος στη γιορτή της».
- History mcq1: «Ένα άγαλμα ενός νέου άντρα» is now «Ένα άγαλμα νέου άντρα».
- Museum: «Ανοιχτά» (no neuter plural subject) is now «Ωράριο:»; «δωρεάν», «κάτω από 12 ετών» and «η είσοδος είναι ελεύθερη» (lesson 4 teaches ελεύθερος as "single") are now «μπαίνουν χωρίς εισιτήριο».
- Gym: «δική σας πετσέτα» (δικός is not taught) is now «την πετσέτα σας».
- Building: «Προς όλους» and «Ο τεχνικός» (B1 list) are gone; «γιατί το φτιάχνουμε» (φτιάχνω, A2 list).
- Personal model: «Έχω μια αδελφή και δύο γονείς» is now «Μένω με τους γονείς μου και την αδελφή μου»; «Κάναμε μπάνιο» is now «Κολυμπήσαμε» (lesson 19); the morning no longer copies the open everyday pack («ξυπνάω στις επτά, πίνω έναν καφέ»).
- Picture model: «σε ένα καφέ» is now «σε μια καφετέρια».

Checked and kept: «αργά» meaning "late" (lesson 16 glosses it so: «Θα έρθουμε στις δέκα, λίγο αργά»), «γείτονες» (lesson 22), «περπάτα» (περπατώ, A1 list; imperative of lesson 21), «Πάρε», «Φέρε» (lesson 21), «θα φάμε» (lesson 15), «έφτασα», «βρήκα», «έφαγα» (lesson 19), «αν έρχεσαι» (αν, lesson 22), «χρονών» (lesson 22), «Ήμουν», «είχα» (lesson 19), «Χρόνια πολλά», «γενέθλια» (lesson 22), «αγγελία», «ενοίκιο», «επιπλωμένο» (lesson 14), «φτιάχνουμε» (lessons 15, 19).

## History
Every fact is in the syllabus: Democritus and the atoms; Iktinos and Kallikrates as the Acropolis's architects; Mystras as a centre of learning; emigration to the United States at the end of the 19th century; Kemal's army in 1922; the kouros; the Byzantines as «Ρωμαίοι»; the farmers' «αγροτικό ζήτημα»; Cyprus a British colony until 1960; δημοτική the official language after 1974; Thucydides, Sophocles, Androutsos, the Empire of Nicaea, the Treaty of Sèvres. No history string now shares five words in a row with the syllabus (the section names in `source` aside). No question, pairing or era entry repeats the bank, form 1 or form 3; the era entries sit on no boundary (Androutsos, born 1788, is placed by 1821 as form 1 placed Botsaris).

## Parallel to forms 1 and 3
| | form 1 | form 2 | form 3 |
|---|---|---|---|
| notices (words, mean) | 31.8 | 29.6 | 30.0 |
| message | 47 | 49 | 43 |
| places | 90 | 95 | 93 |
| dialogue | 121, 12 lines | 130, 12 lines | 128, 12 lines |
| gap text | 87 | 84 | 89 |
| writing model | 45 | 43 | 50 |

(Counted as words and numbers; the gap text without its gap marks.) Options: 3 per question, banks of 7 and 8, 7 places, as in form 1. Traps: a heard and an unheard distractor in the message (form 1: one ruled out by «την», one unheard, so this message is a little harder); a heard wrong answer in four of the five dialogue questions. Leaving out the history part, rubrics and repeated stimuli, the form holds 1,043 running Greek words; outside lessons 1–24 and the A1/A2 lists, and not a regular form of a taught or listed word, are only names (Πέτρος, Ναύπλιο, Ύδρα, Ιωαννίνων, Άλμα, Φρέσκο), «Αρχαιολογικό», and «καφετέριες», all with a meaning in the lookup or the glossary patch below.

## Validate
`oknos validate content/open/level-tests`: valid; no question-count or listed-order note for this form. Its one note is two tappable words without a meaning, «Άλμα» and «καφετέριες»: a glossary patch (forms καφετέριες → καφετέρια; name Άλμα) was handed over with this review instead of being written into `glossary.json`, which another reviewer was editing at the time; with it applied this form has no word without a meaning (checked on a patched copy). The other notes are other forms'. `oknos validate content/open`: valid, with the usual note about open texts without a shipped clip. `tests/test_levels.py` passes.

## Left for a person
- The glossary patch above must be applied to `glossary.json` (add-only).
- The item ids `a2f2-read-ploio` (now a ferry notice) no longer match their content; the mock lists the ids, and this review edited the items only. Rename both together if wanted.
- History here leans on less central facts than form 1 (the kouros, Kallikrates, Mystras, the Empire of Nicaea against form 1's Olympia, Homer, the first king). They are all syllabus facts; say if a more even spread is wanted.
- «Ένα άγαλμα νέου άντρα» keeps a genitive (lesson 22); the alternative «που δείχνει» needs δείχνω, which no chapter teaches.
- A1 form 1 and A2 form 1 notes say «αργά» is taught only as "slowly"; lesson 16 also glosses it as "late".
- The listening texts are single `tts` strings; the two voices and the shipped clips are not made.

## Count
Greek fixes: 17 (6 Greek and naturalness, 11 level). Key and teaching fixes: 19 (no blind-solve disagreement; 9 questions with a second reading, a giveaway or no trap, 3 history wordings, 4 texts that repeated the practice bank or another form, and the writing, role-play and picture-model changes).
