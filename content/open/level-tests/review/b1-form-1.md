# Review: B1 level test, form 1

Drafted by Sonnet, reviewed by Opus on 2026-12-05, against `docs/design/EXAM-AND-LEVEL-TESTS.md` §5 (direction B, B1) and §6.2, the blueprint `exams/level-b1.json`, the real exam `exams/b1-keg.json` (its tasks and `beyond_a2`), the chapter `b1-bridge` and lessons 1–24, and `items/words-a1|a2|b1.json`. The Centre for the Greek Language's sample papers were not opened.

## What was checked
- A blind solve of all 36 scored questions (reading 18: matching 4, true/false 4, gap text 4, comparison table 6; listening 18: notes 9, comparison table 9) from the texts, the `tts` strings, the rows and the options alone, written down before any `answer` or `explain` was read, then compared with the keys. Every table cell was filled by hand and then checked against the accepted list as `checking.check_typed` reads it (a leading article is optional, accents are tolerated, nothing else is normalised: «7 μέρες», «60 ευρώ» or «με αυτοκίνητο» must be listed to be right).
- The drafter's traps: the departure first set at 7 and then moved to 7:30, 35 minutes without traffic against 40 in the morning, members 25 against others 30.
- Each key for a second defensible answer; each distractor for a reason it is wrong; each `explain` (en, tr) for whether it quotes the words that decide.
- Every Greek text for correctness and naturalness, the B1 grammar (passive, reported speech, real and unreal conditions, concessive clauses) against what `b1-bridge` and lessons 22–23 teach, the speaker turns of the three-person discussion, the photo against its `ask` and model answer.
- Word counts against §6.2, `oknos validate` of the pack and of all open content, `tests/test_levels.py` with `tests/test_lookup_coverage.py`.

## Blind solve
36 of 36 answers agreed with the keys. But the blind solve flagged 6 questions or cells:
- Gap 2: the distractor «επειδή» fits by grammar and can be argued by sense («the adults will clean the beach because the children will be playing in the sand»).
- Petros's "how he goes to work": he took the metro and then a small bus, and the key accepted «μετρό» alone (half the answer) and «μετρό και λεωφορείο», but not «με το μετρό και με λεωφορείο».
- True/false statement 1 was the text's own words («μεταφέρθηκε … της πόλης») and the text itself did not hold together: «άλλαξα δουλειά και το γραφείο μου μεταφέρθηκε» (a new job's office is not "moved").
- Antonis's days: «7 μέρες», «επτά μέρες» and Vasso's «10 μέρες», the natural answers to «Πόσες μέρες έμειναν», were marked wrong, as were «60 ευρώ» and «45 ευρώ».
- Sign-up deadline: «16 Απριλίου» and «Πέμπτη 16 Απριλίου» (three words, within the rubric's «μία έως τρεις λέξεις») were marked wrong.
- The discussion's turns: Sofia said «Θα ρωτήσω και τον Πέτρο αν θέλει να έρθει» to a Petros who is there and answers «Φυσικά θέλω», and Eleni said «Εγώ δεν θα μπορούσα» and then «Αν είχα ποδήλατο, θα το δοκίμαζα».

The three traps were kept: each row's own words decide them («Αναχώρηση» after «αποφασίσαμε να φύγουμε στις επτά και μισή»; «Πόσα λεπτά κρατάει το πρωί» against «το πρωί … σαράντα λεπτά»; «Τα μέλη» and «Οι υπόλοιποι» in separate rows). No key was wrong; the faulty questions were reworded and the accepted lists completed.

## Key and teaching fixes (14)
- True/false statement 1 is now «Ο αφηγητής δεν άλλαξε δουλειά, αλλά η εταιρεία του πήγε σε άλλη περιοχή της πόλης» (true), against the text's «η εταιρεία όπου δουλεύω μεταφέρθηκε στην άλλη άκρη της πόλης»: the reader must understand the passive, not match it.
- Gap text: «επειδή» is replaced in the bank by «για να», which cannot stand before «θα» (lesson 23), so gap 2 has one answer, «ενώ». The explain says why.
- Reading comparison: the first row is now «Πώς πήγαν εκεί», not «Πώς ταξίδεψαν», because the longer texts name a plane not taken and a bike and a bus used on the island.
- Reading comparison: every cell lists its natural variants («με αυτοκίνητο», «αμάξι», «καράβι», «60 ευρώ», «60 €», «7 μέρες», «επτά ημέρες», «μία εβδομάδα», «10 μέρες»…).
- Notes: the deadline accepts the day, the date or both («Πέμπτη», «16 Απριλίου», «Πέμπτη 16 Απριλίου», «16/4»); the time «εφτάμισι», «επτάμισι», «7 και 30»; the price «25 ευρώ», «30 €»; the tour «ξενάγηση» or «ξεναγό(ς)» (the guide is named in the talk and is what the tour is).
- Discussion: Petros now takes only the metro, so his cell has one answer («μετρό»); his higher price is because he lives outside the city, which he repeats later («μένω αρκετά μακριά»).
- Discussion: the minutes accept «40 λεπτά», the money «30 ευρώ», and Sofia's «0», «τίποτα», «δεν πληρώνει», «δωρεάν».
- Matching explain: it quoted «ψάχνει δουλειά», which is not in the text; it now quotes «έχασε τη δουλειά του», names Petros's «βγήκε στη σύνταξη» (the link to «πάνω από εξήντα ετών») and says why the free CV workshop is not his.
- Matching rubric: the en and tr said "each person" while the Greek says «κάθε πρόταση»; they now say "each sentence (each person)".
- Reading comparison explain: rewritten for the new traps (the plane, the bus and the bike on the island, the half hour to the sea, the two-hour walk).
- Discussion explain: rewritten; it names Eleni's summer plan to cycle as the trap (today she takes the bus).
- Notes explain: says that «μέχρι την ημέρα της εκδρομής» is for calling off, not for signing up.
- Photo: the `ask` says "green hoodie" (the picture), not "sweater".
- Photo model: its last sentence, «…ενώ το καλοκαίρι προτιμώ τη θάλασσα από το βουνό», followed from nothing in the picture; it now reasons from it: «Επειδή η γυναίκα έχει πετσέτα, νομίζω ότι πηγαίνουν στη θάλασσα».

## Greek fixes (7)
- True/false text: «άλλαξα δουλειά και το γραφείο μου μεταφέρθηκε» is now «η εταιρεία όπου δουλεύω μεταφέρθηκε».
- «με ρωτούσε κάθε πρωί αν φόρεσα κράνος» is now «αν φοράω κράνος», the reported question with the present, as the bridge teaches («Με ρώτησε αν έχω το κλειδί»).
- Discussion: «Θα ρωτήσω και τον Πέτρο αν θέλει να έρθει» is now «Θα έρθεις κι εσύ μαζί μας, Πέτρο;», and the answer «Φυσικά θα έρθω, Σοφία».
- Discussion: «Εγώ δεν θα μπορούσα. Αν είχα ποδήλατο, θα το δοκίμαζα…» is now «Δεν ξέρω, Σοφία. Αν είχα ποδήλατο, θα το δοκίμαζα, αλλά δεν έχω κάνει ποτέ ποδήλατο στην πόλη» (the bridge's unreal condition, kept).
- Discussion: «χρειάζομαι δύο εισιτήρια» (with a monthly card) is gone with the bus.
- Writing: «τι θα κάνετε αν βρέχει» is now «αν βρέξει» in the prompt, the model and the explain: one coming weekend, the real condition with the once-only form (lesson 22, the bridge).
- Warm-up model: «Στον ελεύθερο χρόνο μου μου αρέσει» is now «Στον ελεύθερο χρόνο μου, μου αρέσει».

Checked and kept: the passive «μεταφέρθηκε», «οργανώνεται» (distractor), «γίνεται», «θα συναντηθούμε»; reported speech «μού είπε ότι πηγαίνει», «Μου είπαν ότι … έχει»; «Αν και φοβόμουν», «Αν και η θάλασσα ήταν…», «Καθώς ο καιρός…», «ενώ» in contrast; «όποια ώρα κι αν φύγω»; «Όσον αφορά την τιμή»; «κάτω των δώδεκα ετών»; the role-play's «Αν συμφωνείς, θα…». The rubrics are the exam's usual wording («Συμπληρώστε τα κενά…», «Ακούστε … δύο φορές», «Παιχνίδι ρόλων»); they were not compared with an official paper.

## Lengths
§6.2 sets B1 texts at 150–200 words, and half length halves the questions (the exam's comparison has 12 cells, this one 6), not the texts. At 101 and 88 words the comparison's pair was together one exam text, and the true/false text would have been the reading part's only text at exam length. Both texts are now at the floor: Antonis 151 words, Vasso 150 (names aside), each with one more distracting fact (a two-hour walk; the plane not taken, the bus on the island) and no new number that could answer a row. The part's texts and notices now come to about 720 words in 20 minutes. The true/false text is 156 words, the notes talk 290 (the specification's 300), the discussion 354 (350–400). The gap text is 89 words for 4 gaps (the exam's has 7); it was not lengthened, see below.

## Validate
`oknos validate content/open/level-tests`: valid for this form apart from a note that 6 tappable words find no meaning: άκουσαν, άλλαξε, πέτρινες, σταματήσαμε, υπήρχε, φάνηκαν, all from the new sentences. The glossary entries they need are in a patch kept outside the pack (this review does not edit `glossary.json`: the words σταματάω and φαίνομαι, and the six forms); with the patch applied to a copy, the pack (as it stood before `a2-form-2` appeared) is valid with 1194 of 1194 tappable words explained. No question-count note for `level-b1`: reading 4 + 6 + 4 + 4, listening 9 + 9, writing 1, speaking 3. At the time of the last run the pack also showed two problems in `a2-form-2.json` (a missing picture, a mock naming an item that was skipped), another form being drafted at the same time, not this one. `oknos validate content/open`: valid; the expected note that open texts have no shipped clip yet. `tests/test_levels.py` with `tests/test_lookup_coverage.py`: 27 passed, 2 failed, both in lookup coverage (an open word without a meaning): this form's 6 words until the patch is applied, and `a2-form-2`'s 17.

## Left for a person
- Apply the glossary patch (σταματάω, φαίνομαι and six forms) to `content/open/level-tests/glossary.json`.
- Words in the form that the book teaches nowhere, in no chapter and in none of the three word lists, all glossed (or glossed once the patch is in): πούλμαν, κοχύλια, ποδηλατόδρομος, μεταχειρισμένο, λιακάδα, πορτμπαγκάζ, σύνταξη, λέσχη, συμμετοχή, εντατικό, ετήσια, περιλαμβάνει, ιδιοκτήτρια, ξενάγηση, αφηγητής (in three statements), σταματάω, φαίνομαι. Some are fair B1 exam words; but «Δήλωση συμμετοχής» is a row label and «ξενάγηση» a key, which is why the key also takes «ξεναγός» (A1 list). Also absent from the whole book: νομίζω, τίποτα, πέρυσι, φέτος, which every B1 text uses; a chapter gap, as «απόγευμα» was for A2. The 95% share was not measured by lemma (no lemmatiser was run); by exact form, 388 of 2211 running Greek words are not in the book's files, most of them regular inflections.
- The gap text is 89 words with 4 gaps; the exam's gap text is longer with 7. Lengthen it to about 150 if the form's balance check wants every text at the floor.
- The rubrics were not checked against an official paper. The match rubric says «κάθε πρόταση» where the left column is people.
- Petros pays more for the metro than Eleni for the bus «επειδή μένω έξω από την πόλη»: a simplification of Athens fares, judged harmless.
- The listening texts are single `tts` strings; the discussion has three speakers told apart only by the names they say. Voicing with two or three voices (`scripts/ship_voice.py`) is not done.
- The B1 test measures the exam more than the book (§4): the bridge is one chapter, so an early try is expected to show gaps in vocabulary rather than in grammar.

## Count
Greek fixes: 7. Key and teaching fixes: 14 (no key was wrong; 3 questions reworded or their distractor replaced so that one answer is defensible, 4 accepted lists completed so that natural answers score, 1 row relabelled, 4 explains rewritten, the photo's `ask` and model fixed). Texts lengthened: the two comparison texts, to 151 and 150 words.

## Length
Under the rule set in `b1-form-2.md` (every B1 reading text, the gap text included, 150–200 words with 4 gaps), the gap text went from 89 to 155 words (counted as forms 2 and 3 count, gap marks included). The 4 gaps, their keys and the bank are unchanged. Added, all statements of fact or advice with no slot for a bank word: the group's start (three years ago, five friends, now over fifty members), last year's haul (over two hundred bags, mostly plastic bottles and caps), that this time plastic and glass go for recycling, the end time (one o'clock), and advice to wear a hat and comfortable shoes because the beach gets hot early. Words the book lacks were swapped for its own: «πέρσι», not «πέρυσι»; «αυτή τη φορά», not «φέτος»; no «κάδος» or «σκιά». The translation (en, tr) follows the text; the explain is unchanged, as nothing around a gap changed. Two forms were added to `glossary.json` (μάζεψαν → μαζεύω, τελειώσει → τελειώνω).

Blind check, the lengthened text read with the bank only: {1} «οργανώνει» alone (subject «η ομάδα», object «μια μεγάλη εκδήλωση»); {2} «ενώ» alone (a finite «θα» clause on each side, so not «για να»); {3} «εγγραφούν» alone (plural «Όσοι»); {4} «δωρεάν» alone (an adverb before a comma). «οργανώνεται», «εγγραφεί» and «για να» fit no gap, and the new sentences use no bank word and cue none. `oknos validate content/open/level-tests`: valid, 2105 of 2105 tappable words explained; `tests/test_levels.py` with `tests/test_lookup_coverage.py`: 29 passed.
