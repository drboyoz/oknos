"""scripts/demo_learner.py: the demo learner's exam answers go on the past study days, at a realistic pace.

Answered all at once today at 40 seconds each, they made "this week" about 650 minutes against a plan
of 120 on Home, Progress and the README's pictures (fixed 2026-12-12)."""

import random
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from oknos import db, packs

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from demo_learner import move_session, study_days  # noqa: E402


def _session(conn, key: str, n: int, latency: int) -> int:
    with conn:
        sid = conn.execute("INSERT INTO sessions(started_at, kind) VALUES (?, 'practice')", (db.now(),)).lastrowid
        for _ in range(n):
            conn.execute("INSERT INTO attempts(session_id, item_key, ts, response_json, correct, latency_ms) "
                         "VALUES (?, ?, ?, '{}', 1, ?)", (sid, key, db.now(), latency))
    return sid


def test_exam_answers_move_to_a_past_study_day_at_a_real_pace(catalog):
    conn = db.open_db()
    packs.sync_items(conn, catalog)
    key = next(iter(catalog.items))
    past = date.today() - timedelta(days=3)
    db.set_clock(lambda: datetime(past.year, past.month, past.day, 8, 0))
    _session(conn, key, 5, 10000)  # a simulated morning session
    db.set_clock(None)
    sid = _session(conn, key, 50, 40000)  # the exam answers, as the app stamps them: today

    assert study_days(conn) == [past]  # today is not a study day to spread over
    move_session(conn, sid, past, random.Random(1))

    rows = conn.execute("SELECT ts, latency_ms FROM attempts WHERE session_id = ?", (sid,)).fetchall()
    assert len(rows) == 50
    assert all(r["ts"].startswith(past.isoformat()) for r in rows)
    assert all(6000 <= r["latency_ms"] <= 30000 for r in rows)
    assert [r["ts"] for r in rows] == sorted(r["ts"] for r in rows)
    started, ended = conn.execute("SELECT started_at, ended_at FROM sessions WHERE id = ?", (sid,)).fetchone()
    assert started.startswith(past.isoformat()) and ended.startswith(past.isoformat())
    assert conn.execute("SELECT COUNT(*) FROM attempts WHERE substr(ts, 1, 10) = ?",
                        (date.today().isoformat(),)).fetchone()[0] == 0
    minutes = sum(r["latency_ms"] for r in rows) / 60000
    assert minutes < 50 * 30 / 60  # at most 25 minutes, not 33 at 40 seconds each
