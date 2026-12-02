"""Fixes from the maintainer's flags of 2026-11-24 to 2026-12-02 (learner/coach/resolved-flags.json)."""

import random
import re
from types import SimpleNamespace

from oknos import paths, session
from oknos.packs import FormItem, McqItem, VocabItem


def word(i: str, el: str, tr: str, **over) -> VocabItem:
    return VocabItem(id=i, type="vocab", skill="vocab", level="A1", el=el, en=tr, tr=tr, pos="noun", **over)


def test_an_alphabet_card_is_never_listen_and_pick():
    # Its voice reads an example word (σούπα for ου), so hearing it does not say which sound is asked.
    assert not session.listenable(word("d-ou", "ου", "u", topics=["alphabet"], say="σούπα"))
    assert session.listenable(word("v-elos", "το έλος", "bataklık"))


def test_a_doubtful_word_is_never_a_wrong_option():
    pack = SimpleNamespace(id="p")
    doubtful = word("v-petra", "η πέτρα για να περνάς το ποτάμι", "taş", status="needs_review")
    others = [word(f"v-{n}", f"λέξη{n}", f"anlam{n}") for n in range(6)]
    pool = session.Distractors([(f"p/{w.id}", pack, w) for w in [doubtful, *others]])
    for seed in range(30):
        picked = pool.pick(pack, others[0], lambda x: x.el, others[0].el, random.Random(seed))
        assert doubtful.el not in picked and len(picked) == 3


def test_a_long_verb_cue_offers_its_long_form(catalog):
    # πηγαίνω, they: the right option looks like its verb (πηγαίνουν), and the short form is named too.
    item = catalog.items["open-verbs-a1a2/f-pigaino-present-3pl"][1]
    assert item.options["1"][0] == "πηγαίνουν" and "πάνε" in item.answer["1"]
    assert "(= πάνε)" in item.explain.tr
    past = catalog.items["open-verbs-a1a2/f-kano-aorist-3pl"][1] if "open-verbs-a1a2/f-kano-aorist-3pl" in catalog.items else None
    assert past is None or past.options["1"][0] == "έκαναν"  # a past form keeps its augment


# ---------- flags of 2026-12-02 ----------

def _js() -> str:
    return (paths.WEB_DIR / "app.js").read_text(encoding="utf-8")


def test_the_answer_shown_is_the_form_the_card_offered():
    # Flags 16-18: the options held πηγαίνει, the feedback said "the answer is πάει", and no option
    # turned green. The answer shown is the accepted form among the card's options.
    from oknos.checking import check

    item = FormItem(id="f", type="form", skill="grammar", level="A1", text="Κάθε μέρα ο Νίκος {1} στη λαϊκή.",
                    answer={"1": ["πάει", "πηγαίνει"]}, options={"1": ["πηγαίνει", "θα πάει", "πήγε", "πάω"]})
    card = {"options": {"1": ["πήγε", "πηγαίνει", "πάω", "θα πάει"]}}
    assert check(item, card, {"answers": {"1": "πήγε"}}).answer == {"1": "πηγαίνει"}
    assert check(item, {}, {"answers": {"1": "πάει"}}).answer == {"1": "πάει"}  # typed: the first form


def test_every_verb_card_offers_its_first_form(full_catalog):
    # The verb pack's rule (scripts/build_verb_pack.py): the offered form comes first in the answer,
    # so verb tables and explanations name the form the learner saw.
    cards = [it for _, it in full_catalog.items.values() if isinstance(it, FormItem) and it.options]
    assert len(cards) > 400
    for it in cards:
        for gap, options in it.options.items():
            assert it.answer[gap][0] in options, it.id


def test_each_gap_of_a_form_card_is_coloured_by_its_own_result():
    # Flags 23-24: with one gap right and one wrong, both were drawn wrong.
    js = _js()
    feedback = js[js.index("function showFeedback("):]
    feedback = feedback[:feedback.index("\n}\n")]
    form = feedback[feedback.index('card.type === "form"'):feedback.index('card.type === "true_false"')]
    assert "result.parts.length && result.correct" not in form
    assert "gapOrder(" in form and "result.parts[i]" in form
    assert "function gapOrder(gaps)" in js


def test_transliterated_options_are_not_read_by_the_greek_voice(full_catalog):
    # Flag 21: options such as ikóna / eikóna had a speaker, and a Greek voice read Latin letters.
    js = _js()
    mcq = js[js.index("RENDERERS.mcq = "):js.index("RENDERERS.true_false = ")]
    assert "card.options.every(readsAsGreek)" in mcq
    from oknos import voice

    latin = [o for _, it in full_catalog.items.values() if isinstance(it, McqItem)
             for o in it.options if re.search("[a-z]", o) and not re.search("[Ͱ-Ͽἀ-῿]", o)]
    assert latin  # the intro chapter asks how words are read: kafés or káfes
    spoken = {t for t, _ in voice.texts(full_catalog)}
    assert not spoken & set(latin)


def test_an_item_may_ask_its_question_in_greek_too():
    # Flag 22: the question in Greek, every word tappable, its translation behind "Translate".
    from oknos import wordscan

    item = McqItem(id="m", type="mcq", skill="grammar", level="A1", prompt={"el": "Είμαι με την Αϊσέ."},
                   ask={"el": "Ποια πρόταση είναι σωστή;", "tr": "Hangi cümle doğru?"},
                   options=["Αϊσέ, πού δουλεύεις;", "Η Αϊσέ πού δουλεύει;"], answer=0)
    assert "Ποια πρόταση είναι σωστή;" in list(wordscan.item_texts(item))
    js = _js()
    rubric = js[js.index("function rubricLine("):]
    rubric = rubric[:rubric.index("\n}\n")]
    assert "ask?.el" in rubric and "translatable(greekText(ask.el" in rubric


def test_a_retired_word_is_never_a_card_but_still_explains(full_catalog):
    # Flag 19: αιχμάλωτος (prisoner, captive) was an A1 card. A word a learner does not need is
    # retired: never served, but tapped in a text it still gives its meaning.
    from oknos import lookup
    from oknos.packs import servable

    key = "oknos-book/v-aichmalotos"
    item = full_catalog.items[key][1]
    assert item.status == "retired" and item.source.get("retired")
    assert key not in {k for k, _, _ in servable(full_catalog, "tr")}
    entries, _ = lookup.Index(full_catalog).find("αιχμάλωτος")
    assert any(e.item_key == key for e in entries)
