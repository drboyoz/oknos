"""The official exam papers module (docs/OFFICIAL-PAPERS.md): a private pack whose items are kept
for its own mocks, listed on the exam screen without the coach writing them.

The papers themselves are never in the repository: these tests build a small stand-in pack of
made-up questions in the test's private content folder."""

import json
from datetime import date, datetime

import pytest

from oknos import coachfiles, curriculum, db, mock, official, packs, readiness, session

PACK = "official-a2ltr"


def _clock(d: date, hour: int = 9, minute: int = 0):
    db.set_clock(lambda: datetime(d.year, d.month, d.day, hour, minute))


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def _tf(i, status="ok"):
    return {"id": f"p1-r-notice-{i}", "type": "true_false", "skill": "reading", "level": "A2",
            "exam_task": "a2ltr.reading.notices_tf", "status": status,
            "stimulus": {"text": f"Ανακοίνωση {i}: Το γραφείο είναι κλειστό τη Δευτέρα."},
            "statements": [{"el": "Το γραφείο είναι κλειστό τη Δευτέρα.", "answer": True},
                           {"el": "Το γραφείο είναι κλειστό την Τρίτη.", "answer": False}]}


def _mcq(i):
    return {"id": f"p1-h-mcq-{i}", "type": "mcq", "skill": "history", "level": "A2", "exam_task": "a2ltr.history.mcq",
            "prompt": {"el": f"Ερώτηση {i}: Η Ελληνική Επανάσταση ξεκίνησε το"},
            "options": ["1821.", "1912.", "1453."], "answer": 0}


@pytest.fixture
def papers(learner, tmp_path):
    """A stand-in official pack: four reading notices (one needs review), three history questions,
    one mock, one worked example."""
    root = tmp_path / "private" / PACK
    _write(root / "pack.json", {"id": PACK, "title": {"en": "Official A2 + history papers"}, "version": 1,
                                "levels": ["A2"], "visibility": "private", "licence": "private, official exam paper",
                                "source": "test stand-in", "exam_blueprints": ["a2ltr"], "mock_only": True})
    items = [_tf(1), _tf(2), _tf(3), _tf(4, status="needs_review"), _mcq(1), _mcq(2), _mcq(3)]
    _write(root / "items" / "p1.json", items)
    _write(root / "mocks" / "a2ltr-p1.json", {
        "id": "a2ltr-p1", "blueprint": "a2ltr", "created": "2026-05-23",
        "title": {"en": "Official paper P1", "tr": "Resmî sınav P1"},
        "sections": [{"unit": "history", "items": [f"{PACK}/p1-h-mcq-{i}" for i in (1, 2, 3)]},
                     {"unit": "reading", "items": [f"{PACK}/p1-r-notice-{i}" for i in (1, 2, 3, 4)]}]})
    _write(root / "samples" / "p1.json", [
        {"paper": "P1", "task": "a2ltr.history.mcq", "rubric": {"el": "Διαλέξτε τη σωστή απάντηση."},
         "question": "0 Ο Παρθενώνας χτίστηκε στα", "answer": "αρχαία χρόνια."}])
    return root


def _keys(prefix):
    return {f"{PACK}/p1-{prefix}-{i}" for i in (1, 2, 3)}


def test_pack_mocks_are_listed_first_and_marked_official(papers, learner):
    _write(learner / "coach" / "mocks" / "own.json", {"id": "own", "blueprint": "a2ltr", "created": "2026-12-01",
                                                      "sections": [{"unit": "reading", "items": ["x/y"]}]})
    cat = packs.load_all()
    defs = mock.definitions(cat)
    assert [d["id"] for d in defs] == ["a2ltr-p1", "own"]
    first = defs[0]
    assert first["official"] and first["pack"] == PACK and first["ok"] and first["held_back"] == 1
    assert not defs[1]["official"] and not defs[1]["ok"]


def test_a_coach_mock_with_the_same_id_replaces_the_packs(papers, learner):
    _write(learner / "coach" / "mocks" / "a2ltr-p1.json", {
        "id": "a2ltr-p1", "blueprint": "a2ltr", "created": "2026-12-01",
        "sections": [{"unit": "history", "items": [f"{PACK}/p1-h-mcq-1"]}]})
    ms = [m for m in coachfiles.mocks() if m.id == "a2ltr-p1"]
    assert len(ms) == 1 and ms[0].pack_dir is None


def test_official_items_never_reach_practice_or_the_curriculum(papers, learner):
    cat = packs.load_all()
    official_keys = {k for k in cat.items if k.startswith(PACK + "/")}
    assert len(official_keys) == 7
    assert not official_keys & {k for k, _, _ in packs.servable(cat, "en")}
    conn = db.open_db()
    packs.sync_items(conn, cat)
    for day in range(5):
        _clock(date(2026, 12, 1 + day))
        cards = session.plan(conn, cat, "en", 30, kind="extra")
        assert not {c["item_key"] for c in cards} & official_keys
    for what in ("tasks", "reading", "all", "review"):
        chosen = session.chosen(conn, cat, "en", what, minutes=60)
        assert not {c["item_key"] for c in chosen["cards"]} & official_keys
    # not "Practise exam tasks", not the coverage the exam screen shows as practisable
    cov = readiness.coverage(conn, cat, __import__("oknos").exams.load_blueprints()["a2ltr"])
    notices = next(t for t in cov["tasks"] if t["id"] == "a2ltr.reading.notices_tf")
    assert not any(k.startswith(PACK) for k, _, i in packs.servable(cat, "en") if i.exam_task == notices["id"])
    prog = curriculum.progress(conn, cat)
    if prog is not None:
        assert not any(k in prog.assigned and prog.assigned[k] is not None for k in official_keys)


def test_the_mock_runs_without_items_held_for_review_and_counts_as_evidence(papers, learner):
    from test_scheduler import _answer

    cat = packs.load_all()
    conn = db.open_db()
    packs.sync_items(conn, cat)
    _clock(date(2026, 12, 5), 10)
    run = mock.start_run(conn, cat, "a2ltr-p1")
    sid = mock.start_section(conn, cat, run, "reading")
    view = mock.section_view(conn, sid)
    shown = [c["item_key"] for c in view["cards"]]
    assert shown == [f"{PACK}/p1-r-notice-{i}" for i in (1, 2, 3)]  # notice 4 needs review
    for n, c in enumerate(view["cards"]):
        item = cat.items[c["item_key"]][1]
        mock.save_answer(conn, cat, sid, c["item_key"], _answer(c, item, n != 0))  # the first one wrong
    mock.close_section(conn, cat, sid, "learner")
    firsts = readiness.first_attempts(conn)
    assert all(firsts[k]["kind"] == "mock" for k in shown)
    # untaken: still reserved; nothing released yet
    assert _keys("h-mcq") <= mock.reserved_keys(conn)
    assert mock.released_keys(conn, cat) == set()
    hid = mock.start_section(conn, cat, run, "history")
    mock.close_section(conn, cat, hid, "learner")
    assert mock.run_view(conn, cat, run)["status"] == "finished"
    # taken: what was answered may come back as a review (never as new practice)
    released = mock.released_keys(conn, cat)
    assert released == _keys("r-notice") | _keys("h-mcq")
    _clock(date(2026, 12, 20))
    review = session.chosen(conn, cat, "en", "review", minutes=60)
    assert f"{PACK}/p1-r-notice-1" in {c["item_key"] for c in review["cards"]}
    tasks = session.chosen(conn, cat, "en", "tasks", minutes=60)
    assert not {c["item_key"] for c in tasks["cards"]} & released
    counts = session.choice_counts(conn, cat, "en")
    assert counts["review"]["mistakes"] >= 1


def test_overview_explains_and_shows_worked_examples_from_the_local_copy(papers, learner):
    cat = packs.load_all()
    defs = mock.definitions(cat)
    over = {o["exam"]: o for o in official.overview(cat, defs, [])}
    a2 = over["a2ltr"]
    assert a2["installed"] and a2["convert"] and a2["questions"] == 6 and a2["needs_review"] == 1
    assert [p["id"] for p in a2["papers"]] == ["a2ltr-p1"] and not a2["papers"][0]["taken"]
    assert a2["samples"][0]["answer"] == "αρχαία χρόνια." and a2["samples"][0]["unit"] == "history"
    b1 = over["b1-keg"]
    assert not b1["installed"] and not b1["convert"] and b1["url"].startswith("https://www.greek-language.gr")


def test_without_papers_the_exam_screen_explains_how_to_switch_them_on(client):
    exam = client.get("/api/exam").json()
    a2 = next(o for o in exam["mocks"]["official"] if o["exam"] == "a2ltr")
    assert not a2["installed"] and a2["samples"] == [] and a2["url"].startswith("https://gsvetlly.minedu.gov.gr")


def test_validate_checks_a_packs_mocks(papers):
    pack, problems, _ = packs.load_pack(papers, "private")
    assert not problems
    found, notes = official.pack_checks(pack)
    assert not found
    assert any("needs_review" in n for n in notes)
    assert any("a2ltr.history.mcq has 3" in n for n in notes)  # the blueprint has 10
    bad = json.loads((papers / "mocks" / "a2ltr-p1.json").read_text(encoding="utf-8"))
    bad["sections"][0]["items"].append(f"{PACK}/p1-r-notice-1")  # a reading item in history
    _write(papers / "mocks" / "a2ltr-p1.json", bad)
    found, _ = official.pack_checks(pack)
    assert any("not a task of history" in p for p in found)


def test_an_older_paper_scores_with_its_own_points_split(papers, learner):
    from test_scheduler import _answer

    path = papers / "mocks" / "a2ltr-p1.json"
    m = json.loads(path.read_text(encoding="utf-8"))
    m["sections"][1]["points"] = {"a2ltr.reading.notices_tf": 20}  # this paper has no gapped text
    _write(path, m)
    cat = packs.load_all()
    assert next(d for d in mock.definitions(cat) if d["id"] == "a2ltr-p1")["ok"]
    conn = db.open_db()
    packs.sync_items(conn, cat)
    _clock(date(2026, 12, 5), 10)
    run = mock.start_run(conn, cat, "a2ltr-p1")
    sid = mock.start_section(conn, cat, run, "reading")
    for c in mock.section_view(conn, sid)["cards"]:
        mock.save_answer(conn, cat, sid, c["item_key"], _answer(c, cat.items[c["item_key"]][1], True))
    res = mock.close_section(conn, cat, sid, "learner")
    assert res["points"] == 20 and res["out_of"] == 20 and res["complete"]
    # a split that does not add up is a problem, and the mock cannot start
    m["sections"][1]["points"] = {"a2ltr.reading.notices_tf": 12}
    _write(path, m)
    d = next(d for d in mock.definitions(cat) if d["id"] == "a2ltr-p1")
    assert not d["ok"] and any("add up to 12" in p for p in d["problems"])
