"""The Koç screen: what the coach can do (src/oknos/actions.py), its runs (jobs.py), the inbox and the local
extraction a run reads first (extract.py). The agent is a stand-in that prints stream-json."""

import json
import os
import sys
import textwrap
import zipfile
from pathlib import Path

import pytest

from oknos import actions, chat, coachfiles, extract, jobs, scheduling

# A stand-in for `claude -p ... --output-format stream-json`: a tool event, a file in the learner folder,
# a result with a summary, an action line and one refused step.
FAKE = textwrap.dedent('''
    import json, os, sys
    text = sys.argv[-1]
    def ev(**kw):
        sys.stdout.buffer.write((json.dumps(kw, ensure_ascii=False) + "\\n").encode("utf-8"))
        sys.stdout.flush()
    ev(type="system", subtype="init")
    ev(type="assistant", message={"content": [{"type": "tool_use", "name": "Bash", "input": {"command": "uv run oknos report"}}]})
    coach = os.path.join(os.environ["OKNOS_LEARNER_DIR"], "coach")
    os.makedirs(coach, exist_ok=True)
    with open(os.path.join(coach, "prompt.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    summary = "Yarın için 12 alıştırma hazırladım.\\n<<oknos {\\"do\\":\\"open\\",\\"screen\\":\\"practise\\",\\"arg\\":null}>>"
    ev(type="result", subtype="success", is_error=False, result=summary,
       permission_denials=[{"tool_name": "Write", "tool_input": {"file_path": "src/oknos/x.py"}}])
''')


@pytest.fixture
def agent(tmp_path, monkeypatch, learner):
    script = tmp_path / "fake_agent.py"
    script.write_text(FAKE, encoding="utf-8")
    monkeypatch.setenv("OKNOS_AGENT_CMD", json.dumps([sys.executable, str(script)]))
    return script


# ---------- extraction ----------

def _zip(path, files: dict[str, str]):
    with zipfile.ZipFile(path, "w") as z:
        for name, body in files.items():
            z.writestr(name, body)
    return path


W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
S = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'


def _text(meta) -> str:
    return (extract.cache_dir() / f"{meta['sha']}.md").read_text(encoding="utf-8")


def test_text_and_tables_are_read_and_cached(learner, tmp_path):
    note = tmp_path / "note.txt"
    note.write_text("Αγαπητέ κύριε, το ενοίκιο είναι 300 ευρώ.", encoding="utf-8")
    meta = extract.extract(note)
    assert meta["kind"] == "text" and meta["needs_vision"] == [] and not meta["cached"]
    assert "ενοίκιο" in _text(meta)
    assert extract.extract(note)["cached"] is True  # the same content is not read twice

    menu = tmp_path / "menu.csv"
    menu.write_text("πιάτο;τιμή\nμουσακάς;12\n", encoding="utf-8")
    table = _text(extract.extract(menu))
    assert "| πιάτο | τιμή |" in table and "| μουσακάς | 12 |" in table


def test_word_and_excel_files_keep_their_tables(learner, tmp_path):
    docx = _zip(tmp_path / "letter.docx", {"word/document.xml": (
        f'<w:document {W}><w:body><w:p><w:r><w:t>Ειδοποίηση</w:t></w:r></w:p>'
        '<w:tbl><w:tr><w:tc><w:p><w:r><w:t>Ημέρα</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>Ώρα</w:t></w:r></w:p></w:tc></w:tr>'
        '<w:tr><w:tc><w:p><w:r><w:t>Δευτέρα</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>9:00</w:t></w:r></w:p></w:tc></w:tr>'
        '</w:tbl></w:body></w:document>')})
    text = _text(extract.extract(docx))
    assert "Ειδοποίηση" in text and "| Δευτέρα | 9:00 |" in text

    xlsx = _zip(tmp_path / "words.xlsx", {
        "xl/workbook.xml": f'<workbook {S}><sheets><sheet name="Λέξεις" sheetId="1"/></sheets></workbook>',
        "xl/sharedStrings.xml": f'<sst {S}><si><t>σπίτι</t></si><si><t>ev</t></si></sst>',
        "xl/worksheets/sheet1.xml": (f'<worksheet {S}><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c>'
                                     '<c r="B1" t="s"><v>1</v></c></row></sheetData></worksheet>')})
    text = _text(extract.extract(xlsx))
    assert "## Sheet: Λέξεις" in text and "| σπίτι | ev |" in text


def test_a_broken_office_file_says_so(learner, tmp_path):
    bad = tmp_path / "bad.docx"
    bad.write_bytes(b"not a zip")
    meta = extract.extract(bad)
    assert meta["unsupported"] and meta["chars"] == 0


def test_without_ocr_a_picture_is_for_the_agent_to_look_at(learner, tmp_path, monkeypatch):
    monkeypatch.setenv("OKNOS_TESSERACT", "")  # "" means: not installed
    photo = tmp_path / "notice.png"
    photo.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\0" * 64)
    meta = extract.extract(photo)
    assert meta["kind"] == "image" and meta["needs_vision"] == ["picture"]
    assert "LOOK YOURSELF" in extract.describe(meta)


def test_the_extract_command_reads_the_inbox(learner, capsys):
    from oknos.cli import main

    inbox = coachfiles.inbox_dir()
    inbox.mkdir(parents=True)
    (inbox / "class.txt").write_text("Σήμερα μάθαμε τον αόριστο.", encoding="utf-8")
    assert main(["extract", "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    files = out if isinstance(out, list) else out.get("files", [])
    assert [f["name"] for f in files] == ["class.txt"]


# ---------- what a run may do ----------

def test_a_run_may_write_only_in_the_learner_folder(learner, monkeypatch, tmp_path):
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: "claude")
    cmd = scheduling.agent_command("claude", "daily-prep", "x")
    assert "acceptEdits" not in " ".join(cmd) and "--permission-mode" not in cmd
    allowed = cmd[cmd.index("--allowedTools") + 1:cmd.index("--disallowedTools")]
    writes = [t for t in allowed if t.startswith(("Write(", "Edit("))]
    assert writes and all("learner" in t or "content/private" in t for t in writes)
    assert "WebFetch" in " ".join(allowed)  # daily-prep may read the web
    offline = scheduling.agent_command("claude", "mark", "x")
    assert "WebFetch" not in " ".join(offline[offline.index("--allowedTools"):offline.index("--disallowedTools")])
    denied = cmd[cmd.index("--disallowedTools") + 1:]
    assert any("secrets.env" in t for t in denied)


def test_the_podcast_run_may_not_render(learner, monkeypatch):
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: "claude")
    a = actions.get("podcast")
    cmd = scheduling.agent_command("claude", a.skill, "x", deny=a.deny)
    assert "Bash(uv run oknos podcast render:*)" in cmd[cmd.index("--disallowedTools"):]


def test_inputs_are_checked(learner):
    with pytest.raises(actions.ActionError):
        actions.get("rm -rf")
    assert actions.check_input(actions.get("capture"), "  bugün doktor  ") == "bugün doktor"
    with pytest.raises(actions.ActionError):
        actions.check_input(actions.get("capture"), "x" * 1001)
    with pytest.raises(actions.ActionError):
        actions.check_input(actions.get("podcast"), "../../etc")
    with pytest.raises(actions.ActionError):
        actions.check_input(actions.get("podcast-render"), "no-such-episode")
    with pytest.raises(actions.ActionError):
        actions.check_input(actions.get("tutor-save"), "no-such-thread")
    assert actions.check_input(actions.get("prep"), "ignored") is None


# ---------- the screen and its runs ----------

def test_the_catalogue_lists_what_the_coach_can_do(client, agent):
    data = client.get("/api/coach").json()
    ids = [a["id"] for a in data["actions"] if a["catalogue"]]
    assert {"checkin", "mark", "prep", "capture", "plan", "mock", "dates", "podcast", "talk"} <= set(ids)
    assert "podcast-render" not in ids and "tutor-save" not in ids  # follow-ups, never listed as cards
    assert data["running"] is None and data["agent"]
    mark = next(a for a in data["actions"] if a["id"] == "mark")
    assert mark["count"] == 0  # nothing waits to be marked


def test_a_run_writes_a_result_the_screen_shows(client, agent, learner, monkeypatch):
    # The server starts `oknos job <id>` as its own process; here the test runs it in place.
    monkeypatch.setattr(jobs, "spawn", lambda job: None)
    started = client.post("/api/coach/prep/start", json={"input": None}, headers={"X-Oknos-From": "home"}).json()
    assert started["action"] == "prep" and started["origin"] == "home"
    assert jobs.execute(started["id"]) == 0
    done = client.get(f"/api/jobs/{started['id']}").json()
    assert done["state"] == "ok" and done["summary"].startswith("Yarın için")
    assert done["links"] == [{"do": "open", "screen": "practise", "arg": None}]
    assert done["denied"] == 1
    prompt = (learner / "coach" / "prompt.txt").read_text(encoding="utf-8")
    assert "daily-prep" in prompt and "learner folder" in prompt
    assert not scheduling.lock_file().exists()  # the lock is released
    assert client.get("/api/jobs").json()["jobs"][0]["id"] == started["id"]


def test_one_run_at_a_time(client, agent, monkeypatch):
    monkeypatch.setattr(jobs, "busy", lambda: {"id": "x", "action": "mark"})
    r = client.post("/api/coach/prep/start", json={"input": None})
    assert r.status_code == 409


def test_only_the_apps_own_page_may_start_a_run(client, agent):
    r = client.post("/api/coach/prep/start", json={"input": None}, headers={"Origin": "http://evil.example"})
    assert r.status_code == 403
    r = client.post("/api/coach/nope/preview", json={"input": None})
    assert r.status_code == 422


def test_without_an_agent_nothing_starts(client, learner, monkeypatch):
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: None)
    monkeypatch.setattr(chat, "find", lambda *a, **k: None, raising=False)
    monkeypatch.setattr(actions, "agent_name", lambda profile=None: None)
    assert client.post("/api/coach/prep/start", json={"input": None}).status_code == 422


def test_the_demo_shows_the_list_and_runs_nothing(client, agent, monkeypatch):
    from oknos import paths

    monkeypatch.setattr(paths, "DEMO", True)
    data = client.get("/api/coach").json()
    assert data["demo"] and all(not a["ready"] for a in data["actions"])
    assert client.post("/api/coach/prep/start", json={"input": None}).status_code == 403
    assert client.post("/api/inbox?name=x.txt", content=b"x").status_code == 403


def test_only_two_runs_can_be_scheduled(client, agent):
    assert client.post("/api/schedules/coach", json={"on": True}).status_code == 404


# ---------- the inbox ----------

def test_a_file_brought_in_lands_in_the_inbox(client, learner):
    r = client.post("/api/inbox?name=../../letter.txt", content="Αγαπητή Ζεϊνέπ".encode("utf-8"))
    assert r.status_code == 200 and r.json()["name"] == "letter.txt"
    assert (coachfiles.inbox_dir() / "letter.txt").is_file()
    again = client.post("/api/inbox?name=letter.txt", content=b"x").json()
    assert again["name"] == "letter-2.txt"  # never overwrites
    assert client.post("/api/inbox?name=photo.heic", content=b"x").status_code == 415
    assert client.post("/api/inbox?name=run.exe", content=b"x").status_code == 415
    assert client.post("/api/inbox?name=empty.txt", content=b"").status_code == 422
    names = [f["name"] for f in client.get("/api/inbox").json()["files"]]
    assert names == ["letter-2.txt", "letter.txt"]
    assert client.delete("/api/inbox/letter-2.txt").status_code == 200
    assert client.delete("/api/inbox/.hidden").status_code == 404
    assert client.delete("/api/inbox/..%2Fprofile.json").status_code in (404, 405)  # never outside the inbox


# ---------- the chat offers runs, never starts them ----------

def test_the_chat_may_offer_only_listed_runs():
    text = ('Tamam.\n<<oknos {"do":"run","action":"mark","input":null}>>\n'
            '<<oknos {"do":"run","action":"podcast-render","input":"x"}>>\n'
            '<<oknos {"do":"run","action":"rm","input":null}>>\n'
            '<<oknos {"do":"open","screen":"coach","arg":null}>>')
    _, found = chat.split_actions(text)
    assert [(a["do"], a.get("action") or a.get("screen")) for a in found] == [("run", "mark"), ("open", "coach")]


def test_a_scheduled_run_is_listed_with_the_others(agent, learner):
    ok, detail = jobs.scheduled("daily-prep", "claude")
    assert ok, detail
    job = jobs.recent(1)[0]
    assert job["action"] == "prep" and job["origin"] == "schedule" and job["state"] == "ok"
    assert "exit=0" in (learner / "coach" / "runs.log").read_text(encoding="utf-8")


# ---------- Codex runs (its sandbox cannot start uv or Python: the app runs the oknos steps) ----------

def test_a_codex_run_is_narrowed_to_the_learner_folder(learner, monkeypatch):
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: "codex.exe")
    cmd = scheduling.agent_command("codex", "mark", "x")
    assert "--full-auto" not in cmd  # gone from Codex: it exits with "unexpected argument"
    assert cmd[cmd.index("--sandbox") + 1] == "workspace-write"
    assert cmd[cmd.index("-C") + 1] == str(learner)
    assert "sandbox_workspace_write.network_access=false" in cmd and 'web_search="disabled"' in cmd
    online = scheduling.agent_command("codex", "watch", "x")
    assert "sandbox_workspace_write.network_access=true" in online


def test_a_codex_run_gets_its_oknos_steps_done_and_one_round_of_fixes(learner, monkeypatch):
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: "codex.exe")
    calls = []

    def fake_call(cmd, env, log, timeout):  # stands in for codex.exe
        calls.append(cmd)
        coach = learner / "coach"
        coach.mkdir(parents=True, exist_ok=True)
        out = cmd[cmd.index("-o") + 1]
        if "resume" in cmd:
            (coach / "message.json").unlink()        # the fix: the broken file is gone
            open(out, "w", encoding="utf-8").write("Düzelttim.")
        else:
            log.write(json.dumps({"type": "thread.started", "thread_id": "t-123"}) + "\n")
            log.write(json.dumps({"type": "item.started", "item": {"type": "file_change",
                                  "changes": [{"path": str(coach / "message.json"), "kind": "add"}]}}) + "\n")
            (coach / "message.json").write_text("{not json", encoding="utf-8")
            open(out, "w", encoding="utf-8").write("Notunu yazdım.")
        log.flush()
        return 0

    monkeypatch.setattr(scheduling, "_call", fake_call)
    res = scheduling.execute("mark", "codex", text="Run the mark skill.", wait_lock=0)
    assert res["ok"], res
    first, again = calls
    prompt = first[-1]
    assert "never run `uv run" in prompt and "report.json" in prompt and "secrets.env" in prompt
    assert (learner / "coach" / "run" / "report.json").stat().st_size > 0  # the app ran `oknos report`
    assert again[:4] == ["codex.exe", "exec", "resume", "t-123"] and "message.json" in again[-1]
    assert res["summary"] == "Düzelttim."
    log = (learner / res["log"]).read_text(encoding="utf-8")
    assert "one more round" in log
    assert scheduling.activity(learner / res["log"], res["offset"]) == "Write: message.json"


def test_a_codex_run_that_leaves_problems_fails(learner, monkeypatch):
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: "codex.exe")

    def fake_call(cmd, env, log, timeout):
        (learner / "coach").mkdir(parents=True, exist_ok=True)
        (learner / "coach" / "message.json").write_text("{not json", encoding="utf-8")
        if "resume" not in cmd:
            log.write(json.dumps({"type": "thread.started", "thread_id": "t-9"}) + "\n")
        return 0

    monkeypatch.setattr(scheduling, "_call", fake_call)
    res = scheduling.execute("mark", "codex", text="x", wait_lock=0)
    assert not res["ok"] and "still found problems" in res["detail"]


def test_the_runs_agent_follows_the_learners_choice(learner, monkeypatch):
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: f"{agent}.exe")
    learner.mkdir(parents=True, exist_ok=True)
    (learner / "profile.json").write_text(json.dumps({"chat": {"agent": "claude"}, "runs": {"agent": "codex"}}), encoding="utf-8")
    assert scheduling.runs_agent() == "codex" and actions.agent_name() == "codex"
    (learner / "profile.json").write_text(json.dumps({"chat": {"agent": "claude"}, "runs": {"agent": "claude"}}), encoding="utf-8")
    assert scheduling.runs_agent() == "claude"
    (learner / "profile.json").write_text(json.dumps({"chat": {"agent": "claude"}}), encoding="utf-8")
    assert scheduling.runs_agent() == "claude"  # no choice: Claude Code, whatever the chat uses
    (learner / "profile.json").write_text(json.dumps({"runs": {"agent": "codex"}}), encoding="utf-8")
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: "claude.exe" if agent == "claude" else None)
    assert scheduling.runs_agent() == "claude"  # the chosen one is not installed: the next found


# ---------- Antigravity runs (experimental: deny rules, no commands, a check of the repository afterwards) ----------

def _settings(cmd):
    return json.loads(cmd[cmd.index("--settings") + 1])["permissions"]["deny"]


def test_an_antigravity_run_is_fenced_by_deny_rules(learner, monkeypatch):
    from oknos import paths

    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: "agy.exe")
    cmd = scheduling.agent_command("antigravity", "mark", "x")
    assert cmd[:3] == ["agy.exe", "-p", "x"] and cmd[cmd.index("--output-format") + 1] == "stream-json"
    deny = _settings(cmd)
    root = paths.REPO_ROOT.resolve()
    assert "command(*)" in deny and "read_url(*)" in deny  # no shell at all; no web for marking
    assert f"read_file({(learner.resolve() / 'secrets.env').as_posix()})" in deny
    for entry in ("src", "web", "docs", ".git", "AGENTS.md"):
        assert f"write_file({(root / entry).as_posix()})" in deny
    assert f"write_file({(root / 'content' / 'open').as_posix()})" in deny
    assert not any(r.startswith("write_file(") and "content/private" in r for r in deny)
    assert not any(r == f"write_file({learner.resolve().as_posix()})" for r in deny)
    assert "read_url(*)" not in _settings(scheduling.agent_command("antigravity", "watch", "x"))  # watch reads the web


def test_an_antigravity_run_gets_its_steps_done_a_fix_round_and_the_quota(learner, monkeypatch):
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "would-bill-the-api")
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: "agy.exe")
    quota = iter([{"left": 0.7, "reset": "2026-12-09T09:52:12Z"}, {"left": 0.62, "reset": "2026-12-09T09:52:12Z"}])
    monkeypatch.setattr(scheduling, "agy_usage", lambda exe=None: next(quota))
    monkeypatch.setattr(scheduling, "_git_state", lambda: {})
    calls = []

    def fake_call(cmd, env, log, timeout, cwd=None):  # stands in for agy.exe
        calls.append((cmd, env, cwd))
        coach = learner / "coach"
        coach.mkdir(parents=True, exist_ok=True)
        if "--conversation" in cmd:
            (coach / "message.json").unlink()
            log.write(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": "Düzelttim."}}) + "\n")
        else:
            log.write(json.dumps({"event": "init", "conversation_id": "c-42"}) + "\n")
            log.write(json.dumps({"event": "step_update", "step_update": {"state": "ACTIVE", "step_type": "tool",
                      "tool_name": "write_file", "tool_info": {"parameters": {"Path": str(coach / "message.json")}}}}) + "\n")
            log.write(json.dumps({"event": "step_update", "step_update": {"state": "ERROR", "step_type": "tool",
                      "tool_name": "write_file", "tool_info": {"parameters": {"Path": "C:/repo/src/x.py"},
                      "error": {"message": "Permission denied for write_file(C:/repo/src/x.py). Matches user-configured deny rule."}}}}) + "\n")
            (coach / "message.json").write_text("{not json", encoding="utf-8")
            log.write(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": "Notunu yazdım."}}) + "\n")
        log.flush()
        return 0

    monkeypatch.setattr(scheduling, "_call", fake_call)
    res = scheduling.execute("mark", "antigravity", text="Run the mark skill.", wait_lock=0)
    assert res["ok"], res
    (first, env, cwd), (again, _, _) = calls
    assert cwd == learner and "GEMINI_API_KEY" not in env
    assert "may not run any command" in first[2] and "report.json" in first[2]
    assert again[again.index("--conversation") + 1] == "c-42" and "message.json" in again[2]
    assert res["summary"] == "Düzelttim."
    assert res["quota_before"]["left"] == 0.7 and res["quota_after"]["left"] == 0.62
    assert res["denied"] == ["write_file: C:/repo/src/x.py"] and res["outside"] == []
    assert scheduling.activity(learner / res["log"], res["offset"]) == "Write: message.json"


def test_an_antigravity_run_that_writes_in_the_repository_fails(learner, monkeypatch):
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: "agy.exe")
    monkeypatch.setattr(scheduling, "agy_usage", lambda exe=None: None)
    states = iter([{"README.md": (1, 10)}, {"README.md": (2, 11), "src/oknos/x.py": (3, 1)}])
    monkeypatch.setattr(scheduling, "_git_state", lambda: next(states))

    def fake_call(cmd, env, log, timeout, cwd=None):
        log.write(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": "Tamam."}}) + "\n")
        return 0

    monkeypatch.setattr(scheduling, "_call", fake_call)
    res = scheduling.execute("mark", "antigravity", text="x", wait_lock=0)
    assert not res["ok"] and res["outside"] == ["README.md", "src/oknos/x.py"]
    assert "wrote outside" in res["detail"] and jobs._why(res["detail"]) == "outside"


def test_the_repository_check_ignores_the_private_content_and_unchanged_files(learner):
    before = {"web/app.js": (1, 1)}
    after = {"web/app.js": (1, 1), "content/private/greek-helper/x.json": (2, 2)}
    assert scheduling.outside_writes(before, after) == []
    assert scheduling.outside_writes(before, {"web/app.js": (5, 1)}) == ["web/app.js"]
    assert scheduling.outside_writes(None, after) == []  # git not there: nothing to say


def test_scheduled_runs_do_not_use_antigravity_unless_named(learner, monkeypatch):
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: f"{agent}.exe")
    learner.mkdir(parents=True, exist_ok=True)
    (learner / "profile.json").write_text(json.dumps({"runs": {"agent": "antigravity"}}), encoding="utf-8")
    assert scheduling.runs_agent() == "antigravity" and actions.agent_name() == "antigravity"
    assert scheduling.runs_agent(scheduled=True) == "claude"
    assert scheduling.runs_agent("antigravity", scheduled=True) == "antigravity"


def test_switching_a_schedule_on_never_picks_antigravity(client, learner, monkeypatch):
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: f"{agent}.exe")
    seen = []
    monkeypatch.setattr(scheduling, "add", lambda skill, every, at, day, agent: seen.append(agent) or "ok")
    learner.mkdir(parents=True, exist_ok=True)
    (learner / "profile.json").write_text(json.dumps({"runs": {"agent": "antigravity"}}), encoding="utf-8")
    assert client.post("/api/schedules/daily-prep", json={"on": True}).status_code == 200
    assert seen == ["claude"]


def test_the_weekly_quota_is_read_without_a_turn(learner, monkeypatch):
    seen = {}

    class Done:
        stdout = json.dumps({"command": {"data": {"groups": [{"buckets": [
            {"remaining_fraction": 0.702995, "reset_time": "2026-12-09T09:52:12Z"}]}]}}}).encode()

    def fake_run(cmd, **kw):
        seen["cmd"], seen["env"] = cmd, kw.get("env") or {}
        return Done()

    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setattr(scheduling.subprocess, "run", fake_run)
    assert scheduling.agy_usage("agy.exe") == {"left": 0.703, "reset": "2026-12-09T09:52:12Z"}
    assert seen["cmd"][:3] == ["agy.exe", "-p", "/usage"] and "GEMINI_API_KEY" not in seen["env"]


def test_the_confirm_sheet_says_antigravity_is_experimental(client, learner, monkeypatch):
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(actions, "agent_name", lambda profile=None: "antigravity")
    monkeypatch.setattr(scheduling, "agy_usage", lambda exe=None: {"left": 0.7, "reset": "2026-12-09T09:52:12Z"})
    f = client.post("/api/coach/prep/preview", json={"input": None}).json()
    assert f["agent"] == "Antigravity" and f["agent_id"] == "antigravity" and f["quota"]["left"] == 0.7
    assert client.get("/api/coach").json()["agent"]["experimental"] is True


# ---------- GitHub Copilot runs (copilot -p --output-format json: allow and deny rules, no shell) ----------

def test_a_copilot_run_is_fenced_by_its_rules(learner, monkeypatch):
    from oknos import paths

    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: "copilot.exe")
    cmd = scheduling.agent_command("copilot", "mark", "x")
    assert cmd[:3] == ["copilot.exe", "-p", "x"] and cmd[cmd.index("--output-format") + 1] == "json"
    pairs = list(zip(cmd, cmd[1:]))
    allow = [b for a, b in pairs if a == "--allow-tool"]
    deny = [b for a, b in pairs if a == "--deny-tool"]
    assert allow == [f"write({learner.resolve() / '**'})",
                     f"write({(paths.REPO_ROOT / 'content' / 'private').resolve() / '**'})"]
    assert {"shell", "memory", "url", f"read({learner.resolve() / 'secrets.env'})"} <= set(deny)
    assert "--max-ai-credits" in cmd and "--no-ask-user" in cmd and "--allow-all-tools" not in cmd
    watch = scheduling.agent_command("copilot", "watch", "x")
    assert ("--allow-tool", "url") in list(zip(watch, watch[1:]))  # watch reads the web


def test_a_copilot_run_gets_its_steps_done_a_fix_round_and_its_credits(learner, monkeypatch):
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: "copilot.exe")
    calls = []

    def ev(kind, **data):
        return json.dumps({"type": kind, "data": data}) + "\n"

    def fake_call(cmd, env, log, timeout, cwd=None):  # stands in for copilot.exe
        calls.append(cmd)
        coach = learner / "coach"
        coach.mkdir(parents=True, exist_ok=True)
        usage = cmd[cmd.index("--usage-output-file") + 1]
        if "--resume" in cmd:
            (coach / "message.json").unlink()
            log.write(ev("assistant.message", content="Düzelttim.", toolRequests=[]))
            log.write(json.dumps({"type": "result", "sessionId": "s-42", "exitCode": 0}) + "\n")
            Path(usage).write_text(json.dumps({"totalNanoAiu": 250_000_000}), encoding="utf-8")
        else:
            log.write(ev("session.start", sessionId="s-42"))
            log.write(ev("tool.execution_start", toolCallId="t1", toolName="apply_patch",
                         arguments=f"*** Begin Patch\n*** Add File: {coach / 'message.json'}\n+x\n*** End Patch\n"))
            log.write(ev("tool.execution_complete", toolCallId="t1", success=True, result={"content": "ok"}))
            log.write(ev("tool.execution_start", toolCallId="t2", toolName="powershell", arguments={"command": "uv run oknos report"}))
            log.write(ev("tool.execution_complete", toolCallId="t2", success=False,
                         error={"message": "Permission to run this tool was denied due to the following rules: `shell`"}))
            (coach / "message.json").write_text("{not json", encoding="utf-8")
            log.write(ev("assistant.message", content="Notunu yazdım.", toolRequests=[]))
            log.write(json.dumps({"type": "result", "sessionId": "s-42", "exitCode": 0}) + "\n")
            Path(usage).write_text(json.dumps({"totalNanoAiu": 1_500_000_000}), encoding="utf-8")
        log.flush()
        return 0

    monkeypatch.setattr(scheduling, "_call", fake_call)
    res = scheduling.execute("mark", "copilot", text="Run the mark skill.", wait_lock=0)
    assert res["ok"], res
    first, again = calls
    assert "may not run any command" in first[2] and "report.json" in first[2] and "GitHub Copilot" in first[2]
    assert again[again.index("--resume") + 1] == "s-42" and "message.json" in again[2]
    assert res["summary"] == "Düzelttim." and res["credits"] == 1.75
    assert res["denied"] == ["powershell: uv run oknos report"]
    assert scheduling.activity(learner / res["log"], res["offset"]) == "powershell"  # the last tool it tried
    assert scheduling.copilot_label({"toolName": "apply_patch", "arguments": "*** Add File: a/b/note.json\n"}) == "Write: note.json"
    assert scheduling.copilot_label({"toolName": "view", "arguments": {"path": "C:/r/docs/COACHING.md"}}) == "Read: COACHING.md"


def test_vs_codes_copilot_stand_in_is_not_the_cli(monkeypatch, tmp_path):
    shim = tmp_path / "copilot-shim" / "copilot.exe"
    monkeypatch.setattr(scheduling.shutil, "which", lambda name: str(shim))
    monkeypatch.setattr(scheduling, "_found", {})
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "none"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "none"))
    monkeypatch.setattr(scheduling.Path, "home", classmethod(lambda cls: tmp_path / "home"))
    assert scheduling.find_agent("copilot") is None
    real = tmp_path / "none" / "GitHubCopilotCLI"
    real.mkdir(parents=True)
    (real / ("copilot.exe" if os.name == "nt" else "copilot")).write_text("", encoding="utf-8")
    assert scheduling.find_agent("copilot").endswith(("copilot.exe", "copilot"))
    assert "copilot-shim" not in scheduling.find_agent("copilot")


# ---------- OpenCode runs (opencode run --standalone --format json: rules in its environment, no shell) ----------

def test_an_opencode_run_is_fenced_and_never_scheduled_unless_named(learner, monkeypatch):
    from oknos import opencode

    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: f"{agent}.exe")
    cmd = scheduling.agent_command("opencode", "mark", "x")
    assert cmd == ["opencode.exe", "run", "--standalone", "--format", "json", "--archived", "-m", opencode.DEFAULT_MODEL]
    assert "x" not in cmd                                   # the prompt goes on stdin
    learner.mkdir(parents=True, exist_ok=True)
    (learner / "profile.json").write_text(json.dumps({"runs": {"agent": "opencode"},
                                                       "opencode": {"model": "opencode/deepseek-v4.1-flash-free"}}),
                                          encoding="utf-8")
    assert scheduling.agent_command("opencode", "mark", "x")[-1] == "opencode/deepseek-v4.1-flash-free"
    assert scheduling.runs_agent() == "opencode"
    assert scheduling.runs_agent(scheduled=True) == "claude"
    assert scheduling.runs_agent("opencode", scheduled=True) == "opencode"


def test_an_opencode_run_gets_its_steps_done_a_fix_round_and_its_count(learner, monkeypatch):
    from oknos import opencode

    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "would-bill-per-token")
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: "opencode.exe")
    calls = []

    def ev(kind, **kw):
        return json.dumps({"type": kind, "sessionID": "ses_42", **kw}) + "\n"

    def fake_call(cmd, env, log, timeout, cwd=None, stdin=None):  # stands in for opencode.exe
        calls.append({"cmd": cmd, "stdin": stdin, "env": env, "cwd": cwd})
        coach = learner / "coach"
        coach.mkdir(parents=True, exist_ok=True)
        log.write(ev("step_start", part={"type": "step-start"}))
        if "--session" in cmd:
            (coach / "message.json").unlink()
            log.write(ev("text", part={"type": "text", "text": "Düzelttim."}))
        else:
            log.write(ev("tool_use", part={"tool": "write", "state": {"status": "completed",
                                                                      "input": {"path": str(coach / "message.json")}}}))
            log.write(ev("tool_use", part={"tool": "write", "state": {"status": "error", "input": {"path": "C:/r/AGENTS.md"},
                                                                      "error": "Permission denied: edit"}}))
            (coach / "message.json").write_text("{not json", encoding="utf-8")
            log.write(ev("text", part={"type": "text", "text": "Notunu yazdım."}))
        log.write(ev("step_finish", part={"reason": "stop", "cost": 0,
                                          "tokens": {"input": 1000, "output": 50, "reasoning": 0, "cache": {"read": 500, "write": 0}}}))
        log.flush()
        return 0

    monkeypatch.setattr(scheduling, "_call", fake_call)
    res = scheduling.execute("mark", "opencode", text="Run the mark skill.", wait_lock=0)
    assert res["ok"], res
    first, again = calls
    assert first["stdin"].startswith("Run the mark skill.") and "may not run any command" in first["stdin"]
    assert "report.json" in first["stdin"] and first["cwd"] is None          # from the repository's root
    rules = json.loads(first["env"]["OPENCODE_CONFIG_CONTENT"])["permissions"]
    assert rules[0] == {"action": "*", "resource": "*", "effect": "deny"}
    assert {r["action"] for r in rules if r["effect"] == "allow"} == {"read", "glob", "skill", "edit",
                                                                      *(["external_directory"] if any(
                                                                          r["action"] == "external_directory" for r in rules) else [])}
    assert "OPENAI_API_KEY" not in first["env"] and "OPENCODE_DISABLE_PROJECT_CONFIG" not in first["env"]  # AGENTS.md read
    assert again["cmd"][again["cmd"].index("--session") + 1] == "ses_42" and "message.json" in again["stdin"]
    assert res["summary"] == "Düzelttim."
    assert res["denied"] == ["write: C:/r/AGENTS.md"] and res["outside"] == []
    assert scheduling.activity(learner / res["log"], res["offset"]) == "Write: AGENTS.md"   # the last tool it tried
    assert res["usage"]["agent"] == "opencode" and res["usage"]["model"] == opencode.DEFAULT_MODEL
    assert res["usage"]["basis"] == "free" and res["usage"]["usd"] == 0
    assert res["usage"]["tokens"] == {"in": 2000, "out": 100, "cache_read": 1000, "cache_write": 0}


def _limited_opencode(monkeypatch, answer_on: int | None):
    """A stand-in for opencode.exe that hits a free limit, and answers on call number `answer_on` (1-based)."""
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: "opencode.exe")
    calls = []

    def fake_call(cmd, env, log, timeout, cwd=None, stdin=None):
        calls.append({"model": cmd[cmd.index("-m") + 1], "session": "--session" in cmd, "stdin": stdin})
        log.write(json.dumps({"type": "step_start", "sessionID": "ses_1", "part": {}}) + "\n")
        if len(calls) == answer_on:
            log.write(json.dumps({"type": "text", "sessionID": "ses_1", "part": {"text": "Bakılacak bir şey yok."}}) + "\n")
            log.write(json.dumps({"type": "step_finish", "sessionID": "ses_1", "part": {"reason": "stop", "cost": 0,
                                                                                      "tokens": {"input": 10}}}) + "\n")
            return 0
        log.write(json.dumps({"type": "error", "sessionID": "ses_1", "error": {
            "type": "provider.free-limit", "message": "Free usage limit reached.", "status": 429}}) + "\n")
        return 1

    monkeypatch.setattr(scheduling, "_call", fake_call)
    return calls


def test_an_opencode_run_goes_on_after_a_free_limit(learner, monkeypatch):
    from oknos import opencode

    calls = _limited_opencode(monkeypatch, answer_on=3)
    res = scheduling.execute("mark", "opencode", text="Run the mark skill.", wait_lock=0)
    assert res["ok"], res
    assert [c["model"] for c in calls] == [opencode.DEFAULT_MODEL, opencode.DEFAULT_MODEL, opencode.FREE_MODELS[1]]
    assert [c["session"] for c in calls] == [False, True, True] and "Go on" in calls[1]["stdin"]
    assert res["summary"] == "Bakılacak bir şey yok." and res["usage"]["model"] == opencode.FREE_MODELS[1]


def test_an_opencode_run_at_its_free_limit_fails_and_says_why(learner, monkeypatch):
    calls = _limited_opencode(monkeypatch, answer_on=None)
    res = scheduling.execute("mark", "opencode", text="Run the mark skill.", wait_lock=0)
    assert not res["ok"] and "Free usage limit reached." in res["detail"] and len(calls) == 3
    from oknos import jobs
    assert jobs._why(res["detail"]) == "limit"
