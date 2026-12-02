"""The chat beside the app (src/oknos/chat.py) and the report form's reasons, with a stand-in agent."""

import json
import sys
import textwrap

import pytest

from oknos import chat

ITEM = "open-verbs-a1a2/f-eimai-present-1sg"

# A stand-in for Claude Code: prints stream-json like `claude -p --output-format stream-json`, and
# answers with what it was given, so the tests can see the prompt, the screen and the session flags.
FAKE = textwrap.dedent('''
    import json, sys
    prompt = sys.stdin.buffer.read().decode("utf-8")
    args = sys.argv[1:]
    session = args[args.index("--resume") + 1] if "--resume" in args else "new:" + args[args.index("--session-id") + 1]
    def out(o):
        sys.stdout.buffer.write((json.dumps(o, ensure_ascii=False) + "\\n").encode("utf-8"))
        sys.stdout.flush()
    out({"type": "system", "subtype": "init"})
    out({"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Bakalım. "}}})
    out({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": "content/x/lesson-01.json"}}]}})
    reply = ("Burada **εγώ** var, o yüzden είμαι.\\n"
             "<<oknos {\\"do\\":\\"ask\\",\\"text\\":\\"Bir örnek daha?\\"}>>\\n"
             "<<oknos {\\"do\\":\\"report\\",\\"reason\\":\\"audio\\",\\"note\\":\\"Ses yanlış okuyor.\\"}>>")
    out({"type": "result", "subtype": "success", "is_error": False,
         "result": reply + "\\nSESSION=" + session + "\\nSAW_ITEM=" + str("είμαι" in prompt and "SCREEN" in prompt)})
''')


@pytest.fixture
def agent(tmp_path, monkeypatch):
    script = tmp_path / "fake_agent.py"
    script.write_text(FAKE, encoding="utf-8")
    monkeypatch.setenv("OKNOS_CHAT_CMD", json.dumps([sys.executable, str(script)]))
    return script


def events(response) -> list[dict]:
    return [json.loads(line) for line in response.text.splitlines() if line.strip()]


def send(client, message, thread=None, **context):
    body = {"message": message, "thread_id": thread,
            "context": {"screen": "practise", "label": "kart 1/1", "item_key": ITEM, **context}}
    return events(client.post("/api/chat", json=body))


def test_the_reply_streams_and_the_conversation_is_kept(client, agent, learner):
    evs = send(client, "Neden είμαι?", answer={"given": 3, "correct": False, "expected": "είμαι"})
    kinds = [e["type"] for e in evs]
    assert kinds[0] == "start" and "text" in kinds and "tool" in kinds and kinds[-1] == "done"
    tool = next(e for e in evs if e["type"] == "tool")
    assert tool["text"] == "Read: lesson-01.json"
    done = evs[-1]
    # The action lines are taken out of the prose and come back as actions.
    assert "<<oknos" not in done["text"] and "SAW_ITEM=True" in done["text"]
    assert {"do": "ask", "text": "Bir örnek daha?"} in done["actions"]
    assert {"do": "report", "reason": "audio", "note": "Ses yanlış okuyor."} in done["actions"]
    thread_id = done["thread"]
    first_session = done["text"].split("SESSION=")[1].split("\n")[0]
    assert first_session.startswith("new:")          # the first turn starts a Claude Code session ...
    again = send(client, "Peki εσύ?", thread=thread_id)[-1]
    assert again["text"].split("SESSION=")[1].split("\n")[0] == first_session[4:]   # ... the next one resumes it
    saved = client.get(f"/api/chat/threads/{thread_id}").json()
    assert [m["role"] for m in saved["messages"]] == ["user", "assistant", "user", "assistant"]
    assert saved["messages"][1]["target"] == {"item_key": ITEM}   # the report card works after a reload
    assert (learner / "chats" / f"{thread_id}.json").is_file()
    listed = client.get("/api/chat/threads").json()["threads"]
    assert listed[0]["id"] == thread_id and listed[0]["session"] == first_session[4:]
    assert client.delete(f"/api/chat/threads/{thread_id}").status_code == 200
    assert client.get(f"/api/chat/threads/{thread_id}").status_code == 404


def test_only_the_apps_own_page_may_start_the_agent(client, agent):
    r = client.post("/api/chat", json={"message": "hi"}, headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    assert client.post("/api/chat", json={"message": "  "}).status_code == 422
    assert client.get("/api/chat/threads/../../profile").status_code == 404


def test_no_agent_says_so(client, monkeypatch):
    monkeypatch.delenv("OKNOS_CHAT_CMD", raising=False)
    monkeypatch.setattr(chat, "find", lambda agent: None)
    assert client.get("/api/chat/status").json()["available"] is False
    evs = events(client.post("/api/chat", json={"message": "merhaba"}))
    assert evs[-1]["type"] == "error"


def test_the_demo_has_no_chat(client, monkeypatch, agent):
    from oknos import paths

    monkeypatch.setattr(paths, "DEMO", True)
    assert client.get("/api/chat/status").json() == {"available": False, "demo": True}
    assert client.post("/api/chat", json={"message": "merhaba"}).status_code == 403


def test_only_valid_actions_survive():
    text = ('Cevap.\n<<oknos {"do":"practice","sentence":"Εγώ ___ εδώ.","options":["είμαι","είσαι"],"answer":"είμαι"}>>\n'
            '<<oknos {"do":"practice","sentence":"x ___","options":["a","b"],"answer":"c"}>>\n'
            '<<oknos {"do":"open","screen":"lesson","arg":"lesson-02"}>>\n'
            '<<oknos {"do":"open","screen":"lesson","arg":"../../x"}>>\n'
            '<<oknos {"do":"open","screen":"settings"}>>\n'
            '<<oknos {"do":"report","reason":"anything"}>>\n'
            '<<oknos not json>>')
    clean, actions = chat.split_actions(text)
    assert clean.startswith("Cevap.") and '"do"' not in clean
    kinds = [(a["do"], a.get("arg"), a.get("reason")) for a in actions]
    assert kinds == [("practice", None, None), ("open", "lesson-02", None), ("report", None, "other")]


def test_the_screen_is_described_from_the_catalog(learner):
    from oknos import db, packs

    catalog = packs.load_all()
    conn = db.open_db()
    try:
        text = chat.describe({"label": "kart 1/2", "item_key": ITEM,
                              "answer": {"given": 3, "correct": False, "expected": "είμαι"}}, catalog, conn, "tr")
    finally:
        conn.close()
    assert "Κάθε μέρα" in text and "correct: False" in text and "screen: kart 1/2" in text


def test_a_report_can_say_something_else_in_the_learners_words(client, learner):
    from oknos import db

    r = client.post("/api/flag", json={"item_key": ITEM, "reason": "other", "note": "Ses iki kere okunuyor"})
    assert r.status_code == 200
    conn = db.open_db()
    try:
        row = conn.execute("SELECT reason, note FROM flags").fetchone()
    finally:
        conn.close()
    assert (row["reason"], row["note"]) == ("other", "Ses iki kere okunuyor")
