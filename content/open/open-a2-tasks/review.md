# Review: A2 + history, listening and reading practice (`open-a2-tasks`)

Drafted by an agent, reviewed by Opus on 2026-12-05, against the blueprint `exams/a2ltr.json` (tasks `listening.fill`, `listening.mcq`, `listening.places`, `reading.notices_tf`, `reading.gapbank`), the chapters `intro` and lessons 1–24 of `oknos-book`, and `items/words-a1.json` and `words-a2.json`.

## What was checked
- A blind solve of all 114 scored answers (21 listening items: 20 gaps, 14 multiple-choice questions, 15 places; 17 reading items: 35 true/false statements, 30 gaps), listening from the `tts` text only, written to a scratch file before any `answer` or `explain` was read, then compared with the keys.
- Each key for a second defensible answer; each true/false statement for whether the notice alone decides it; each places set for one place per dialogue, with the two unused places fitting none; each bank word for whether exactly one word fits each gap, by meaning and not by an article that gives it away.
- The two traps the drafter set (Τετάρτη in the school message, said as the payment deadline; Σάββατο in the work message, said as the day off).
- Every Greek text for correctness, naturalness and the final -ν rule (lessons 3, 6, 17 and 21), and against what lessons 1–24 and the A1/A2 lists teach. Speaker turns of the three 10-line dialogues. The notices' dates against one calendar (4 March is a Monday throughout, as in 2024).
- Every `explain` (en, tr) for whether it is true and quotes the deciding words; the rubrics against the wording the repository's other A2 exam-format packs use.
- `oknos validate` of the pack and of all open content.

## Blind solve
114 of 114 answers agreed with the keys. The blind solve still found 7 faults that needed fixing: one gap with a second defensible word, one statement that was only partly true, one statement copied word for word from its notice, one places dialogue that said the answer's own word, and three gaps whose article or gender decided the answer without any listening. The review found 3 more: a factual slip in a notice, an illogical sentence around a gap, and a wrong Turkish word in one explanation.

The two traps:
- **Τετάρτη** (school) is kept. Both days take «την», so only the message decides, and Τετάρτη is said, but as the day to pay.
- **Σάββατο** (work) had no effect as drafted: «τη {1}» could only be Δευτέρα and «την {3}» only Τρίτη (final -ν), and «το Σάββατο» fits neither article. Now the gaps are «αρχίζει από {1}» and «{3} πρωί», so all three days fit both gaps by grammar and only the message decides. With this change the trap works and is kept.

## Key and teaching fixes (10)
- **Work message, gaps 1 and 3**: «τη {1}» / «την {3}» gave the day away by the article. Now «Το νέο ωράριο αρχίζει από {1}» and «Η συνάντηση είναι {3} πρωί», both everyday spoken Greek.
- **Work message, gap 5**: «τον {5}» ruled out the neuter τηλέφωνο. The distractor is now φάκελο (masculine, A2 list).
- **Landlord message, gap 3**: «για το {3}» ruled out the feminine κουζίνα. The distractor is now πλυντήριο (neuter, A2 list): a plumber could come for either, so only the message decides.
- **Name day, gap 2**: «Θα έχουμε φαγητό και {2}» also took δώρα (and, before elimination, γλυκό). Now «φαγητό και {2}: κρασί και χυμούς», so only ποτά fits.
- **Building notice, statement 1**: «Την Τετάρτη το πρωί δεν θα έχουμε νερό» was only partly true (the water goes off at 9:00). Now «στις 11:00 το πρωί».
- **Gym notice, statement 1** copied the notice word for word. Now «Σήμερα στις 7:00 το απόγευμα το γυμναστήριο είναι κλειστό» (true, because it closes at 6:00), so the learner has to read the notice.
- **Places, everyday, dialogue 5** said the answer's own word («μόλις βγήκε από τον φούρνο»). Now «Ναι, είναι φρέσκο, από τις έξι το πρωί. Θέλετε και μια τυρόπιτα;»; the supermarket is dialogue 4.
- **ΚΕΠ notice**: ID cards and passports are issued by the police, not by a ΚΕΠ. It now says «Για πιστοποιητικά κλείστε ραντεβού», and statement 3 is «Για ένα πιστοποιητικό…».
- **Greek classes, gap 3**: «Στην τάξη υπάρχουν μόνο δεκαπέντε μαθητές, γι' αυτό κάντε την εγγραφή σήμερα» did not follow. Now «Η τάξη έχει θέσεις μόνο για δεκαπέντε {3}».
- **Bus, question 3, Turkish explain**: σταθμό was translated as «durak» (a stop). It is now «istasyon».

One key changed with its word: the flat letter's gap 6 is now «Με {6}» → εκτίμηση (see below). The `explain` of every changed item was rewritten in English and Turkish to quote the deciding words. It now says why the traps and the new distractors are wrong (Σάββατο, φάκελο, πλυντήριο, δώρα). The `translation` of each changed gap text matches the new Greek.

## Greek and level fixes (10)
Seven were Greek or naturalness fixes:
- «Μην {6} την προσφορά» → «Μη {6}»: the -ν of μην drops before χ (lessons 17 and 21: «μη φας, μη δώσεις»), so the filled text read «Μην χάσετε». The explanation now says why.
- «γι' αυτό πηγαίνω εκεί μόνο δέκα λεπτά» ("I go there only ten minutes") → «γι' αυτό φτάνω εκεί σε δέκα λεπτά» (φτάνω, lesson 19).
- «Θέλω να σου πω όλα για τη δουλειά μου» → «Θέλω να σου τα πω όλα…», the idiomatic form.
- «Μέσα έχει το διαβατήριό μου» (impersonal έχει, not taught) → «Μέσα είναι το διαβατήριό μου».
- «την Κυριακή έχω γιορτή, γιατί γιορτάζει ο γιος μου»: «έχω γιορτή» means it is *my* name day. Now «έχουμε μια {1} στο σπίτι» (the «μια» also rules out δώρα).
- «Δωρεάν εξετάσεις» can also mean free exams. Now «Δωρεάν ιατρικές εξετάσεις» (ιατρικός, A2 list).
- Padding sentences that sat after a letter's or an ad's closing line were moved into place: the supermarket's «Σας περιμένουμε!» now ends the ad; the flat letter's «Ένας φίλος μου λέει ότι η γειτονιά είναι πολύ ήσυχη» now follows the first sentence, not «Ευχαριστώ πολύ»; the name-day letter's time comes before the practical details, and the children sentence now follows from the school friends.

Three replaced forms not taught by lesson 24:
- «Θα χαρούμε πολύ να σας {6}» (the irregular future of χαίρομαι, B1 list) → «Θέλουμε πολύ να σας {6}».
- «Τα δέματα δίνονται και το απόγευμα» (a passive of δίνω) → «Μπορείτε να πάρετε ένα δέμα από το εξωτερικό στις 4:00 το απόγευμα» (false, because parcels are handed out until 2:00).
- «Φιλικά» as the closing of a letter to an unknown landlord is not taught. Lesson 24 teaches «Με εκτίμηση», so the gap is now «Με {6}, Λέιλα Αϊντίν» with εκτίμηση in the bank.

Checked and kept: «Ξέρετε;» as an opener ("Did you know?"), «Πόσο χρονών» (lessons 22, 24), «λυπάμαι» (14), «ασανσέρ», «ισόγειο», «όροφο» (14), «μικρότερο» (23), «βεβαίως» (17), «Να φέρουν νερό» (subjunctive, lesson 17), «πιο αργά» in the bus notice (either "later" or "more slowly" makes the statement false), the street names Ερμού, Πατησίων, Σόλωνος, Κρήτης and the square Κλαυθμώνος (all real), and 166 for an urgent problem (the ambulance line).

## Level after the fixes
The grammar stays within lessons 1–24: present, the simple future, the aorist, the simple subjunctive after να, instructions and negative instructions, and -ομαι verbs (γίνεται, δανείζεστε, λυπάμαι; lesson 13).

The vocabulary goes beyond the book's chapters and A1/A2 lists. That is normal in real A2 notices and messages, but it is more than the README's "few other words". Words not in the chapters or the lists include ραντεβού, δωρεάν, άντρας, αστυνομία, τάξη, κάποιος, σύντομα, ιδιοκτήτης, πολυκατοικία, διαχειριστής, κομμωτήριο, υδραυλικός, εφημερεύον, πορτοφόλι, κρίκος, κρατάει, αγγελία, συμμετοχή, παιδίατρος and ιατρείο. Every one has a meaning on tap: from this pack's `glossary.json`, the open book's glossary or the shared open glossary. The README now says so.

## Validate
`oknos validate content/open/open-a2-tasks`: 38 items, valid; tap-a-word 622 of 622 words have a meaning (100%). `oknos validate content/open`: everything valid. The expected note says that open texts without a shipped clip are read by the browser voice. This pack's texts are among them.

## Left for a person
- «από Δευτέρα» and «Τρίτη πρωί» without the article are everyday Greek but not how lessons 3 and 10 show days. They were chosen so that the article does not give the day away. Say if a reworded note («Μέρα: …») would be better.
- «συνάντηση της πολυκατοικίας»: the real term is «γενική συνέλευση». The A2 word was kept.
- Gap banks keep some ordinary grammar clues (for example, φάρμακο is the only neuter noun for «Το {1} είναι έτοιμο»). That is usual in the format. Only the clues that made a listening gap answerable without listening were removed.
- The `tts` texts are single strings with dashes. The three 10-line dialogues and the 15 short ones need two voices when they are voiced (`scripts/ship_voice.py`). That is not done here.
- The rubrics follow the wording of the repository's other A2 exam-format packs. The official papers (private) were not opened for this review.

## Count
Greek fixes: 10 (7 Greek and naturalness, 3 level). Key and teaching fixes: 10 (no key wrong in the draft; one key changed with its word; 7 faults from the blind solve and 3 found in review, each with its explanation rewritten).
