"""The Progress screen's data (GET /api/progress, src/oknos/progress.py) and the home's strip."""

from datetime import date, datetime, timedelta

from oknos import db, progress


def _answer(client, n=3, kind="daily"):
    s = client.post("/api/session", json={"kind": kind}).json()
    vocab = [c for c in s["cards"] if c["type"] == "vocab"][:n]
    for card in vocab:
        client.post("/api/attempt", json={"session_id": s["session_id"], "item_key": card["item_key"], "card": card,
                                          "response": {"choice": card["options"][0]}})
    client.post(f"/api/session/{s['session_id']}/end")
    return vocab


def test_new_learner_gets_empty_but_complete_shape(client):
    p = client.get("/api/progress").json()
    assert p["first"] is True
    assert p["streak"] == {"current": 0, "best": 0, "today": False}
    assert p["totals"]["answers"] == 0 and p["totals"]["accuracy"] is None
    assert len(p["days"]) >= 7 * (progress.HEATMAP_WEEKS - 1) + 1
    assert p["days"][-1]["date"] == p["today"]
    assert len(p["weeks"]) == progress.WEEKS and all(w["answers"] == 0 for w in p["weeks"])
    assert len(p["due"]) == progress.DUE_DAYS and p["overdue"] == 0
    assert p["words"]["total"] == p["words"]["new"] > 0
    assert p["weak"] == []
    for r in p["readiness"].values():
        assert all(len(u["trend"]) == progress.TREND_WEEKS for u in r["units"])
        assert all(u["state"] == "no_evidence" for u in r["units"])


def test_answers_show_up_today(client):
    vocab = _answer(client, 3)
    p = client.get("/api/progress").json()
    assert p["first"] is False
    assert p["streak"]["current"] == 1 and p["streak"]["today"] is True
    today = p["days"][-1]
    assert today["answers"] == 3 and today["checked"] == 3 and today["minutes"] > 0
    week = p["weeks"][-1]
    assert week["answers"] == 3 and week["new_words"] == 3 and week["words_met"] == 3 and week["days"] == 1
    assert p["words"]["learning"] == 3
    # every word seen today is due tomorrow
    assert p["due"][1]["words"] == 3
    assert week["words_right"] <= 3 == len(vocab)


def test_streaks_count_days_in_a_row():
    today = date(2026, 12, 2)
    days = {(today - timedelta(days=i)).isoformat() for i in (1, 2, 3)} | {"2026-11-01", "2026-11-02", "2026-11-03", "2026-11-04"}
    s = progress.streaks(days, today)
    assert s == {"current": 3, "best": 4, "today": False}, "yesterday's run is still alive today"
    s = progress.streaks(days | {today.isoformat()}, today)
    assert s["current"] == 4 and s["today"] is True
    assert progress.streaks({(today - timedelta(days=2)).isoformat()}, today)["current"] == 0


def test_weak_items_and_past_days(client, learner):
    # three days ago: two misses on one word, then nothing: the streak is broken
    s = client.post("/api/session", json={"kind": "daily"}).json()
    key = next(c for c in s["cards"] if c["type"] == "vocab")["item_key"]
    then = (datetime.now() - timedelta(days=3)).astimezone().isoformat(timespec="seconds")
    conn = db.open_db()
    with conn:
        for _ in range(2):
            conn.execute("INSERT INTO attempts(session_id, item_key, ts, response_json, score, correct, latency_ms) "
                         "VALUES (?, ?, ?, '{}', 0, 0, 9000)", (s["session_id"], key, then))
    conn.close()
    p = client.get("/api/progress").json()
    assert p["streak"] == {"current": 0, "best": 1, "today": False}
    day = next(d for d in p["days"] if d["date"] == then[:10])
    assert day["answers"] == 2 and day["right"] == 0 and day["minutes"] == 0.3
    assert p["weak"][0]["item_key"] == key
    assert p["weak"][0]["kind"] == "word" and p["weak"][0]["el"] and p["weak"][0]["wrong"] == 2
    area = next(a for a in p["areas"] if a["area"] == "vocab")
    assert area["n"] == 2 and area["accuracy"] == 0 and area["enough"] is False


def test_home_carries_the_strip(client):
    _answer(client, 2)
    strip = client.get("/api/home").json()["progress"]
    assert strip["streak"]["current"] == 1
    assert strip["week_minutes"] >= 0 and len(strip["week_days"]) == 7
    assert sum(d["studied"] for d in strip["week_days"]) == 1
    assert strip["words_total"] > 0


def test_readiness_as_of_leaves_out_later_evidence(client, catalog):
    from oknos import exams, readiness

    conn = db.open_db()
    try:
        bp = next(iter(exams.load_blueprints().values()))
        past = readiness.for_blueprint(conn, catalog, bp, as_of=date.today() - timedelta(days=30))
        assert all(u["evidence"] == 0 for u in past["units"])
        assert all(u["mock"] is None for u in past["units"])
    finally:
        conn.close()
