"""The app's own steps around an agent run (src/oknos/runsteps.py), the run's model and effort, the narrowed
commands, a daily prep with nothing due, and the exam-dates gate (src/oknos/watchgate.py). 2026-12-06."""

import json
from datetime import timedelta

import pytest

from oknos import db, report, runsteps, scheduling, watchgate


def _profile(learner, **runs):
    learner.mkdir(parents=True, exist_ok=True)
    (learner / "profile.json").write_text(json.dumps({"ui_lang": "tr", "runs": runs}), encoding="utf-8")


# ---------- the report a skill reads ----------

def test_a_skill_gets_only_its_sections():
    stages = [{"id": f"lesson-{i:02d}", "level": "A1", "share": 0.5, "chapter": {"read": i < 3}, "can_do": ["x"] * 9}
              for i in range(1, 9)]
    data = {"report_version": 4, "profile": {"ui_lang": "tr"}, "mocks": {"runs": []}, "recent_wrong": list(range(40)),
            "curriculum": {"current": {"id": "lesson-03"}, "stages": stages}, "pace": {"ahead": ["lesson-04"]},
            "generated_stock": [], "level_tests": {}}
    out = report.for_skill(data, "daily-prep")
    assert "mocks" not in out and "level_tests" not in out and out["for_skill"] == "daily-prep"
    assert len(out["recent_wrong"]) == 15
    full = {s["id"] for s in out["curriculum"]["stages"] if "can_do" in s}
    assert full == {"lesson-03", "lesson-04"}                       # the current stage and the one ahead, in full
    assert out["curriculum"]["stages"][0] == {"id": "lesson-01", "level": "A1", "share": 0.5, "answered_share": None, "mastered": None,
                                              "passed_check": None, "read": True}
    assert report.for_skill(data, "write-chapter") is data          # a skill without a digest reads everything


# ---------- the command line of a run ----------

def _arg(cmd, flag):
    return cmd[cmd.index(flag) + 1] if flag in cmd else None


def test_a_claude_run_has_no_shell_and_a_medium_effort(learner, monkeypatch):
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: "claude.exe")
    cmd = scheduling.agent_command("claude", "daily-prep", "x")
    assert "Bash" not in _arg(cmd, "--tools").split(",") and "--disable-slash-commands" in cmd
    assert not any(t.startswith("Bash(") for t in cmd) and _arg(cmd, "--effort") == "medium"
    assert _arg(cmd, "--model") == "claude-sonnet-5-5"              # Sonnet unless chosen otherwise
    watch = scheduling.agent_command("claude", "watch", "x")
    assert _arg(watch, "--model") == "claude-haiku-5-5" and _arg(watch, "--fallback-model") == "haiku"
    assert _arg(watch, "--effort") == "low"
    mock = scheduling.agent_command("claude", "mock-exam", "x")
    # exams: Opus 5.5 by name (the default turned out to be Opus 5, 2026-12-07), thinking as it sees fit
    assert _arg(mock, "--model") == "claude-opus-5-5" and _arg(mock, "--fallback-model") == "opus"
    assert "--effort" not in mock


def test_an_older_claude_code_gets_the_alias_for_a_model_it_does_not_know(monkeypatch):
    # Claude Code 2.1.233 answers --model claude-opus-5-5 with a 400 ("2.1.280 or newer is required"), which
    # --fallback-model does not catch: the alias is asked for instead, and `oknos health` says to update.
    monkeypatch.setattr(scheduling, "_claude_version", {"old.exe": (2, 1, 233), "new.exe": (2, 1, 280)})
    assert scheduling.claude_model_args("opus", "old.exe") == ["--model", "opus"]
    assert scheduling.claude_model_args("opus", "new.exe") == ["--model", "claude-opus-5-5", "--fallback-model", "opus"]
    assert scheduling.claude_model_args("sonnet", "old.exe") == ["--model", "claude-sonnet-5-5", "--fallback-model", "sonnet"]
    assert scheduling.claude_model_args(None, "old.exe") == []


def test_the_rollback_switch_gives_the_old_commands_back_narrowed(learner, monkeypatch):
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: "claude.exe")
    _profile(learner, app_steps=False, model="sonnet", effort="high")
    cmd = scheduling.agent_command("claude", "daily-prep", "x")
    assert "Bash" in _arg(cmd, "--tools").split(",") and "Bash(uv run oknos report:*)" in cmd
    assert _arg(cmd, "--model") == "claude-sonnet-5-5" and _arg(cmd, "--effort") == "high"
    allowed = " ".join(scheduling.RUN_COMMANDS)
    assert "oknos schema" not in allowed and "oknos stop" not in allowed and "oknos schedule" not in allowed
    assert "Bash(uv run oknos:*)" not in scheduling.RUN_COMMANDS


# ---------- a run with the app's steps ----------

def _fake_claude(calls, problems_first=True):
    def fake_call(cmd, env, log, timeout, cwd=None):
        calls.append(cmd)
        log.write(json.dumps({"type": "system", "subtype": "init", "session_id": "sess-1"}) + "\n")
        log.write(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "Hazırladım.",
                              "total_cost_usd": 0.5, "usage": {"input_tokens": 1, "output_tokens": 10}}) + "\n")
        log.flush()
        return 0
    return fake_call


def test_the_app_does_the_steps_and_one_round_of_fixes(learner, monkeypatch):
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: "claude.exe")
    digest = {"generated_stock": [{"unseen_servable": 3}], "activity": {"days_since_last_practice": 0},
              "submissions": {"pending": [{"submission_id": 4, "text": "Γεια"}]}, "pace": {"ahead": []}}
    monkeypatch.setattr(runsteps, "prepare", lambda skill, log: (["the record -> coach/run/report.json"], digest))
    checks = iter(["`oknos validate`: items/x.json: bad", ""])
    monkeypatch.setattr(runsteps, "check", lambda skill, since, log, expect_items=False: next(checks))
    after = []
    monkeypatch.setattr(runsteps, "after", lambda skill, since, log, audio=True: after.append(audio) or ["reloaded"])
    calls = []
    monkeypatch.setattr(scheduling, "_call", _fake_claude(calls))
    res = scheduling.execute("daily-prep", "claude", wait_lock=0)
    assert res["ok"], res
    first, again = calls
    prompt = first[2]
    assert "TODAY'S PARTS" in prompt and "write 8–15 items" in prompt and "1 submission(s) wait" in prompt
    assert "You may not run any command" in prompt and "report.json" in prompt
    assert _arg(again, "--resume") == "sess-1" and "bad" in again[2]
    assert after == [True] and res["app_steps"] == ["reloaded"]


def test_a_daily_prep_with_nothing_due_starts_no_agent(learner, monkeypatch):
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: "claude.exe")
    _profile(learner)
    digest = {"generated_stock": [{"unseen_servable": 55}], "submissions": {"pending": []}, "pace": {"ahead": []}}
    monkeypatch.setattr(runsteps, "prepare", lambda skill, log: ([], digest))
    monkeypatch.setattr(scheduling, "_call", lambda *a, **k: pytest.fail("the agent was started"))
    res = scheduling.execute("daily-prep", "claude", wait_lock=0)
    assert res["ok"] and res["skipped"].startswith("nothing is due today: 55 unseen")
    assert res["summary"].startswith("Bugün hazırlanacak bir şey yok")
    assert "skipped: nothing is due" in (learner / "coach" / "runs.log").read_text(encoding="utf-8")


def test_the_parts_follow_the_record(learner):
    away = runsteps.daily_parts({"generated_stock": [], "activity": {"days_since_last_practice": 4}})
    assert away["items"] == {"due": True, "max": 5, "why": "the learner has not practised for 4 days"}
    fast = runsteps.daily_parts({"generated_stock": [], "pace": {"fast": True}})
    assert fast["items"]["max"] == 20 and not fast["none_due"]
    text = runsteps.parts_text(fast)
    assert "Skip step 2" in text and "Skip step 5b" in text and "do not read the podcast skill" in text


def test_a_render_stays_in_the_free_quotas():
    assert runsteps.fits({"by_provider": {"google": {"chars": 9000, "used_this_month": 700_000, "free": 1_000_000}}})[0]
    assert not runsteps.fits({"by_provider": {"google": {"chars": 9000, "used_this_month": 795_000,
                                                         "free": 1_000_000}}})[0]
    assert not runsteps.fits({"by_provider": {"gemini": {"chars": 9000, "requests": 30, "requests_today": 80,
                                                         "daily_requests": 100}}})[0]


# ---------- the exam-dates gate ----------

def test_the_watch_gate_runs_only_on_a_change(learner, monkeypatch):
    pages = {"https://a.example/exam": "1"}
    monkeypatch.setattr(watchgate, "sources", lambda: list(pages))
    monkeypatch.setattr(watchgate, "fingerprint", lambda url: pages[url])
    log = (learner / "x.log")
    learner.mkdir(parents=True, exist_ok=True)
    with log.open("w", encoding="utf-8") as f:
        assert watchgate.should_run(f) == (True, "first check")
        watchgate.remember()
        go, why = watchgate.should_run(f)
        assert not go and why.startswith("no official page changed")
        pages["https://a.example/exam"] = "2"
        assert watchgate.should_run(f) == (True, "changed: https://a.example/exam")
        watchgate.remember()
        state = json.loads(watchgate.state_file().read_text(encoding="utf-8"))
        state["last_full_run"] = (db.current() - timedelta(days=40)).isoformat()
        watchgate.state_file().write_text(json.dumps(state), encoding="utf-8")
        assert watchgate.should_run(f)[0]                         # a full check at least every five weeks
        _profile(learner, watch_gate=False)
        assert watchgate.should_run(f) == (True, "the gate is off (runs.watch_gate)")


def test_a_page_fingerprint_ignores_scripts_and_keeps_pdf_links():
    a = watchgate.text_of('<html><script>var t=1</script><p>Εξετάσεις  Μαΐου</p><a href="/x/2027.pdf">pdf</a></html>')
    b = watchgate.text_of('<html><script>var t=2</script><p>Εξετάσεις Μαΐου</p><a href="/x/2027.pdf">pdf</a></html>')
    assert a == b and "/x/2027.pdf" in a and "var t" not in a


def test_the_scheduled_watch_skips_its_agent_when_nothing_changed(learner, monkeypatch):
    monkeypatch.delenv("OKNOS_AGENT_CMD", raising=False)
    monkeypatch.setattr(scheduling, "find_agent", lambda agent: "claude.exe")
    monkeypatch.setattr(runsteps, "prepare", lambda skill, log: ([], None))
    monkeypatch.setattr(watchgate, "should_run", lambda log: (False, "no official page changed since 2026-12-01"))
    monkeypatch.setattr(scheduling, "_call", lambda *a, **k: pytest.fail("the agent was started"))
    res = scheduling.execute("watch", "claude", wait_lock=0, origin="schedule")
    assert res["ok"] and res["skipped"].startswith("no official page changed")
