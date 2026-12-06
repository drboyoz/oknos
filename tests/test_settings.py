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
    assert set(st["agents"]) == {"claude", "codex", "antigravity", "copilot", "opencode"}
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


# ---------- Settings → Keys (src/oknos/keys.py) ----------

from oknos import keys as keys_mod  # noqa: E402
from oknos import voice  # noqa: E402

GOOD = "AIzaSyTESTONLY-not-a-real-key-7Q2x"


@pytest.fixture
def no_env_keys(monkeypatch):
    for name in voice.KEY_NAMES:
        monkeypatch.delenv(name, raising=False)


def _row(data, name):
    return next(r for r in data["keys"] if r["name"] == name)


def test_a_saved_key_is_used_at_once_and_never_sent_back(client, learner, no_env_keys):
    r = client.post("/api/settings/keys/GOOGLE_TTS_API_KEY", json={"value": f"  {GOOD}\n"})
    assert r.status_code == 200 and GOOD not in r.text
    row = _row(r.json(), "GOOGLE_TTS_API_KEY")
    assert row == {"name": "GOOGLE_TTS_API_KEY", "service": "google", "set": True, "source": "file",
                   "in_file": True, "last4": GOOD[-4:], "testable": True}
    assert (learner / "secrets.env").read_text(encoding="utf-8") == f"GOOGLE_TTS_API_KEY={GOOD}\n"
    assert voice.secrets()["GOOGLE_TTS_API_KEY"] == GOOD  # no restart: the voice code reads the file again
    for path in ("/api/settings/keys", "/api/settings"):
        got = client.get(path)
        assert got.status_code == 200 and GOOD not in got.text
    assert client.get("/api/settings").json()["status"]["keys"]["GOOGLE_TTS_API_KEY"] is True


def test_saving_keeps_the_files_other_lines_and_replaces_in_place(client, learner, no_env_keys):
    learner.mkdir(parents=True, exist_ok=True)
    before = ("# my keys, written by hand\n"
              "AZURE_SPEECH_KEY=old-azure-key-000\n"
              "# GOOGLE_TTS_API_KEY=commented-out-stays\n"
              "SOMETHING_ELSE=kept\n"
              "AZURE_SPEECH_KEY=a-duplicate-line\n"
              "\n"
              "AZURE_SPEECH_REGION=westeurope\n")
    (learner / "secrets.env").write_text(before, encoding="utf-8")
    assert client.post("/api/settings/keys/AZURE_SPEECH_KEY", json={"value": "new-azure-key-1234567"}).status_code == 200
    assert client.post("/api/settings/keys/OPENAI_API_KEY", json={"value": "OPENAI_API_KEY=sk-test-abcdefgh1234"}).status_code == 200
    after = (learner / "secrets.env").read_text(encoding="utf-8")
    assert after == ("# my keys, written by hand\n"
                     "AZURE_SPEECH_KEY=new-azure-key-1234567\n"
                     "# GOOGLE_TTS_API_KEY=commented-out-stays\n"
                     "SOMETHING_ELSE=kept\n"
                     "\n"
                     "AZURE_SPEECH_REGION=westeurope\n"
                     "OPENAI_API_KEY=sk-test-abcdefgh1234\n")  # a pasted NAME=value line is taken as its value
    assert not [p for p in learner.iterdir() if p.name.startswith(".secrets-")]  # no temporary file left


def test_remove_drops_only_that_key(client, learner, no_env_keys):
    learner.mkdir(parents=True, exist_ok=True)
    (learner / "secrets.env").write_text("# note\nGEMINI_API_KEY=gemini-test-key-99\nGOOGLE_TTS_API_KEY=keep-this-one-1\n",
                                         encoding="utf-8")
    r = client.delete("/api/settings/keys/GEMINI_API_KEY")
    assert r.status_code == 200 and _row(r.json(), "GEMINI_API_KEY")["set"] is False
    assert (learner / "secrets.env").read_text(encoding="utf-8") == "# note\nGOOGLE_TTS_API_KEY=keep-this-one-1\n"
    assert "GEMINI_API_KEY" not in voice.secrets()


@pytest.mark.parametrize("name,value", [
    ("GOOGLE_TTS_API_KEY", "short"), ("GOOGLE_TTS_API_KEY", "has a space in it"), ("GOOGLE_TTS_API_KEY", "x" * 401),
    ("GOOGLE_TTS_API_KEY", "line\nINJECTED=1"), ("AZURE_SPEECH_REGION", "west europe!"),
])
def test_a_bad_value_is_refused_and_nothing_is_written(client, learner, no_env_keys, name, value):
    assert client.post(f"/api/settings/keys/{name}", json={"value": value}).status_code == 422
    assert not (learner / "secrets.env").exists()


def test_only_known_keys(client, learner, no_env_keys):
    assert client.post("/api/settings/keys/PATH", json={"value": GOOD}).status_code == 404
    assert client.delete("/api/settings/keys/PATH").status_code == 404
    assert client.post("/api/settings/keys/PATH/test").status_code == 404
    assert not (learner / "secrets.env").exists()


def test_the_region_is_tidied_and_shown_whole(client, learner, no_env_keys):
    r = client.post("/api/settings/keys/AZURE_SPEECH_REGION", json={"value": " WestEurope "})
    assert _row(r.json(), "AZURE_SPEECH_REGION")["last4"] == "westeurope"


def test_another_sites_page_is_refused(client, learner, no_env_keys):
    foreign = {"Origin": "http://evil.example"}
    assert client.post("/api/settings/keys/GOOGLE_TTS_API_KEY", json={"value": GOOD}, headers=foreign).status_code == 403
    assert not (learner / "secrets.env").exists()
    client.post("/api/settings/keys/GOOGLE_TTS_API_KEY", json={"value": GOOD})
    assert client.delete("/api/settings/keys/GOOGLE_TTS_API_KEY", headers=foreign).status_code == 403
    assert client.post("/api/settings/keys/GOOGLE_TTS_API_KEY/test", headers=foreign).status_code == 403
    assert voice.secrets()["GOOGLE_TTS_API_KEY"] == GOOD
    own = {"Origin": "http://127.0.0.1:8642"}
    assert client.delete("/api/settings/keys/GOOGLE_TTS_API_KEY", headers=own).status_code == 200


def test_the_demo_refuses_keys(client, learner, no_env_keys, monkeypatch):
    monkeypatch.setattr(paths, "DEMO", True)
    assert client.get("/api/settings/keys").status_code == 403
    assert client.post("/api/settings/keys/GOOGLE_TTS_API_KEY", json={"value": GOOD}).status_code == 403
    assert client.delete("/api/settings/keys/GOOGLE_TTS_API_KEY").status_code == 403
    assert client.post("/api/settings/keys/GOOGLE_TTS_API_KEY/test").status_code == 403
    assert not (learner / "secrets.env").exists()


def test_a_key_in_the_environment_wins_and_the_row_says_so(client, learner, no_env_keys, monkeypatch):
    client.post("/api/settings/keys/OPENAI_API_KEY", json={"value": "sk-file-value-0000"})
    monkeypatch.setenv("OPENAI_API_KEY", "sk-env-value-9999")
    row = _row(client.get("/api/settings/keys").json(), "OPENAI_API_KEY")
    assert row["source"] == "env" and row["in_file"] is True and row["last4"] == "9999"
    assert voice.secrets()["OPENAI_API_KEY"] == "sk-env-value-9999"
    monkeypatch.setenv("ELEVENLABS_API_KEY", "sk_eleven-env-1234")  # every key, ElevenLabs' too
    assert voice.secrets()["ELEVENLABS_API_KEY"] == "sk_eleven-env-1234"


def test_test_calls_the_service_with_the_key_in_a_header_and_hides_it(client, learner, no_env_keys, monkeypatch):
    calls = []

    def fake(url, headers, timeout=15):
        calls.append((url, headers))
        if "openai" in url:
            return 401, json.dumps({"error": {"message": "Incorrect API key provided: sk-bad-value-0000."}}).encode()
        if "microsoft" in url:
            return 401, b""  # Azure refuses with no words
        if "elevenlabs" in url:
            return 200, json.dumps({"character_limit": 10000, "character_count": 2500}).encode()
        return 200, b"{}"

    monkeypatch.setattr(keys_mod, "_call", fake)
    assert client.post("/api/settings/keys/GOOGLE_TTS_API_KEY/test").json() == {"ok": False, "code": "missing", "detail": ""}
    assert calls == []
    client.post("/api/settings/keys/GOOGLE_TTS_API_KEY", json={"value": GOOD})
    assert client.post("/api/settings/keys/GOOGLE_TTS_API_KEY/test").json()["ok"] is True
    url, headers = calls[-1]
    assert GOOD not in url and headers["X-Goog-Api-Key"] == GOOD
    client.post("/api/settings/keys/OPENAI_API_KEY", json={"value": "sk-bad-value-0000"})
    r = client.post("/api/settings/keys/OPENAI_API_KEY/test")
    assert r.json()["ok"] is False and r.json()["code"] == "refused" and "Incorrect API key" in r.text
    assert "sk-bad-value-0000" not in r.text
    client.post("/api/settings/keys/ELEVENLABS_API_KEY", json={"value": "sk_eleven-file-1234"})
    assert client.post("/api/settings/keys/ELEVENLABS_API_KEY/test").json() == {"ok": True, "code": "ok_credits", "detail": "7500"}
    # Azure needs its key and region together, and its silent refusal gets plain words
    assert client.post("/api/settings/keys/AZURE_SPEECH_REGION/test").json()["code"] == "azure_pair"
    client.post("/api/settings/keys/AZURE_SPEECH_KEY", json={"value": "0123456789abcdef0123"})
    client.post("/api/settings/keys/AZURE_SPEECH_REGION", json={"value": "westeurope"})
    assert client.post("/api/settings/keys/AZURE_SPEECH_KEY/test").json()["detail"] == "401: the key was not accepted"
    assert calls[-1][0].startswith("https://westeurope.tts.speech.microsoft.com/")


def test_test_says_so_when_offline(client, learner, no_env_keys, monkeypatch):
    import urllib.error

    def down(url, headers, timeout=15):
        raise urllib.error.URLError("no route to host")

    monkeypatch.setattr(keys_mod, "_call", down)
    client.post("/api/settings/keys/GEMINI_API_KEY", json={"value": "gemini-test-key-99"})
    assert client.post("/api/settings/keys/GEMINI_API_KEY/test").json() == {"ok": False, "code": "offline", "detail": "no route to host"}
