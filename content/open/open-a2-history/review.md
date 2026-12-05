# Review of open-a2-history (2026-12-05)

An independent review of the 40 items (120 questions) by a reviewer who did not draft them (Claude Opus).

## What was checked

1. **Blind solve.** Every question was answered from its prompt and options alone, before reading any `answer` or `explain`, and the answers were written down; then compared with the keys. Every place where a second ending, option or era could be defended was counted as a fault, even when the one-to-one matching would resolve it.
2. **Facts.** The official syllabus (`ylh_ellinikis_istorias_politismou.pdf`, 17 pages, downloaded 2026-12-05) has a text layer: `oknos extract` read it with pdftotext, with no OCR and no garbled digits (the drafter's "1521 for 1821" came from an OCR pass, not from the PDF's own text). Every key was checked against it, and every year in the items (Greek, English and Turkish) appears in the syllabus. Each item's `source.section` was checked against where its facts are.
3. **Copied wording.** Each matched sentence (beginning + ending), each question with its keyed option, each option and each era entry was compared with the syllabus text, accents and punctuation folded, for runs of 5 or more words in the same order.
4. **Greek.** Every Greek sentence read for A2 level, grammar, cases, articles and monotonic accents; the English and Turkish `explain` lines read for truth and naturalness.
5. `uv run oknos validate content/open/open-a2-history` and `uv run oknos validate content/open`.

## Blind solve

**120 of 120 answers agreed with the keys before any fix.** No key was wrong. But 11 items had a defensible second answer (below), which the exam's one-to-one matching or a careful reader would resolve, yet a learner could argue.

## Fixes

### Copied wording (the largest problem): 6 match items rewritten, 7 multiple-choice items reworded

The README said no sentence of the syllabus was copied; that was not so. In the six match items, 35 of the 60 completed sentences shared a run of 5 or more words with the syllabus, 28 of them 6 or more (a hyphenated word counted as two), up to 13 (the Lausanne sentence, the Navarino sentence, the 1897 war, Venizelos "a young politician from Crete", the Asia Minor refugees). All 60 match sentences were rewritten in new words and structures, with the facts kept. Multiple choice: h-mcq-02, 12, 14, 21, 23, 25 and 30 were reworded (h-mcq-21, 25 and 30 had runs of 6, h-mcq-21's keyed option from the syllabus's glossary). After the fixes no run of 6 or more words is shared; the few runs of 5 left are a name with its date («Το 1261 ο Μιχαήλ Παλαιολόγος»), the EEC's full name, and h-mcq-27's question and answer read together («το 1936 ο Ιωάννης Μεταξάς»).

### Keys and ambiguity: 11 items

- **h-match-02:** «Οι Έλληνες νίκησαν» + «την Περσική Αυτοκρατορία» was grammatical and arguably true. Now Alexander's ending says he made a huge state after beating the Persians, and the Greeks' ending needs their beginning.
- **h-match-03:** the ending «στην Κωνσταντινούπολη» also fitted «Η Αγία Σοφία χτίστηκε» and «Ο Κωνσταντίνος Παλαιολόγος σκοτώθηκε»; and «Ο Κωνσταντίνος» alone could be either Constantine. Now «Ο Μέγας Κωνσταντίνος» moved the capital to «a city he himself founded».
- **h-match-04:** «Η Επανάσταση ξεκίνησε» + «στις 25 Μαρτίου» is the popular belief. Now the anniversary ending is nominative («η 25η Μαρτίου») and fits only «Η μέρα που γιορτάζουμε την Επανάσταση είναι».
- **h-match-05:** 1864 (Επτάνησα) and 1881 (Θεσσαλία, Άρτα) were told apart only by the gender of «ελληνικά/ελληνικές». Now both read «Το … η Ελλάδα / πήρε …», so the year decides.
- **h-mcq-03:** the keyed option («many poor citizens emigrated there») described, not explained, why colonies were founded. Now: many citizens were poor and had no land.
- **h-mcq-09:** «Ο Μέγας Κωνσταντίνος» as a distractor for who built Hagia Sophia: a first church of that name is often credited to him. Replaced by Michael Palaiologos.
- **h-mcq-14:** «Ο Φώτιος και ο Ρωμανός ο Μελωδός» as a distractor for who converted the Slavs: the syllabus says the Bulgarians became Christian under Photios. Replaced by Romanos and Anna Komnene; the question now also asks for the alphabet.
- **h-era-01:** «ο Ελευθέριος Βενιζέλος» was active in Crete before 1900 (two eras). Replaced by «το κίνημα στο Γουδί» (1909).
- **h-era-02:** «το Πολυτεχνείο», the school, dates from the 1830s. Now «η εξέγερση του Πολυτεχνείου» (1973).
- **h-era-03:** «ο Ιωάννης Μεταξάς» was already an officer in the war of 1897 (two eras). Now «η δικτατορία του Μεταξά» (1936).
- **h-era-04:** «η διώρυγα της Κορίνθου» was attempted in antiquity (Nero). Replaced by «η ένωση των Επτανήσων με την Ελλάδα» (1864).

The rewrite was then solved blind a second time; it found three new weak points, fixed before this note: the 1893 stem could take the Corinth canal ending (the canal opened in 1893), «να πολεμήσει με τους Έλληνες» could read "fight against the Greeks" (now «μαζί με»), and h-mcq-21's keyed option was not a noun phrase like the others.

### Facts and sources: 0 wrong keys, 5 `source.section` fixes

No key or explanation contradicted the syllabus. Sections corrected: h-match-02 (the Persian Wars are in part Α, not listed), h-match-04 (Byron is in the 19th century's glossary, not listed), h-mcq-05 (Phidias is in part Γ), h-mcq-29 (the Polytechnic is in part Δ only, not Γ), h-era-03 (it named the Enlightenment section for no entry, and Byron's glossary without its part). h-era-02 and h-era-04 follow their replaced entries.

### Greek and explanations: 4

- h-mcq-17 (Turkish): Kapodistrias was the first «yönetici» (κυβερνήτης), not «vali» (a provincial governor).
- h-mcq-11 (English, Turkish): "the Ottoman state was a different story" replaced by a plain statement.
- h-mcq-21: the keyed option made a noun phrase («Το όνειρο να γίνουν ελληνικά τα εδάφη όπου ζούσαν Έλληνες») like the other two.
- h-match-01's explanation ("the Lawgiver") and all match explanations were rewritten with their items.

The rest of the Greek was already correct A2 Greek. `glossary.json` got 45 entries for the new words (verbs in the past, «ήττα», «πρόσφυγες», «ανταλλαγή», «χρεοκοπία», the peoples of the Occupation and others) and lost 37 words and 2 names that no item uses any more; Aeschylus was kept in h-match-02.

## Validation

- `uv run oknos validate content/open/open-a2-history`: valid; tap-a-word 423 of 423 (100.0%).
- `uv run oknos validate content/open`: everything valid. The notes are about other packs, and about open texts without a shipped voice clip (this pack's texts have none yet; the browser voice reads them).

## Left for a person

- **The syllabus's own dates.** The items follow it, and three differ from the usual historians' dates: Constantine moves the capital in 324 (the city was inaugurated in 330), George I becomes king in 1864 (elected 1863), and the 395 division is by «Θεοδόσιος Β΄» (it was Theodosius I; the items name no ordinal). It also says Venizelos became prime minister in 1909 in its summary and 1910 in its main text; the items say 1910.
- **Two empresses Theodora.** h-match-03 and h-era-04 mean Theodora of the 9th century (the end of iconoclasm); h-mcq-14 names Justinian's Theodora of the 6th. Both are Byzantine, so no key depends on it, but a teacher may want to say so.
- **The Ionian Islands in 1864.** The syllabus says only that they became Greek; the items do not say from whom.
- Greek read by a native speaker: the review is by a model, as was the draft.
