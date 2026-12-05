# Review: A2 level test, form 3

Drafted by Sonnet, reviewed by Opus on 2026-12-05, against `docs/design/EXAM-AND-LEVEL-TESTS.md` §5 (direction B, A2) and §6.2, the blueprint `exams/level-a2.json`, the chapters `intro` and lessons 1–24, `items/words-a1.json` and `words-a2.json`, the official history syllabus (`ylh_ellinikis_istorias_politismou.pdf`, downloaded and read with `oknos extract`), the open history bank `content/open/open-a2-history/`, the open A2 practice bank `content/open/open-a2-tasks/`, and forms 1 and 2 with the review notes of A1 forms 1–2 and A2 form 1 (the standard).

## What was checked
- A blind solve of all 46 scored questions (history 15, listening 15, reading 16) from the stimulus, the `tts` text, the prompt and the options alone, written down before any `answer` or `explain` was read, then compared with the keys.
- Every history fact against the syllabus; every history string against the syllabus for a run of five words or more; every question, pairing and era entry against the open history bank, form 1 and form 2.
- Every Greek string against lessons 1–24 (all Greek strings of the 25 chapters and their practice items) and the A1/A2 lists, word by word for the ones not found.
- Every text against the chapters, the other A1 and A2 forms, the open A2 practice bank and the open everyday pack for shared runs of five words or more and for the same situation.
- Each key for a second defensible answer; each distractor for a stated reason; each `explain` (en, tr) for the deciding words.
- The two photos of the speaking card against its `ask` and model; lengths, traps and true/false balance against forms 1 and 2.
- `oknos validate` of the pack and of all open content; `tests/test_levels.py`.

## Blind solve
46 of 46 answers agreed with the keys. The blind solve still flagged 7 questions:
- History match: «Μετά το 1922 οι πρόσφυγες από τη Μικρά Ασία» also paired with «έφυγαν από τα χωριά και πήγαν στις πόλεις» (most refugees settled in the north and in the big cities, the syllabus says), so two pairings were defensible.
- Message: both distractors were ruled out without listening («τρίτου» is a genitive and fits no gap; «άρρωστος» cannot follow «η δασκάλα»), and the gap text's last sentence («Την Τρίτη δεν υπάρχει μάθημα») ruled Tuesday out of gap 1 by reading. The listening extra «άρρωστος» (the drafter's flag) was a grammar item, not a listening one.
- Dialogue: q3's sixty and a hundred and q5's umbrella and book were never heard; the questions had no trap.
- Notices: the cinema's rain statement («Όταν βρέχει, δεν υπάρχει ταινία») copied the notice («Αν βρέχει, δεν έχουμε ταινία»).

History mcq2 (the drafter's flag) was kept: the Arabs had come in the 7th century and the Slavs lived to the north, so only «οι Τούρκοι» are the new people on the eastern border in the 11th century; the explain now gives both reasons.

The review found more:
- The listening dialogue was lesson 16's story (a weekend in Ioannina, by bus, a hotel by the lake for about eighty euros with breakfast, a boat on the lake) and repeated form 1's message (the bus at eight in the morning from the station; bring a jacket, it is cold at night): a learner could answer from memory.
- The gap text (a letter about the first days at a new job near home, «γι' αυτό» walking there, kind colleagues) was the practice bank's `o2t-r-gap-job`; the library notice (borrow books for two weeks, bring a photo and an ID for a card) was `o2t-r-library`; the post office notice (a note on the door, bring the ID and the note) was `o2t-r-post`.
- Places: four of five dialogues reused other content («Έναν φραπέ και ένα νερό», lesson 7; «Ένα ψωμί και δύο τυρόπιτες», the open everyday pack; «Δύο εισιτήρια για την ταινία», A1 form 2 and the bank; «Πάτε στην Ομόνοια;», A1 form 2), and dialogue 5 (the Greek class on the first floor) repeated the message of the same form.
- Syllabus runs: mcq1's «ο πέμπτος και ο τέταρτος αιώνας» (six words), mcq5's question and key together the syllabus's sentence «Η Μεγάλη Βρετανία και οι Ηνωμένες Πολιτείες βοήθησαν τον Κυβερνητικό Στρατό», the match's «αγρότες έφυγαν από τα χωριά», and the era entry «Η ίδρυση του Ελληνικού Βασιλείου» (a section heading).
- The writing task (book a hotel room in Ioannina) was lesson 16's situation again, and its model came «με το λεωφορείο» and then asked about parking.
- The role-play (ask the way to the museum) had three moves where forms 1 and 2 have four or five.

## Key and teaching fixes (20)
- History match: «Μετά το 1922 το ελληνικό κράτος έδωσε» + «γη στους πρόσφυγες από τη Μικρά Ασία»; «Μετά τον Εμφύλιο πολλοί αγρότες» + «άφησαν τα χωριά τους για να βρουν δουλειά στις πόλεις». Only «έδωσε» takes «γη στους πρόσφυγες» and only a plural subject takes «άφησαν». «Στα χρόνια του Όθωνα άνοιξε» + «το Πανεπιστήμιο της Αθήνας».
- History mcq1: options in figures («Τον 5ο και τον 4ο αιώνα π.Χ.»), and the explain gives the distractors' reasons. mcq5: «ποιες χώρες έδωσαν βοήθεια στον στρατό της κυβέρνησης;», key «Οι Ηνωμένες Πολιτείες και η Βρετανία»; the explain says why Germany, Italy and Bulgaria are wrong (the occupiers of 1941–1944). Era: «Η ίδρυση του Βασιλείου της Ελλάδας».
- Message: «Η δασκάλα είναι {1}. Αυτή την εβδομάδα το μάθημα είναι την {2} …», with «Τρίτη» (heard: the cancelled day) and «πρώτο» (never said) as distractors; both fit a gap by grammar.
- Dialogue (five fixes): a new story, Stella asks Aris to Kalamata. Each question has a heard trap: q1 «Θα μείνω στο σπίτι» (Aris's plan), q2 Sunday morning (the castle), q3 «είκοσι πέντε ευρώ» (the bus ticket), q4 the castle (Sunday), q5 «Δεν θέλεις ομπρέλα». Keys 2, 0, 1, 2, 1.
- Gap text: a new letter, Ayşe's parents visit from Izmir. Distractors with a stated reason: «ήρθε» (singular, the subject is οι γονείς), «κουρασμένος» (masculine, the subject is η μητέρα). New translation; the old one left out two sentences.
- Places: five new dialogues (café, bakery, gym, bus, a school class), no run shared with other content; the cinema became a distractor because this form's reading has a cinema notice. Key 6, 3, 4, 1, 2.
- Notices: the library notice is now a street market moved from Wednesday to Thursday (T, F); the post office notice is now a hotel's breakfast and pool hours (T, F); the cinema's first statement is now «Την Τρίτη το εισιτήριο κάνει οχτώ ευρώ» (true, from «τις άλλες μέρες 8 ευρώ»); the flat ad is no longer lesson 14's (one bedroom, 380 euros) and its statements need reading («δύο υπνοδωμάτια», false; «Το μετρό είναι κοντά», true, from «Πέντε λεπτά από το μετρό»).
- Writing: the hotel is in Kavala; the model comes by car and asks «Το πρωινό είναι μέσα στην τιμή;».
- Role-play: five moves (greet; where is the museum; is it far; which bus goes there; where is the stop; thanks).
- Picture model: picture β shows the grandmother pointing, not saying where the kiosk is; the model now says only what is seen (her yellow bag, the kiosk behind them, the bus coming), and the `ask` says she points "ahead, towards" the kiosk.

True/false keys now read F T | T F | T F | F T | T F: 5 true, 5 false. Every changed `explain` quotes the deciding words in English and Turkish.

## Greek and level fixes (12)
- «ιδρύθηκε» and «λέγονται» (the passive comes in the B1 bridge) are now «άνοιξε» and «Ποιους αιώνες λέμε…».
- «δεν έχω τίποτα» (τίποτα is in no chapter and neither list) and «Έχεις βρει ξενοδοχείο;» (the perfect is not taught) are gone with the new dialogue («Βρήκες ξενοδοχείο;», lesson 19).
- The old gap text's key «καλέσω» (καλώ is not taught) and «με τα πόδια» (not taught as a phrase) are gone; so is its opening «Έχω ωραία νέα. Μένω κοντά στη θάλασσα», which led nowhere.
- «Κάνουν τρία ευρώ και είκοσι» is now «Τέσσερα ευρώ και πενήντα λεπτά», the book's way (lesson 7).
- Cinema: «μόνο» (B1 list) is dropped.
- Places: «Βάλτε» (no chapter shows βάζω's imperative) is now «Το εισιτήριο στο μηχάνημα, παρακαλώ»; «χυμό πορτοκάλι» is now «χυμό».
- Personal model: «η δουλειά μου μου αρέσει πολύ» is now «μου αρέσει πολύ η δουλειά μου»; «έκανα τηλέφωνο στη μαμά μου» is now «πήρα τηλέφωνο τη μαμά μου» (lesson 16, «θα σας πάρω τηλέφωνο»); «σε ένα γραφείο στο κέντρο» (the practice bank's words) is now «σε μια τράπεζα».
- Gym dialogue: «Πόσο κάνει τον μήνα;» (not «ο μήνας»).

Checked and kept: «Ούτε εγώ» (ούτε, lessons 9, 16), «θα κολυμπήσουμε» (κολυμπώ, A1 list; «κολυμπήσαμε», lesson 19), «να έρχομαι» for a habit (lesson 17), «ανοίξτε», «καθίστε», «διάβασε» (lesson 21), «Ενοικιάζεται» (lesson 14's ad), «ρεσεψιόν» (lesson 16), «λαϊκή» (lessons 7–13), «περπατήσαμε» (περπατώ, A1 list), «κουρασμένη» (A1 list), «εκδρομή» (A2 list), «Η Αθήνα τούς αρέσει» (lesson 13), «λένε ότι».

## History
Every fact is in the syllabus: theatre from religious ceremonies; the wall paintings of Byzantine churches; the University founded under Otto; land for the refugees after 1922; farmers leaving the villages for the cities after the Civil War; the classical period in the 5th and 4th centuries BC; the Turks on the eastern border in the middle of the 11th century; from 1875 the majority party forms the government; three zones of occupation; the United States and Britain helping the government's army; Euripides, the Macedonian Dynasty, the founding of the kingdom, Venizelos's land reform, the First World War. No history string now shares five words in a row with the syllabus (the section names in `source` aside). No question, pairing or era entry repeats the bank, form 1 or form 2, and no era entry sits on a boundary.

## Parallel to forms 1 and 2
| | form 1 | form 2 | form 3 |
|---|---|---|---|
| notices (words, mean) | 31.8 | 29.6 | 30.0 |
| message | 47 | 49 | 43 |
| places | 90 | 95 | 93 |
| dialogue | 121, 12 lines | 130, 12 lines | 128, 12 lines |
| gap text | 87 | 84 | 89 |
| writing model | 45 | 43 | 50 |

(Counted as words and numbers; the gap text without its gap marks.) Four notices were lengthened by a line each (a phone number, «Ελάτε νωρίς για φρέσκα φρούτα!», «Η ρεσεψιόν είναι ανοιχτή όλη μέρα.») and the letter by one sentence, to bring them within 10% of form 1. Options: 3 per question, banks of 7 and 8, 7 places, as in form 1. Leaving out the history part, rubrics and repeated stimuli, the form holds 1,004 running Greek words; outside lessons 1–24 and the A1/A2 lists, and not a regular form of a taught or listed word, are only names (Παπάς, Άρης, Στέλλα, Καλαμάτα, Αίγινα, Ακρόπολη, Καλαμαριάς, Καβάλα, «Άστρα», «Ο Πλάτανος») and «τάξη» (glossed).

## Validate
`oknos validate content/open/level-tests`: valid; no question-count or listed-order note for this form. Its one note is five tappable words without a meaning, «Ποιους», «άφησαν», «κολυμπήσει», «κολυμπήσουμε», «περπατήσαμε» («Ούτε» found its meaning once the other reviewer added ούτε): a glossary patch (the forms Ποιους → ποιος, άφησαν → αφήνω, κολυμπήσει and κολυμπήσουμε → κολυμπώ, περπατήσαμε → περπατώ) was handed over with this review instead of being written into `glossary.json`, which another reviewer was editing at the time; with it applied this form has no word without a meaning (checked on a patched copy). `oknos validate content/open`: valid, with the usual note about open texts without a shipped clip. `tests/test_levels.py` passes.

## Left for a person
- The glossary patch above must be applied to `glossary.json` (add-only).
- Four item ids no longer match their content: `a2f3-listen-kalamata-q1`–`q5` (now Kalamata), `a2f3-read-gap-goneis` (a parents' visit), `a2f3-read-laiki` (a street market), `a2f3-read-xenodocheio` (a hotel). The mock lists the ids, and this review edited the items only; rename both together if wanted.
- History mcq2 is easier for a Turkish speaker (the answer is «οι Τούρκοι»); mcq3 (1875) can be reasoned out from "democracy". Both are syllabus facts; say if a different pair is wanted.
- The message and places 5 are both about a class (an adult Greek class and a children's class); different situations, kept.
- The listening texts are single `tts` strings; the two voices and the shipped clips are not made.

## Count
Greek fixes: 12 (3 Greek and naturalness, 9 level). Key and teaching fixes: 20 (no blind-solve disagreement; 7 questions with a second pairing, a giveaway or no trap, 4 history wordings, 5 texts that repeated a chapter, the practice bank or another form, and the writing, role-play and picture-model changes).
