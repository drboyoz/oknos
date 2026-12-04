"""The Settings screen's API (src/oknos/settings.py): a fixed list of profile keys, each checked."""

import json

import pytest

from oknos import paths


def _profile(learner):
    return json.loads((learner / "profile.json").read_text(encoding="utf-8"))


def test_get_lists_the_settings_with_their_options(client, learner):
    (learner / "profile.json").write_text(json.dumps({"minutes": 15, "podcast": {"personal": True}}), encoding="utf-8")
    data = client.get("/api/settings").json()
    f = data["fields"]
    assert data["editable"] is True and data["demo"] is False
    assert f["minutes"]["value"] == 15 and f["minutes"]["min"] == 1 and f["minutes"]["max"] == 120
    assert f["podcast.personal"]["value"] is True and f["podcast.elevenlabs_queue"]["value"] is None
    assert set(f["ui_lang"]["options"]) == {"en", "tr"}
    assert "off" in f["curriculum"]["options"] and f["curriculum"]["active"] in f["curriculum"]["options"]
    assert f["curriculum"]["active"] in f["curriculum"]["titles"]
    assert "google" in f["podcast.providers"]["options"] and f["podcast.providers"]["follows"] == ["google"]


def test_status_says_which_keys_are_there_never_their_values(client, learner):
    learner.mkdir(parents=True, exist_ok=True)
    (learner / "secrets.env").write_text("GOOGLE_TTS_API_KEY=secret-value-123\n", encoding="utf-8")
    r = client.get("/api/settings")
    st = r.json()["status"]
    assert st["keys"]["GOOGLE_TTS_API_KEY"] is True and st["keys"]["ELEVENLABS_API_KEY"] is False
    assert "secret-value-123" not in r.text
    assert st["tailscale"]["installed"] is False and st["schedule"] == []
    assert set(st["agents"]) == {"claude", "codex", "antigravity", "copilot"}
    from oknos import __version__
    assert st["version"] == __version__


def test_post_writes_nested_keys_and_keeps_the_coachs_own(client, learner):
    learner.mkdir(parents=True, exist_ok=True)
    (learner / "profile.json").write_text(json.dumps({"goal": "B1", "star_asked": "2026-11-30",
                                                      "podcast": {"lang": "tr"}}), encoding="utf-8")
    r = client.post("/api/settings", json={"changes": {
        "minutes": 25, "days_per_week": 5, "podcast.personal": True,
        "podcast.providers": ["gemini", "google"], "chat.model": "opus", "level": "A2"}})
    assert r.status_code == 200 and r.json()["fields"]["minutes"]["value"] == 25
    p = _profile(learner)
    assert p["minutes"] == 25 and p["days_per_week"] == 5 and p["level"] == "A2"
    assert p["podcast"] == {"lang": "tr", "personal": True, "providers": ["gemini", "google"]}
    assert p["chat"] == {"model": "opus"} and p["star_asked"] == "2026-11-30" and p["goal"] == "B1"


def test_unset_removes_the_key_so_the_default_applies(client, learner):
    learner.mkdir(parents=True, exist_ok=True)
    (learner / "profile.json").write_text(json.dumps({"chat": {"agent": "codex"}, "curriculum": "open-a1-b1"}), encoding="utf-8")
    client.post("/api/settings", json={"changes": {"chat.agent": None, "curriculum": None}})
    p = _profile(learner)
    assert "chat" not in p and "curriculum" not in p


@pytest.mark.parametrize("changes", [
    {"minutes": 0}, {"minutes": 500}, {"minutes": "10"}, {"minutes": True},
    {"days_per_week": 8}, {"ui_lang": "de"}, {"ui_lang": None}, {"level": "C2"},
    {"target_exam": "b2"}, {"podcast.personal": "yes"}, {"podcast.providers": ["google", "google"]},
    {"podcast.providers": ["nobody"]}, {"chat.model": "gpt-5"}, {"curriculum": "no-such-course"},
    {"star_asked": "2026-12-01"}, {"voice": {"providers": []}}, {"welcome_film_seen": None},
    {"name": "x" * 300}, {"interests": "cooking"}, {},
])
def test_anything_else_is_refused_and_nothing_is_written(client, learner, changes):
    learner.mkdir(parents=True, exist_ok=True)
    before = {"minutes": 10, "ui_lang": "en"}
    (learner / "profile.json").write_text(json.dumps(before), encoding="utf-8")
    r = client.post("/api/settings", json={"changes": {"days_per_week": 3, **changes} if changes else {}})
    assert r.status_code == 422
    assert _profile(learner) == before


def test_text_and_lists_are_tidied(client, learner):
    client.post("/api/settings", json={"changes": {"name": "  Ayşe  ", "interests": ["cooking", " cooking ", "", "sea"]}})
    p = _profile(learner)
    assert p["name"] == "Ayşe" and p["interests"] == ["cooking", "sea"]


def test_a_change_applies_without_a_restart(client, learner):
    client.post("/api/settings", json={"changes": {"minutes": 30}})
    assert client.get("/api/home").json()["minutes"] == 30
    client.post("/api/settings", json={"changes": {"curriculum": "open-a1-b1"}})
    assert client.get("/api/settings").json()["fields"]["curriculum"]["active"] == "open-a1-b1"


def test_the_demo_shows_but_never_writes(client, learner, monkeypatch):
    monkeypatch.setattr(paths, "DEMO", True)
    data = client.get("/api/settings").json()
    assert data["editable"] is False and "status" not in data
    assert client.post("/api/settings", json={"changes": {"minutes": 20}}).status_code == 403
    assert not (learner / "profile.json").exists()
