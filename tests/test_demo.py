"""The public demo's mode (OKNOS_DEMO, deploy/huggingface/): one shared learner, nothing a visitor types kept."""

import json

import pytest

from oknos import cli, db, paths

WRITE_KEY = "open-everyday-a1a2/w-lift-broken"
SPEAK_KEY = "open-everyday-a1a2/s-neighbourhood"


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.setattr(paths, "DEMO", True)


def test_off_by_default():
    assert paths.DEMO is False or paths.env("DEMO")
    assert paths.HOST == "127.0.0.1" or paths.env("HOST")


def test_url_for_every_address(monkeypatch):
    monkeypatch.setattr(paths, "HOST", "0.0.0.0")
    assert cli._url(8642) == "http://127.0.0.1:8642/"


def test_home_says_demo_and_leaves_the_language_to_the_visitor(demo, client, learner):
    (learner / "profile.json").write_text(json.dumps({"ui_lang": "tr"}), encoding="utf-8")
    home = client.get("/api/home").json()
    assert home["demo"] is True and home["ui_lang"] is None and home["welcome_film"] is True
    assert client.get("/api/home").json()["welcome_film"] is True  # the browser remembers, not the profile
    client.post("/api/films/welcome", json={"how": "skipped"})
    assert "welcome_film_seen" not in json.loads((learner / "profile.json").read_text(encoding="utf-8"))


def test_the_shared_profile_is_not_changed(demo, client, learner):
    (learner / "profile.json").write_text(json.dumps({"ui_lang": "en", "minutes": 20}), encoding="utf-8")
    r = client.post("/api/profile", json={"ui_lang": "tr", "minutes": 5}).json()
    assert r["ui_lang"] == "tr"
    assert json.loads((learner / "profile.json").read_text(encoding="utf-8")) == {"ui_lang": "en", "minutes": 20}


def test_each_request_carries_its_language(demo, client):
    s = client.post("/api/session", json={"kind": "practice", "items": [WRITE_KEY]},
                    headers={"X-Oknos-Lang": "tr"}).json()
    assert s["cards"]  # the header is accepted; the server's language for this request is Turkish
    from oknos import server
    assert server._DEMO_LANG.get() is None  # it does not leak outside the request


def test_writing_is_not_kept(demo, client):
    s = client.post("/api/session", json={"kind": "practice", "items": [WRITE_KEY]}).json()
    r = client.post("/api/attempt", json={"session_id": s["session_id"], "item_key": WRITE_KEY, "card": s["cards"][0],
                                          "response": {"text": "Κάτι που δεν πρέπει να μείνει."}}).json()
    assert r["submission_id"] is None and r["demo"] is True
    assert client.get("/api/submissions").json()["submissions"] == []
    stored = db.open_db().execute("SELECT response_json FROM attempts").fetchone()[0]
    assert "Κάτι" not in stored


def test_no_recordings_flags_or_reloads(demo, client):
    assert client.post("/api/recording", content=b"\x1aE\xdf\xa3fake",
                       headers={"Content-Type": "audio/webm"}).status_code == 403
    assert client.post("/api/reload").status_code == 403
    s = client.post("/api/session", json={"kind": "practice", "items": [SPEAK_KEY]}).json()
    key = s["cards"][0]["item_key"]
    assert client.post("/api/flag", json={"item_key": key, "reason": "wrong"}).json()["flag_id"] is None
    assert db.open_db().execute("SELECT COUNT(*) FROM flags").fetchone()[0] == 0


def test_a_learners_own_install_keeps_writing(client):
    s = client.post("/api/session", json={"kind": "practice", "items": [WRITE_KEY]}).json()
    r = client.post("/api/attempt", json={"session_id": s["session_id"], "item_key": WRITE_KEY, "card": s["cards"][0],
                                          "response": {"text": "Αγαπητέ κύριε."}}).json()
    assert r["submission_id"] and r["demo"] is False
    assert client.get("/api/home").json()["demo"] is False
