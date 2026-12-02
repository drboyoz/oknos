"""The Koç screen: what the coach can do (src/oknos/actions.py), its runs (jobs.py), the inbox and the local
extraction a run reads first (extract.py). The agent is a stand-in that prints stream-json."""

import json
import sys
import textwrap
import zipfile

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
