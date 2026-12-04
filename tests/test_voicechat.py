"""The voice chat (src/oknos/voicechat.py): Codex's realtime voice, with a stand-in for `codex app-server`
that answers the JSON-RPC calls, says the session started, and sends a piece of audio and two transcript lines."""

import json
import sys
import textwrap
import time

import pytest
from fastapi.testclient import TestClient

from oknos import chat, voicechat

FAKE = textwrap.dedent('''
    import json, sys
    sys.stdout.reconfigure(encoding='utf-8'); sys.stdin.reconfigure(encoding='utf-8')
    def out(msg):
        sys.stdout.write(json.dumps(msg, ensure_ascii=False) + chr(10)); sys.stdout.flush()
    used = 10
    for line in sys.stdin:
        msg = json.loads(line)
        m, rid, p = msg.get("method"), msg.get("id"), msg.get("params") or {}
        if rid is None:
            continue
        if m == "account/rateLimits/read":
            out({"id": rid, "result": {"rateLimits": {"planType": "plus", "primary": {"usedPercent": used},
                                                      "secondary": {"usedPercent": 31}}}})
            used += 2
        elif m == "thread/start":
            assert p["sandbox"] == "read-only"
            out({"id": rid, "result": {"thread": {"id": "rt-1"}}})
        elif m == "thread/realtime/listVoices":
            out({"id": rid, "result": {"voices": {"v1": ["cove"], "v2": ["marin", "cedar"], "defaultV2": "marin"}}})
        elif m == "thread/realtime/start" and "LIMIT-REACHED" in p["prompt"]:
            out({"id": rid, "result": {}})
            out({"method": "thread/realtime/error", "params": {"threadId": "rt-1", "message": "usage limit reached"}})
        elif m == "thread/realtime/start" and p.get("voice") not in (None, "marin", "cedar"):
            out({"id": rid, "result": {}})  # as Codex does: the call is taken, the refusal comes as a message
            out({"method": "thread/realtime/error", "params": {"threadId": "rt-1",
                 "message": "realtime voice is not supported for v1"}})
        elif m == "thread/realtime/start":
            assert p["transport"] == {"type": "websocket"}
            assert "Greek tutor" in p["prompt"] and p["outputModality"] == "audio"
            out({"id": rid, "result": {}})
            out({"method": "thread/realtime/started", "params": {"threadId": "rt-1"}})
            out({"method": "thread/realtime/outputAudio/delta", "params": {"threadId": "rt-1",
                 "audio": {"data": "AAAAAA==", "numChannels": 1, "sampleRate": 24000}}})
            out({"method": "thread/realtime/transcript/done", "params": {"threadId": "rt-1", "role": "assistant",
                 "text": "Γεια σου! Τι κάνεις; (Merhaba! Nasılsın?)"}})
            out({"method": "thread/realtime/transcript/done", "params": {"threadId": "rt-1", "role": "user",
                 "text": "Καλά, ευχαριστώ."}})
        elif m == "thread/realtime/appendAudio":
            a = p["audio"]
            assert a["sampleRate"] == 24000 and a["numChannels"] == 1 and a["samplesPerChannel"] == 2400
            out({"id": rid, "result": {}})
            out({"method": "thread/realtime/transcript/done", "params": {"threadId": "rt-1", "role": "user",
                 "text": "heard " + str(len(a["data"]))}})
        elif m == "thread/realtime/appendText" and p.get("role", "user") == "developer":
            out({"id": rid, "result": {}})  # as Codex 0.171 does: the session ends
            out({"method": "thread/realtime/error", "params": {"threadId": "rt-1",
                 "message": "Developer messages are not supported for realtime sessions."}})
            out({"method": "thread/realtime/closed", "params": {"threadId": "rt-1", "reason": "error"}})
        elif m == "thread/realtime/unknown":
            out({"id": rid, "error": {"code": -32601, "message": "unknown method"}})
        else:
            out({"id": rid, "result": {}})
''')


@pytest.fixture
def fake_codex(tmp_path, monkeypatch, learner):
    script = tmp_path / "fake_app_server.py"
    script.write_text(FAKE, encoding="utf-8")
    monkeypatch.setenv("OKNOS_VOICE_CMD", json.dumps([sys.executable, str(script)]))
    learner.mkdir(parents=True, exist_ok=True)
    (learner / "profile.json").write_text(json.dumps({"voice_chat": {"enabled": True}, "ui_lang": "tr"}), encoding="utf-8")
    yield
    voicechat.stop()


def _wait_lines(thread_id, n):
    for _ in range(100):
        if len(chat.load(thread_id)["messages"]) >= n:
            return chat.load(thread_id)
        time.sleep(0.05)
    raise AssertionError("the transcript never came")


def test_nothing_starts_without_the_learners_yes(learner):
    learner.mkdir(parents=True, exist_ok=True)
    with pytest.raises(voicechat.VoiceError) as e:
        voicechat.start("screen", profile={}, lesson=None, lang="tr")
    assert e.value.code == "consent"


def test_a_session_saves_its_transcript_and_codex_usage(fake_codex):
    profile = json.loads((voicechat.paths.profile_path()).read_text(encoding="utf-8"))
    out = voicechat.start("screen: home", profile=profile, lesson="Lesson 1", lang="tr", label="Ana sayfa")
    assert out["rate"] == 24000
    thread = _wait_lines(out["thread"], 2)
    assert thread["mode"] == "voice" and thread["agent"] == "codex"
    assert [m["role"] for m in thread["messages"]] == ["assistant", "user"]
    assert all(m["mode"] == "voice" for m in thread["messages"])
    with pytest.raises(voicechat.VoiceError) as e:  # one session at a time
        voicechat.start("x", profile=profile, lesson=None, lang="tr")
    assert e.value.code == "busy"
    assert voicechat.tell("screen: a chapter")  # a quiet note of the new screen; the session goes on
    assert voicechat.hear(bytes(4800))  # a tenth of a second goes on to Codex
    assert _wait_lines(out["thread"], 3)["messages"][-1]["text"] == "heard 6400"
    done = voicechat.stop()
    assert done["thread"] == out["thread"] and done["lines"] == 3
    assert not voicechat.hear(bytes(4800))
    assert done["usage_before"]["five_hours"] == 10 and done["usage_after"]["five_hours"] == 12
    assert voicechat.stop() is None


def test_the_routes(fake_codex, app_client=None):
    from oknos.server import create_app
    client = TestClient(create_app(), base_url="http://127.0.0.1:8642")
    status = client.get("/api/chat/status").json()
    assert status["voice"]["enabled"] is True
    assert client.post("/api/voicechat/audio", content=bytes(4800)).status_code == 409  # nothing runs yet
    bad = client.post("/api/voicechat/start", json={}, headers={"Origin": "http://evil.example"})
    assert bad.status_code == 403
    r = client.post("/api/voicechat/start", json={"context": {"screen": "home", "label": "Ana sayfa"}})
    assert r.status_code == 200 and r.json()["rate"] == 24000
    _wait_lines(r.json()["thread"], 2)
    assert client.post("/api/voicechat/audio", content=bytes(4801)).status_code == 422
    assert client.post("/api/voicechat/audio", content=bytes(4800)).status_code == 204
    lines = []
    with client.stream("GET", "/api/voicechat/events") as stream:
        client.post("/api/voicechat/stop")
        for raw in stream.iter_lines():
            if raw:
                lines.append(json.loads(raw))
                if lines[-1]["type"] == "closed":
                    break
    assert lines[-1]["type"] == "closed"
    assert any(l["type"] == "line" and l["role"] == "assistant" for l in lines)
    assert any(l["type"] == "audio" and l["rate"] == 24000 for l in lines)


def test_the_settings_take_the_voice_keys(learner):
    from oknos import settings
    learner.mkdir(parents=True, exist_ok=True)
    settings.apply({"voice_chat.enabled": True, "voice_chat.voice": "cedar", "runs.agent": "codex"}, None)
    profile = settings.read_profile()
    assert profile["voice_chat"] == {"enabled": True, "voice": "cedar"} and profile["runs"] == {"agent": "codex"}
    with pytest.raises(settings.Invalid):
        settings.apply({"voice_chat.voice": "nobody"}, None)


def test_a_voice_codex_no_longer_has_is_left_out(fake_codex, monkeypatch):
    # Codex lists its voices; one we know but it does not offer now is not sent (it would refuse the call)
    monkeypatch.setattr(voicechat, "VOICES", (*voicechat.VOICES, "spruce"))
    profile = {"voice_chat": {"enabled": True, "voice": "spruce"}}
    out = voicechat.start("screen", profile=profile, lesson=None, lang="en")
    assert chat.load(out["thread"])["voice"]["voice"] == ""


def test_a_voice_codex_refuses_falls_back_to_its_own_at_once(fake_codex, monkeypatch):
    monkeypatch.setattr(voicechat, "VOICES", (*voicechat.VOICES, "vale"))
    monkeypatch.setattr(voicechat, "_voices", lambda s: {"vale"})  # Codex lists it, then refuses it
    profile = {"voice_chat": {"enabled": True, "voice": "vale"}}
    began = time.monotonic()
    out = voicechat.start("screen", profile=profile, lesson=None, lang="en")
    assert time.monotonic() - began < 10 and chat.load(out["thread"])["voice"]["voice"] == ""


def test_a_session_codex_refuses_fails_at_once_with_its_reason(fake_codex):
    profile = {"voice_chat": {"enabled": True}}
    began = time.monotonic()
    with pytest.raises(voicechat.VoiceError) as e:
        voicechat.start("LIMIT-REACHED", profile=profile, lesson=None, lang="en")
    assert e.value.code == "limit" and time.monotonic() - began < 10
    assert not voicechat.status(profile)["active"]


def test_each_session_is_counted_for_the_week(fake_codex):
    from datetime import datetime, timedelta
    profile = {"voice_chat": {"enabled": True}}
    assert voicechat.usage_summary()["sessions"] == 0
    out = voicechat.start("screen", profile=profile, lesson=None, lang="en")
    _wait_lines(out["thread"], 2)
    done = voicechat.stop()
    week = done["week"]
    assert week["sessions"] == 1 and week["meter"]["five_hours"] == 12
    assert week["usd"] == round(week["minutes"] * voicechat.USD_PER_MINUTE, 2)
    # an old session is left out of the week; a start that failed is never counted
    with voicechat.usage_log().open("a", encoding="utf-8") as f:
        f.write(json.dumps({"date": (datetime.now().astimezone() - timedelta(days=9)).isoformat(), "minutes": 20}) + "\n")
    with pytest.raises(voicechat.VoiceError):
        voicechat.start("LIMIT-REACHED", profile=profile, lesson=None, lang="en")
    assert voicechat.usage_summary()["sessions"] == 1
    assert voicechat.usage_summary(days=30)["minutes"] >= 20
