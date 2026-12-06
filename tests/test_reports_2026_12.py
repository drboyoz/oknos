"""Fixes from the learner's reports of 2026-12-06 (flags 25, 27, 28, 29) and the coach's to-do list."""

from __future__ import annotations

import random
from types import SimpleNamespace

from oknos import lint, session, voice
from oknos.checking import quiz_meaning


def word(tr, en=None):
    return SimpleNamespace(tr=tr, en=en)


def test_a_meaning_never_gives_the_greek_answer_away():
    # Flag 29: πάω's meaning was "gitmek (πήγα, θα πάω)": asked for πάω, the prompt said it.
    assert quiz_meaning(word("gitmek (πήγα, θα πάω)"), "tr") == "gitmek"
    assert quiz_meaning(word("yedi (7); επτά diye de yazılır"), "tr") == "yedi (7)"
    assert quiz_meaning(word("sent (avronun yüzde biri); dakika (çoğul λεπτά)"), "tr") == "sent (avronun yüzde biri); dakika"
    assert quiz_meaning(word("ev"), "tr") == "ev"
    assert quiz_meaning(word("ελληνικός"), "tr") == "ελληνικός"  # nothing else left: the whole meaning


def test_quiz_cards_use_the_meaning_without_its_greek(catalog):
    words = [(k, p, i) for k, (p, i) in catalog.items.items() if getattr(i, "type", None) == "vocab"]
    distract = session.Distractors(words)
    key, pack, item = next(w for w in words if "alphabet" not in (w[2].topics or []))
    item = item.model_copy(update={"tr": "gitmek (πήγα, θα πάω)", "el": "πάω"})
    card = session.vocab_card(key, pack, item, "tr", "meaning_el", distract, random.Random(1), None)
    assert card["prompt"] == "gitmek"
    card = session.vocab_card(key, pack, item, "tr", "el_meaning", distract, random.Random(1), None)
    assert "gitmek" in card["options"] and not any("πάω" in o for o in card["options"])


def test_an_alphabet_card_shows_the_letters_and_asks_the_sound(catalog):
    # Flag 27: ι, η, υ, ει and οι all say "i"; "which letters make i?" has five right answers.
    words = [(k, p, i) for k, (p, i) in catalog.items.items() if getattr(i, "type", None) == "vocab"]
    key, pack, item = next(w for w in words if w[0] == "open-alphabet/d-oi")
    card = session.vocab_card(key, pack, item, "tr", "meaning_el", session.Distractors(words), random.Random(1), None)
    assert card["direction"] == "el_meaning" and card["prompt"] == "οι"
    assert card["options"].count("i") == 1  # ει's "i" is never a second right option


def test_a_letter_pair_in_a_list_is_not_a_word_ending_in_sigma():
    assert lint.check_text("κ, π, τ, ξ, ψ, μπ, ντ, γκ, τσ, τζ") == ([], [])
    assert lint.check_text("Ο φίλοσ μου")[0]


def test_a_service_out_of_credits_is_left_out_for_the_rest_of_the_run(monkeypatch, learner):
    assert voice._spent("401 Unauthorized {\"status\": \"quota_exceeded\"}")
    assert voice._spent("402 Payment Required")
    assert voice._spent("429 Too Many Requests: quota exceeded for the month")
    assert not voice._spent("429 Too Many Requests")
    assert not voice._spent("no connection (TimeoutError)")

    calls = []

    class Broke(voice.Provider):
        def ready(self, keys, profile):
            return None

        def make(self, text, role, keys, lang="el"):
            calls.append(text)
            raise voice.Refused("401 Unauthorized quota_exceeded")

    broke = Broke("elevenlabs", {"f": "a", "m": "b"}, None, label="x", family="eleven")
    for text in ("Ένα.", "Δύο.", "Τρία."):
        assert voice.make(text, "f", chain=[broke], keys={}, profile={}, own=True) is None
    assert calls == ["Ένα."] and broke._out
