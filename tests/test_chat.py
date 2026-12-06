"""The chat beside the app (src/oknos/chat.py) and the report form's reasons, with a stand-in agent."""

import json
import os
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
    model = args[args.index("--model") + 1] + "|" + args[args.index("--fallback-model") + 1]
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
         "result": reply + "\\nSESSION=" + session + "\\nMODEL=" + model + "\\nSAW_ITEM=" + str("είμαι" in prompt and "SCREEN" in prompt)})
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
    assert "MODEL=claude-sonnet-5-5|sonnet" in done["text"]   # the full name; the alias still means an older Sonnet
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


# ---------- Antigravity (agy -p … --output-format stream-json): read-only, one conversation per thread ----------

AGY = textwrap.dedent('''
    import json, os, sys
    args = sys.argv[1:]
    with open(os.environ["AGY_LOG"], "a", encoding="utf-8") as f:
        f.write(json.dumps({"args": args, "cwd": os.getcwd(), "gemini_key": "GEMINI_API_KEY" in os.environ}) + "\\n")
    conv = args[args.index("--conversation") + 1] if "--conversation" in args else "conv-1"
    def out(o):
        sys.stdout.buffer.write((json.dumps(o, ensure_ascii=False) + "\\n").encode("utf-8"))
        sys.stdout.flush()
    out({"event": "init", "conversation_id": conv, "init": {"permission_mode": "request-review"}})
    out({"event": "step_update", "step_update": {"conversation_id": conv, "state": "ACTIVE", "step_type": "tool",
         "tool_name": "read_file", "tool_info": {"name": "read_file", "parameters": {"Path": "C:/repo/content/x/lesson-01.json"}}}})
    out({"event": "step_update", "step_update": {"conversation_id": conv, "state": "ACTIVE", "step_type": "agent_response",
         "text_delta": "Καλημέρα "}})
    out({"event": "result", "result": {"conversation_id": conv, "status": "SUCCESS",
         "response": "Καλημέρα demek günaydın.\\n<<oknos {\\"do\\":\\"ask\\",\\"text\\":\\"Bir örnek daha?\\"}>>"}})
''')


def test_antigravity_answers_read_only_and_keeps_its_conversation(client, learner, tmp_path, monkeypatch):
    script = tmp_path / "fake_agy.py"
    script.write_text(AGY, encoding="utf-8")
    log = tmp_path / "agy.log"
    monkeypatch.delenv("OKNOS_CHAT_CMD", raising=False)
    monkeypatch.setenv("AGY_LOG", str(log))
    monkeypatch.setenv("GEMINI_API_KEY", "would-bill-the-api")
    monkeypatch.setattr(chat, "pick", lambda profile: ("antigravity", [sys.executable, str(script)]))
    evs = send(client, "Καλημέρα ne demek?")
    assert [e["type"] for e in evs][0] == "start" and evs[-1]["type"] == "done", evs
    assert evs[0]["agent"] == "Antigravity"
    assert next(e for e in evs if e["type"] == "tool")["text"] == "read_file: lesson-01.json"
    assert "<<oknos" not in evs[-1]["text"] and evs[-1]["actions"] == [{"do": "ask", "text": "Bir örnek daha?"}]
    thread = evs[-1]["thread"]
    send(client, "Bir örnek daha?", thread=thread)
    first, second = (json.loads(line) for line in log.read_text(encoding="utf-8").splitlines())
    rules = json.loads(first["args"][first["args"].index("--settings") + 1])["permissions"]["deny"]
    assert {"write_file(*)", "command(*)", "mcp(*)", "read_url(*)"} <= set(rules)
    assert any(r.startswith("read_file(") and r.endswith("secrets.env)") for r in rules)
    assert "--conversation" not in first["args"] and "Oknos" in first["args"][first["args"].index("-p") + 1]
    assert second["args"][second["args"].index("--conversation") + 1] == "conv-1"
    assert not first["gemini_key"]  # the learner's sign-in, never the paid API
    assert "oknos-chat-antigravity" in first["cwd"]  # outside the repository: no AGENTS.md read into every turn
    listed = client.get("/api/chat/threads").json()
    rows = listed["threads"] if isinstance(listed, dict) else listed
    assert rows[0]["resume"] == "agy -r conv-1"


# ---------- GitHub Copilot (copilot -p … --output-format json): read-only, one Copilot session per thread ----------

COPILOT = textwrap.dedent('''
    import json, os, sys
    args = sys.argv[1:]
    with open(os.environ["COP_LOG"], "a", encoding="utf-8") as f:
        f.write(json.dumps({"args": args, "cwd": os.getcwd()}) + "\\n")
    sid = args[args.index("--resume") + 1] if "--resume" in args else args[args.index("--session-id") + 1]
    def out(kind, **data):
        sys.stdout.buffer.write((json.dumps({"type": kind, "data": data}, ensure_ascii=False) + "\\n").encode("utf-8"))
        sys.stdout.flush()
    out("session.start", sessionId=sid)
    out("tool.execution_start", toolCallId="t1", toolName="view", arguments={"path": "C:/repo/content/x/lesson-01.json"})
    out("assistant.message_delta", deltaContent="Καλημέρα ")
    out("assistant.message", content="Καλημέρα demek günaydın.\\n<<oknos {\\"do\\":\\"ask\\",\\"text\\":\\"Bir örnek daha?\\"}>>",
        toolRequests=[])
    sys.stdout.buffer.write((json.dumps({"type": "result", "sessionId": sid, "exitCode": 0}) + "\\n").encode("utf-8"))
''')


def test_copilot_answers_read_only_and_keeps_its_session(client, learner, tmp_path, monkeypatch):
    from oknos import paths

    script = tmp_path / "fake_copilot.py"
    script.write_text(COPILOT, encoding="utf-8")
    log = tmp_path / "cop.log"
    monkeypatch.delenv("OKNOS_CHAT_CMD", raising=False)
    monkeypatch.setenv("COP_LOG", str(log))
    monkeypatch.setattr(chat, "pick", lambda profile: ("copilot", [sys.executable, str(script)]))
    evs = send(client, "Καλημέρα ne demek?")
    assert evs[0]["type"] == "start" and evs[-1]["type"] == "done", evs
    assert evs[0]["agent"] == "GitHub Copilot"
    assert next(e for e in evs if e["type"] == "tool")["text"] == "Read: lesson-01.json"
    assert "Καλημέρα " in [e.get("text") for e in evs if e["type"] == "text"]
    assert "<<oknos" not in evs[-1]["text"] and evs[-1]["actions"] == [{"do": "ask", "text": "Bir örnek daha?"}]
    thread = evs[-1]["thread"]
    send(client, "Bir örnek daha?", thread=thread)
    first, second = (json.loads(line) for line in log.read_text(encoding="utf-8").splitlines())
    deny = [b for a, b in zip(first["args"], first["args"][1:]) if a == "--deny-tool"]
    assert {"write", "shell", "url", "memory"} <= set(deny) and any(d.startswith("read(") and d.endswith("secrets.env)") for d in deny)
    assert "--allow-tool" not in first["args"] and "--no-custom-instructions" in first["args"]
    session = first["args"][first["args"].index("--session-id") + 1]
    assert second["args"][second["args"].index("--resume") + 1] == session
    assert "Oknos" in first["args"][first["args"].index("-p") + 1]          # the rules go with the first turn only
    assert "Oknos" not in second["args"][second["args"].index("-p") + 1]
    assert os.path.samefile(first["cwd"], paths.REPO_ROOT)
    rows = client.get("/api/chat/threads").json()["threads"]
    assert rows[0]["resume"] == f"copilot --resume={session}"


# ---------- OpenCode (opencode run --standalone --format json): read-only, one OpenCode session per thread ----------

OPENCODE = textwrap.dedent('''
    import json, os, sys
    args = sys.argv[1:]
    prompt = sys.stdin.buffer.read().decode("utf-8")
    with open(os.environ["OC_LOG"], "a", encoding="utf-8") as f:
        f.write(json.dumps({"args": args, "cwd": os.getcwd(), "prompt": prompt,
                            "config": os.environ.get("OPENCODE_CONFIG_CONTENT"),
                            "no_project": os.environ.get("OPENCODE_DISABLE_PROJECT_CONFIG"),
                            "openai_key": os.environ.get("OPENAI_API_KEY")}) + "\\n")
    model = args[args.index("-m") + 1]
    sid = args[args.index("--session") + 1] if "--session" in args else "ses_" + model.split("/")[-1][:6]
    def out(kind, **kw):
        sys.stdout.buffer.write((json.dumps({"type": kind, "sessionID": sid, **kw}, ensure_ascii=False) + "\\n").encode("utf-8"))
        sys.stdout.flush()
    out("step_start", part={"type": "step-start"})
    if model == os.environ.get("OC_LIMITED"):
        out("error", error={"type": "provider.free-limit", "message": "Free usage limit reached.", "status": 429})
        sys.exit(1)
    out("text", part={"type": "text", "text": "Bakayım."})
    out("tool_use", part={"type": "tool", "tool": "read", "state": {"status": "completed",
        "input": {"path": "C:/repo/content/x/lesson-01.json"}, "output": "..."}})
    out("step_finish", part={"type": "step-finish", "reason": "tool-calls", "cost": 0,
        "tokens": {"input": 1000, "output": 20, "reasoning": 5, "cache": {"read": 300, "write": 0}}})
    out("text", part={"type": "text", "text": "Καλημέρα demek günaydın.\\n<<oknos {\\"do\\":\\"ask\\",\\"text\\":\\"Bir örnek daha?\\"}>>"})
    out("step_finish", part={"type": "step-finish", "reason": "stop", "cost": 0,
        "tokens": {"input": 200, "output": 30, "reasoning": 0, "cache": {"read": 1300, "write": 0}}})
''')


def _opencode(tmp_path, monkeypatch):
    script = tmp_path / "fake_opencode.py"
    script.write_text(OPENCODE, encoding="utf-8")
    log = tmp_path / "oc.log"
    monkeypatch.delenv("OKNOS_CHAT_CMD", raising=False)
    monkeypatch.setenv("OC_LOG", str(log))
    monkeypatch.setenv("OPENAI_API_KEY", "would-bill-per-token")
    monkeypatch.setattr(chat, "pick", lambda profile: ("opencode", [sys.executable, str(script)]))
    return log


def test_opencode_answers_read_only_and_keeps_its_session(client, learner, tmp_path, monkeypatch):
    from oknos import opencode, paths, usage

    log = _opencode(tmp_path, monkeypatch)
    evs = send(client, "Καλημέρα ne demek?")
    assert evs[0]["type"] == "start" and evs[-1]["type"] == "done", evs
    assert evs[0]["agent"] == "OpenCode"
    assert next(e for e in evs if e["type"] == "tool")["text"] == "Read: lesson-01.json"
    assert evs[-1]["text"] == "Καλημέρα demek günaydın." and evs[-1]["actions"] == [{"do": "ask", "text": "Bir örnek daha?"}]
    thread = evs[-1]["thread"]
    send(client, "Bir örnek daha?", thread=thread)
    first, second = (json.loads(line) for line in log.read_text(encoding="utf-8").splitlines())
    assert first["args"][:4] == ["run", "--standalone", "--format", "json"]   # never the shared background server
    assert first["args"][first["args"].index("-m") + 1] == opencode.DEFAULT_MODEL
    rules = json.loads(first["config"])["permissions"]
    assert rules[0] == {"action": "*", "resource": "*", "effect": "deny"}      # the last match wins: deny comes first
    allowed = {r["action"] for r in rules if r["effect"] == "allow"}
    assert allowed == {"read", "glob"}                                         # no edit, shell, grep, web, skill
    assert rules[-1]["effect"] == "deny" and rules[-1]["resource"].endswith("secrets.env")
    assert first["no_project"] == "1" and not first["openai_key"]              # no AGENTS.md, no paid key
    assert "--session" not in first["args"] and "Oknos" in first["prompt"]     # the rules go with the first turn only
    assert second["args"][second["args"].index("--session") + 1] == "ses_hy4-fl"
    assert "Oknos" not in second["prompt"]
    assert os.path.samefile(first["cwd"], paths.REPO_ROOT)
    rows = client.get("/api/chat/threads").json()["threads"]
    assert rows[0]["resume"] == "opencode -s ses_hy4-fl"
    counted = [r for r in usage.rows() if r["agent"] == "opencode"]
    assert counted[0]["basis"] == "free" and counted[0]["usd"] == 0 and counted[0]["model"] == opencode.DEFAULT_MODEL
    assert counted[0]["tokens"] == {"in": 1200, "out": 55, "cache_read": 1600, "cache_write": 0}


def test_opencode_hands_a_turn_to_the_next_free_model_at_its_limit(client, learner, tmp_path, monkeypatch):
    from oknos import opencode

    log = _opencode(tmp_path, monkeypatch)
    monkeypatch.setenv("OC_LIMITED", opencode.DEFAULT_MODEL)
    evs = send(client, "Καλημέρα ne demek?")
    assert evs[-1]["type"] == "done", evs
    assert opencode.FREE_MODELS[1] in evs[-1]["text"]                         # says which model answered
    calls = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert [c["args"][c["args"].index("-m") + 1] for c in calls] == list(opencode.FREE_MODELS)
    assert "--session" not in calls[1]["args"]                               # a session of its own
    thread = evs[-1]["thread"]
    monkeypatch.setenv("OC_LIMITED", "")
    send(client, "Bir örnek daha?", thread=thread)
    third = json.loads(log.read_text(encoding="utf-8").splitlines()[-1])
    assert third["args"][third["args"].index("--session") + 1] == "ses_deepse"


def test_opencode_says_when_every_free_model_is_at_its_limit(client, learner, tmp_path, monkeypatch):
    from oknos import opencode

    _opencode(tmp_path, monkeypatch)
    monkeypatch.setattr(opencode, "FREE_MODELS", ("opencode/hy4-flash-free",))
    monkeypatch.setenv("OC_LIMITED", "opencode/hy4-flash-free")
    evs = send(client, "Καλημέρα ne demek?")
    assert evs[-1]["type"] == "error" and "OpenCode" in evs[-1]["text"]
