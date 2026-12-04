"""Keeping up with a fast learner: the report's `pace` (src/oknos/report.py) and the scheduled task's Windows
settings (src/oknos/scheduling.py), after the 2026-12-04 prep that was refused on battery."""

import subprocess

import pytest

from oknos import curriculum, db, report, scheduling


def test_pace_says_when_the_learner_reads_faster_than_a_lesson_a_day(full_catalog):
    conn = db.open_db()
    try:
        cur = curriculum.summary(conn, full_catalog)
        assert cur is not None
        empty = report.pace(conn, full_catalog, db.today())
        assert empty["finished"] == [] and empty["fast"] is False and len(empty["ahead"]) == 2
        first, second = [s["id"] for s in cur["stages"][:2]]
        for stage in (first, second):
            curriculum.mark_read(conn, cur["curriculum"], stage, 1, finished=True)
        p = report.pace(conn, full_catalog, db.today())
    finally:
        conn.close()
    assert [f["stage"] for f in p["finished"]] == [first, second] and p["fast"] is True
    assert len(p["ahead"]) == 3 and p["per_day"] == round(2 / report.PACE_DAYS, 2)
    assert all(set(v) == {"items", "unseen"} for v in p["coach_items"].values())


@pytest.mark.parametrize("xml, problems", [
    ("<Settings><DisallowStartIfOnBatteries>true</DisallowStartIfOnBatteries>"
     "<StopIfGoingOnBatteries>true</StopIfGoingOnBatteries></Settings>", 3),
    ("<Settings></Settings>", 3),   # absent means the defaults: refused on battery, stopped, missed start lost
    ("<Settings><DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries><StopIfGoingOnBatteries>false"
     "</StopIfGoingOnBatteries><StartWhenAvailable>true</StartWhenAvailable></Settings>", 0),
])
def test_a_windows_task_that_would_not_run_on_battery_is_named(monkeypatch, xml, problems):
    monkeypatch.setattr(subprocess, "CREATE_NO_WINDOW", 0, raising=False)
    monkeypatch.setattr(scheduling.subprocess, "run",
                        lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout=xml, stderr=""))
    assert len(scheduling.windows_task_problems("daily-prep")) == problems
