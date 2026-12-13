"""Voyage evidence, lifelong finishes and the separate recall and repetition counts."""

from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from oknos import curriculum, db, listens, paths, podcast, quest, scheduler
from oknos.server import create_app

BOOK = "/api/quest/oknos-book"
LISTEN = BOOK + "/lesson-01/dialogues"


@pytest.fixture
def app(open_book, monkeypatch):
    monkeypatch.setattr(podcast, "shipped_dir", lambda: paths.CONTENT_DIR / "open-podcasts")
    with TestClient(create_app(), base_url="http://localhost") as client:
        yield client


def test_upgrade_preserves_old_answers(learner, monkeypatch, tmp_path):
    old = tmp_path / "old"
    old.mkdir()
    for path in paths.MIGRATIONS_DIR.glob("*.sql"):
        if int(path.name[:4]) < 8:
            (old / path.name).write_bytes(path.read_bytes())
    conn = db.connect()
    with monkeypatch.context() as m:
        m.setattr(paths, "MIGRATIONS_DIR", old)
        assert db.migrate(conn) == 7
    conn.execute("INSERT INTO items VALUES ('a','p','form','grammar',NULL,'B1','hash','then',NULL)")
    conn.execute("INSERT INTO attempts(item_key,ts,response_json) VALUES ('a','then','{}')")
    assert db.migrate(conn) == db.migrate(conn) == 8
    assert tuple(conn.execute("SELECT item_key, study_level FROM attempts").fetchone()) == ("a", None)
    for table in ("quest_finishes", "dialogue_listens"):
        assert not conn.execute(f"SELECT * FROM {table}").fetchall()
    conn.close()


def test_maps_read_existing_courses_without_writes(app):
    assert app.get("/quest/").status_code == 200
    assert app.get("/api/quest/missing").status_code == 404
    conn = db.open_db()
    before = conn.execute("PRAGMA data_version").fetchone()[0]
    for cid, counts in [("oknos-b1", [13]), ("oknos-b2", [13]), ("open-a1-b1", [7, 4, 1]),
                        ("oknos-book", [13, 12, 1])]:
        view = app.get("/api/quest/" + cid).json()
        assert [x["quests"]["total"] for x in view["levels"].values()] == counts
        assert list(view["levels"]) == [t["level"] for t in view["tests"]]
        assert view["totals"]["quests"]["left"] == sum(counts)
        assert view["totals"]["podcast"]["total"] == (0 if cid == "open-a1-b1" else sum(counts))
        assert not any(st["practice_keys"] for st in view["stages"])
    assert conn.execute("PRAGMA data_version").fetchone()[0] == before
    assert app.get("/api/courses").json()["active"] == "oknos-book"
    totals = view["totals"]
    assert totals["words"]["total"] == 877 and totals["verbs"]["total"] == 490
    assert len(view["verbs"]) == 52
    assert not any(k.startswith("history") for k in totals["remaining"])
    assert totals["remaining"]["intro"] == ["chapter", "practice", "podcast"]
    review = view["stages"][6]
    assert review["review"] and review["core"] == sum(s["words"] + s["forms"] for s in view["stages"][1:7])
    assert review["goal"] == 259 and review["activities"]["words"]["status"] == "absent"
    conn.close()


def test_play_self_report_and_undo(app):
    def blocks():
        return app.get(BOOK).json()["stages"][1]["dialogs"]

    chapter = app.get("/api/chapters/lesson-01").json()
    ids = [b["block_id"] for sec in chapter["sections"] for b in sec["blocks"] if b["type"] == "dialogue"]
    assert len(ids) == 2 and ids == [b["id"] for b in blocks()]
    assert app.post(LISTEN, json={"event": "play", "block_id": "bad"}).status_code == 422
    assert app.post(LISTEN, json={"event": "play"}).status_code == 422
    assert app.post(LISTEN, json={"event": "self"}).is_success
    assert [b["source"] for b in blocks()] == ["self", "self"]
    for _ in range(2):
        assert app.post(LISTEN, json={"event": "play", "block_id": ids[0]}).is_success
    app.post(LISTEN, json={"event": "self"})
    app.post(LISTEN, json={"event": "undo"})
    assert [b["source"] for b in blocks()] == ["play", None]
    st = app.get(BOOK).json()["stages"][1]
    assert st["activities"]["dialogues"] == {"done": 1, "left": 1, "total": 2, "status": "started"}
    assert not st["chapter"]["read"] and st["tried"] == 0


def test_first_finish_survives_undo_and_lapse(app, monkeypatch):
    # The last step here is an episode. Only its own course gets credit.
    meta = podcast.episode("book.lesson-01.tr")
    review = {**meta, "kind": "daily", "id": "review", "stage": None,
              "covers": [{"curriculum_id": "oknos-book", "stage_id": "lesson-01"}]}
    monkeypatch.setattr(podcast, "listing", lambda: [meta.copy(), review.copy()])
    conn = db.open_db()
    listens.record(conn, "review", "ended")
    cat = app.app.state.catalog
    p = curriculum.progress(conn, cat)
    keys = [key for key, i in p.assigned.items() if i == 1 and key not in p.pooled and curriculum.core(cat.items[key][1])]
    with conn:
        for key in keys:
            scheduler.record(conn, key, cat.items[key][1].type, True, 1)
    app.post(LISTEN, json={"event": "self"})
    app.post("/api/chapters/lesson-01/progress", json={"finished": True})
    st = app.get(BOOK).json()["stages"][1]
    assert st["missing"] == ["podcast"] and st["activities"]["review"]["status"] == "done"
    db.set_clock(lambda: datetime(2026, 12, 12, 10))
    url = "/api/podcasts/book.lesson-01.tr/listen"
    assert app.post(url, json={"event": "ended", "rendered": "old"}).is_success
    first = app.get(BOOK).json()["stages"][1]
    assert first["podcast"]["earlier"] and first["finished_at"] == db.now()
    assert first["activities"]["words"]["done"] == 0
    db.set_clock(lambda: datetime(2026, 12, 13, 10))
    app.post(url, json={"event": "listened"})
    app.post(LISTEN, json={"event": "undo"})
    with conn:
        for key in keys:
            scheduler.record(conn, key, cat.items[key][1].type, False, 0)
    view = app.get(BOOK).json()
    st = view["stages"][1]
    assert not st["mastered"] and st["finished"] and not st["missing"]
    assert st["finished_at"] == first["finished_at"] and st["activities"]["dialogues"]["left"] == 2
    assert view["totals"]["percent"] == 3 and view["levels"]["A1"]["quests"]["done"] == 1
    conn.close()


def test_check_credit_does_not_replace_reading_or_listening(app):
    conn = db.open_db()
    with conn:
        conn.execute("INSERT INTO stage_checks(curriculum,stage,started_at,passed) VALUES ('oknos-book','lesson-01','t',1)")
    st = app.get(BOOK).json()["stages"][1]
    assert st["activities"]["practice"]["status"] == "done"
    assert st["activities"]["check"]["status"] == "left"  # automatic credit
    assert st["missing"] == ["chapter", "dialogues", "podcast"]
    app.post("/api/podcasts/book.lesson-01.tr/listen", json={"event": "listened"})
    app.post("/api/chapters/lesson-01/progress", json={"finished": True})
    assert not app.get(BOOK).json()["stages"][1]["finished"]
    app.post(LISTEN, json={"event": "self"})
    assert app.get(BOOK).json()["stages"][1]["finished_at"]
    conn.close()


def test_repetitions_stamp_the_current_stage_and_estimate_first_learning(app):
    cat = app.app.state.catalog
    conn = db.open_db()
    p = curriculum.progress(conn, cat)
    forms = [(k, cat.items[k][1]) for k, i in p.assigned.items()
             if i == 15 and k not in p.pooled and getattr(cat.items[k][1], "cue", None)
             and cat.items[k][1].cue.lemma]
    key, item = forms[0]
    session = app.post("/api/session", json={"kind": "practice", "items": [key]}).json()

    def counts():
        return next(v["answers"] for v in app.get(BOOK).json()["verbs"] if v["lemma"] == item.cue.lemma)

    assert counts() == {}  # display
    for _ in range(2):
        assert app.post("/api/attempt", json={"session_id": session["session_id"], "item_key": key,
                        "response": {"answers": {gap: "λάθος" for gap in item.answer}}}).is_success
    assert counts() == {"A1": 2}  # even on a form placed in A2
    assert conn.execute("SELECT study_level FROM attempts").fetchone()[0] == "A1"
    assert app.get(BOOK).json()["target"]["source"] == "default"
    with conn:
        for k, _ in forms[:quest.MIN_SAMPLE]:
            for right in [1, 0, 1, 1, 1, 1]:
                conn.execute("INSERT INTO attempts(item_key, ts, response_json, correct) VALUES (?, ?, '{}', ?)",
                             (k, db.now(), right))
                scheduler.record(conn, k, "form", right, right)
    assert counts()["A2"] == 6 * sum(it.cue.lemma == item.cue.lemma for _, it in forms[:quest.MIN_SAMPLE])
    target = app.get(BOOK).json()["target"]
    assert target["source"] == "median" and target["value"] == 3
    conn.close()


def test_final_correct_answer_latches_before_next_session(app):
    cat = app.app.state.catalog
    conn = db.open_db()
    p = curriculum.progress(conn, cat)
    keys = [key for key, i in p.assigned.items() if i == 0 and key not in p.pooled and curriculum.core(cat.items[key][1])]
    form = next(key for key in keys if cat.items[key][1].type == "form")
    keys.remove(form)
    with conn:
        for key in keys[:75]:
            scheduler.record(conn, key, "vocab", True, 1)
    app.post("/api/podcasts/book.intro.tr/listen", json={"event": "ended"})
    app.post("/api/chapters/intro/progress", json={"finished": True})
    view = app.get(BOOK).json()
    assert view["totals"]["remaining"]["intro"] == ["practice"]
    session = app.post("/api/session", json={"kind": "practice", "items": [form]}).json()
    answers = {n: values[0] for n, values in cat.items[form][1].answer.items()}
    assert app.post("/api/attempt", json={"session_id": session["session_id"], "item_key": form,
                    "response": {"answers": answers}}).json()["correct"]
    assert conn.execute("SELECT finished_at FROM quest_finishes WHERE stage='intro'").fetchone()[0]
    assert app.get(BOOK).json()["stages"][0]["quest"]["status"] == "done"
    conn.close()


def test_all_main_quests_reach_100_without_extras(app):
    catalog = app.app.state.catalog
    cur = curriculum.active(catalog)
    conn = db.open_db()
    with conn:
        for st in cur.stages:
            if st.optional:
                continue
            conn.execute("INSERT INTO stage_checks(curriculum,stage,started_at,passed) VALUES (?,?,?,1)",
                         (cur.id, st.id, db.now()))
            conn.execute("INSERT INTO chapter_reads(curriculum,stage,opened_at,finished_at) VALUES (?,?,?,?)",
                         (cur.id, st.id, db.now(), db.now()))
            conn.executemany("INSERT INTO dialogue_listens VALUES (?,?,?,?,'self')", [
                (cur.id, st.id, key, db.now()) for key in quest.dialogues(catalog.chapter(cur.id, st.id))])
            conn.execute("INSERT INTO podcast_listens(episode_id,listened_at,updated_at) VALUES (?,?,?)",
                         (f"book.{st.id}.tr", db.now(), db.now()))
        quest.remember(conn, catalog)
    result = app.get(BOOK).json()
    assert result["totals"]["percent"] == 100
    assert result["totals"]["remaining"] == {}
    assert result["totals"]["words"]["done"] == result["totals"]["verbs"]["done"] == 0
    assert all(v["percent"] == 100 for v in result["levels"].values())
    assert all(bool(st["finished_at"]) != st["optional"] for st in result["stages"])
    assert not any(t["first_taken"] for t in result["tests"])
    conn.close()
