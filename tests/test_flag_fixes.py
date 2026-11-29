"""Fixes from the maintainer's flags of 2026-11-24 to 2026-11-30 (learner/coach/resolved-flags.json)."""

import random
from types import SimpleNamespace

from oknos import session
from oknos.packs import VocabItem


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
