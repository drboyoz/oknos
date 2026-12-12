"""Lesson rings and checkmarks count what is learned; the gate to the next lesson counts what was answered
(2026-12-12). A ring fills by secure + known items, as Words and Progress count "learned" (`session.status_of`),
and shows its check only at all of them; the next lesson still opens at MASTERY of items answered right once,
and a lesson reached never locks again."""

import math
from datetime import datetime

from oknos import curriculum, db, packs, scheduler, session


def _setup(catalog):
    db.set_clock(lambda: datetime(2026, 1, 5, 9, 0))
    conn = db.open_db()
    packs.sync_items(conn, catalog)
    prog = curriculum.progress(conn, catalog)
    keys = sorted(k for k, idx in prog.assigned.items()
                  if idx == 0 and k not in prog.pooled and catalog.items[k][1].status == "ok"
                  and curriculum.core(catalog.items[k][1]))
    assert len(keys) == prog.stages[0]["core"] > 5
    return conn, keys


def _set(conn, keys, interval, reps=1):
    with conn:
        for k in keys:
            scheduler.save(conn, scheduler.State(item_key=k, due_at="2026-01-06", interval_days=interval, reps=reps))


def _learned_as_words_counts(conn, keys):
    states = scheduler.all_states(conn)
    return sum(1 for k in keys if session.status_of(states.get(k)) in ("secure", "known"))


def test_answered_once_opens_the_next_lesson_but_does_not_fill_the_ring(learner, catalog):
    conn, keys = _setup(catalog)
    need = math.ceil(curriculum.MASTERY * len(keys))
    _set(conn, keys[:need], 1)                                   # answered right once: interval 1, nothing secure
    st = curriculum.progress(conn, catalog, record=True).stages[0]
    # the gate, unchanged: 80% answered right once and the lesson is done, the next one current
    assert st["answered"] == need and st["answered_share"] >= curriculum.MASTERY
    assert st["mastered"] and st["state"] == "done"
    assert curriculum.progress(conn, catalog).current == 1
    # the ring and its check: nothing learned yet
    assert st["learned"] == 0 and st["share"] == 0 and st["complete"] is False


def test_the_ring_agrees_with_words_and_checks_only_at_all_learned(learner, catalog):
    conn, keys = _setup(catalog)
    _set(conn, keys[:-1], 6)                                     # all but one secure
    _set(conn, keys[-1:], 2)                                     # one still learning
    st = curriculum.progress(conn, catalog, record=True).stages[0]
    assert st["learned"] == _learned_as_words_counts(conn, keys) == len(keys) - 1
    assert st["share"] == round((len(keys) - 1) / len(keys), 3)
    assert st["state"] == "done" and st["complete"] is False      # passed, not all learned: no check
    _set(conn, keys[-1:], 21)                                    # the last one known
    st = curriculum.progress(conn, catalog).stages[0]
    assert st["learned"] == _learned_as_words_counts(conn, keys) == len(keys)
    assert st["share"] == 1 and st["complete"] is True


def test_a_lesson_reached_never_locks_again(learner, catalog):
    conn, keys = _setup(catalog)
    _set(conn, keys, 1)
    assert curriculum.progress(conn, catalog, record=True).current == 1
    _set(conn, keys, 0, reps=0)                                  # every item lapsed afterwards
    prog = curriculum.progress(conn, catalog)
    assert prog.current == 1 and prog.stages[0]["state"] == "done"
    assert prog.stages[0]["learned"] == 0 and prog.stages[0]["complete"] is False


def test_the_api_carries_both_counts(learner, client):
    st = client.get("/api/curriculum").json()["stages"][0]
    assert {"learned", "share", "complete", "answered", "answered_share", "mastered", "state"} <= set(st)
    assert st["complete"] is False and st["learned"] == st["answered"] == 0
