"""The demo learner: 24 days of simulated practice with the open content only, a profile, a coach's note,
and first tries at the open exam-format items, so every screen has something to show.

Used by scripts/readme_images.py (the README's pictures) and scripts/demo_server.py (the public demo).
It never touches learner/: the folder is always given.
"""

from __future__ import annotations

import json
import os
import random
import subprocess
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def log(*a):
    print(*a, flush=True)


def make_learner(folder: Path) -> None:
    env = {**os.environ, "OKNOS_LEARNER_DIR": str(folder), "PYTHONIOENCODING": "utf-8"}
    log("simulating 24 days of practice…")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "simulate.py"), "--days", "24", "--recent",
                    "--learner-dir", str(folder)],
                   env=env, check=True, stdout=subprocess.DEVNULL)
    (folder / "profile.json").write_text(json.dumps(
        {"ui_lang": "en", "name": "Zeynep", "target_exam": "b1-keg", "minutes": 20, "days_per_week": 6,
         "welcome_film_seen": date.today().isoformat()}, ensure_ascii=False), encoding="utf-8")
    (folder / "coach").mkdir(exist_ok=True)
    (folder / "coach" / "message.json").write_text(json.dumps(
        {"date": date.today().isoformat(),
         "en": "Eleven days in a row: well done. I added short reading and listening tasks in the exam's "
               "format, about the market, the pharmacy and the bus.",
         "tr": "Üst üste on bir gün: harika. Sınav formatında pazar, eczane ve otobüs üzerine kısa okuma ve "
               "dinleme görevleri ekledim."}, ensure_ascii=False), encoding="utf-8")
    # The demo coach pack: the open exam-format items (not writing or speaking), three copies each.
    from oknos import exams, packs
    from oknos.readiness import _evidence_items
    catalog = packs.load_all()
    want = set()
    for bp in exams.load_blueprints().values():
        want |= set(_evidence_items(catalog, bp))
    items = []
    for f in sorted((ROOT / "content" / "open").glob("*/items/*.json")):
        pack_id = f.parents[1].name
        for it in json.loads(f.read_text(encoding="utf-8")):
            if f"{pack_id}/{it['id']}" in want and it["type"] not in ("write", "speak"):
                for n in (1, 2, 3):
                    items.append({**it, "id": f"{it['id']}-demo{n}"})
    out = folder / "generated" / "demo-coach"
    (out / "items").mkdir(parents=True, exist_ok=True)
    (out / "pack.json").write_text(json.dumps(
        {"id": "demo-coach", "title": {"en": "Demo coach items", "tr": "Demo koç alıştırmaları"}, "version": 1,
         "levels": ["A2", "B1"], "visibility": "generated", "licence": "CC-BY-SA-4.0",
         "source": "Copies of the open exam-format items, for the README's demo learner only."},
        ensure_ascii=False), encoding="utf-8")
    (out / "items" / "tasks.json").write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")


def post(base: str, path: str, body: dict) -> dict:
    req = urllib.request.Request(base + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def answer_exam_items(base: str) -> None:
    """The demo learner's first tries at the demo coach items, through the app, about half right.

    They are spread over the simulated study days, a small session each evening, at a realistic pace
    (6 to 30 seconds an answer, as scripts/simulate.py): answered all at once today, at 40 seconds each,
    they made "this week" on Home and Progress about 650 minutes against a plan of 120 (fixed 2026-12-12).
    """
    sys.path.insert(0, str(ROOT / "tests"))
    from oknos import db, packs
    from test_scheduler import _answer  # the same right/wrong helper the tests and simulate.py use
    catalog = packs.load_all()
    keys = sorted(k for k in catalog.items if k.startswith("demo-coach/"))
    rng, pace = random.Random(7), random.Random(8)
    conn = db.open_db()
    days = study_days(conn) or [date.today()]
    done = 0
    for n, day in enumerate(days):
        chunk = keys[n::len(days)]
        if not chunk:
            continue
        s = post(base, "/api/session", {"kind": "practice", "items": chunk, "ui_lang": "en"})
        for card in s["cards"]:
            item = catalog.items[card["item_key"]][1]
            post(base, "/api/attempt", {"session_id": s["session_id"], "item_key": card["item_key"], "card": card,
                                        "response": _answer(card, item, rng.random() < 0.5), "latency_ms": 20000})
        post(base, f"/api/session/{s['session_id']}/end", {})
        move_session(conn, s["session_id"], day, pace)
        done += len(s["cards"])
    conn.close()
    log(f"answered {done} exam-format items over {len(days)} days")


def study_days(conn) -> list[date]:
    """The days before today with simulated practice, oldest first."""
    today = date.today().isoformat()
    return [date.fromisoformat(r[0]) for r in conn.execute(
        "SELECT DISTINCT substr(ts, 1, 10) FROM attempts WHERE substr(ts, 1, 10) < ? ORDER BY 1", (today,))]


def move_session(conn, session_id: int, day: date, rng: random.Random) -> None:
    """Move a session and its answers to that day's evening, each answer taking 6 to 30 seconds."""
    from datetime import datetime, timedelta
    at = datetime(day.year, day.month, day.day, 19, 0).astimezone()
    stamp = lambda t: t.isoformat(timespec="seconds")  # noqa: E731, db.now()'s format
    with conn:
        conn.execute("UPDATE sessions SET started_at = ? WHERE id = ?", (stamp(at), session_id))
        for (attempt_id,) in conn.execute("SELECT id FROM attempts WHERE session_id = ? ORDER BY id",
                                          (session_id,)).fetchall():
            ms = rng.randint(6000, 30000)
            at += timedelta(milliseconds=ms)
            conn.execute("UPDATE attempts SET ts = ?, latency_ms = ? WHERE id = ?", (stamp(at), ms, attempt_id))
        conn.execute("UPDATE sessions SET ended_at = ? WHERE id = ?", (stamp(at), session_id))


def start_app(folder: Path, port: int) -> subprocess.Popen:
    env = {**os.environ, "OKNOS_LEARNER_DIR": str(folder), "PYTHONIOENCODING": "utf-8"}
    proc = subprocess.Popen([sys.executable, "-m", "oknos", "start", "--foreground", "--no-browser", "--port",
                             str(port)], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/api/home", timeout=2)
            return proc
        except OSError:
            time.sleep(0.5)
    proc.terminate()
    raise SystemExit(f"the demo app did not start on port {port}")


# ---------- the pictures ----------
