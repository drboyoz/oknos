"""What the agent work costs (src/oknos/usage.py): every run and chat turn leaves a line in learner/usage.jsonl,
the runs already on disk are added once, and the sums the Settings screen shows."""

import json
import sys
import textwrap
from datetime import date

import pytest

from oknos import chat, jobs, scheduling, usage

# A stand-in for `claude -p ... --output-format stream-json` whose result says what it spent, as Claude Code's does.
FAKE = textwrap.dedent('''
    import json, sys
    def ev(**kw):
        sys.stdout.buffer.write((json.dumps(kw) + "\\n").encode("utf-8"))
    ev(type="system", subtype="init")
    ev(type="result", subtype="success", is_error=False, result="Hazır.", num_turns=12, duration_ms=95000,
       total_cost_usd=1.25, usage={"input_tokens": 40, "output_tokens": 9000, "cache_read_input_tokens": 800000,
                                   "cache_creation_input_tokens": 30000},
       modelUsage={"claude-haiku-4-5-20251001": {"costUSD": 0.05}, "claude-opus-5[1m]": {"costUSD": 1.2}})
''')


@pytest.fixture
def agent(tmp_path, monkeypatch, learner):
    script = tmp_path / "fake_agent.py"
    script.write_text(FAKE, encoding="utf-8")
    monkeypatch.setenv("OKNOS_AGENT_CMD", json.dumps([sys.executable, str(script)]))
    return script


def test_claude_codes_result_is_read_as_api_equivalent():
    m = usage.measure([{"type": "result", "total_cost_usd": 2.5, "num_turns": 3, "duration_ms": 60000,
                        "usage": {"input_tokens": 5, "output_tokens": 700, "cache_read_input_tokens": 9000,
                                  "cache_creation_input_tokens": 100},
                        "modelUsage": {"claude-sonnet-5-5": {"costUSD": 2.5}}}], "claude")
    assert m["usd"] == 2.5 and m["cost_basis"] == "api" and m["model"] == "claude-sonnet-5-5"
    assert m["tokens"] == {"in": 5, "out": 700, "cache_read": 9000, "cache_write": 100} and m["seconds"] == 60


def test_codex_tokens_are_priced_as_our_estimate():
    m = usage.measure([{"type": "turn.completed", "usage": {"input_tokens": 1_000_000, "cached_input_tokens": 800_000,
                                                            "output_tokens": 10_000}}], "codex")
    assert m["tokens"]["in"] == 200_000 and m["tokens"]["cache_read"] == 800_000   # the cached part is not counted twice
    assert m["cost_basis"] == "estimate" and m["usd"] == usage.estimate_codex(m["tokens"]) > 0


def test_a_run_leaves_one_line(agent, learner):
    ok, detail = jobs.scheduled("daily-prep", "claude")
    assert ok, detail
    (row,) = usage.rows()
    assert row["what"] == "daily-prep" and row["origin"] == "schedule" and row["agent"] == "claude"
    assert row["model"] == "claude-opus-5[1m]" and row["models"] == ["claude-haiku-4-5", "claude-opus-5[1m]"]
    assert row["usd"] == 1.25 and row["basis"] == "api" and row["tokens"]["out"] == 9000 and row["turns"] == 12
    assert row["id"] == jobs.recent(1)[0]["id"]           # the job's id: the backfill never counts it twice
    assert usage.backfill() == 0 and len(usage.rows()) == 1


def test_copilot_credits_are_its_dollars(learner):
    row = usage.record("mark", "copilot", credits=1.75, measured=usage.measure([], "copilot"))
    assert row["usd"] == 0.0175 and row["basis"] == "credits" and "tokens" not in row


def test_runs_before_the_count_are_added_from_the_logs(learner):
    runs = learner / "logs" / "runs"
    runs.mkdir(parents=True)
    result = {"type": "result", "subtype": "success", "total_cost_usd": 10.0, "duration_ms": 1_200_000,
              "usage": {"input_tokens": 1, "output_tokens": 50000, "cache_read_input_tokens": 1, "cache_creation_input_tokens": 1}}
    (runs / "2026-12-02-daily-prep.log").write_text(
        "\n--- 2026-12-02T18:30:05+02:00 daily-prep with claude (job 20261202-183005-0e66) ---\n"
        + json.dumps(result) + "\n", encoding="utf-8")
    (runs / "2026-11-21-daily-prep.log").write_text(
        "\n--- 2026-11-21T19:01:38+02:00 daily-prep with claude ---\nDone. Scheduled daily prep.\n", encoding="utf-8")
    (runs / "2026-11-25-daily-prep.log").write_text(          # a run that never got going: nothing to count
        "\n--- 2026-11-25T18:30:00+02:00 daily-prep with claude ---\nNot logged in\n", encoding="utf-8")
    coach = learner / "coach"
    coach.mkdir(parents=True, exist_ok=True)
    (coach / "runs.log").write_text(
        "2026-11-21T19:11:15+02:00 daily-prep ok exit=0 10.0min log=logs/runs/2026-11-21-daily-prep.log\n"
        "2026-12-02T18:51:15+02:00 daily-prep ok exit=0 20.0min log=logs/runs/2026-12-02-daily-prep.log\n",
        encoding="utf-8")
    assert usage.backfill() == 2
    old, new = sorted(usage.rows(), key=lambda r: r["when"])
    assert new["id"] == "20261202-183005-0e66" and new["usd"] == 10.0 and new["seconds"] == 1200 and "estimate" not in new
    assert old["estimate"] == "minutes" and old["seconds"] == 600 and old["usd"] == 5.0   # $0.50 a minute, measured
    assert usage.backfill() == 0                                   # once only

    s = usage.summary(date(2026, 12, 6), fill=False)
    assert s["first"] == "2026-11-21" and s["measured_from"] == "2026-12-02"
    assert s["totals"]["all"]["usd"] == 15.0 and s["totals"]["all"]["estimated"] == 1
    assert s["totals"]["week"]["usd"] == 10.0                    # the week from Monday 30 November
    assert s["by_kind"][0]["key"] == "daily-prep" and s["by_kind"][0]["avg_usd"] == 7.5
    assert [w["usd"] for w in s["weeks"][-3:]] == [5.0, 0, 10.0]
    assert s["days"][-1]["date"] == "2026-12-06" and len(s["days"]) == 14


def test_the_voice_chat_is_counted_at_openais_price(learner):
    folder = learner / "voice-chat"
    folder.mkdir(parents=True)
    (folder / "usage.jsonl").write_text(json.dumps({"date": "2026-12-05T10:00:00+02:00", "thread": "t1", "minutes": 4.0,
                                                    "before": None, "after": None}) + "\n", encoding="utf-8")
    s = usage.summary(date(2026, 12, 6), fill=False)
    (kind,) = s["by_kind"]
    assert kind["key"] == "voice" and kind["usd"] == 0.2 and kind["basis"] == ["voice"]


def test_a_chat_turn_is_counted(client, learner, tmp_path, monkeypatch):
    fake = tmp_path / "fake_chat.py"
    fake.write_text(textwrap.dedent('''
        import json, sys
        sys.stdin.buffer.read()
        print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "Evet.",
                          "total_cost_usd": 0.04, "usage": {"input_tokens": 3, "output_tokens": 120,
                          "cache_read_input_tokens": 20000, "cache_creation_input_tokens": 0}}), flush=True)
    '''), encoding="utf-8")
    monkeypatch.setenv("OKNOS_CHAT_CMD", json.dumps([sys.executable, str(fake)]))
    r = client.post("/api/chat", json={"message": "Merhaba", "thread_id": None, "context": {"screen": "home"}})
    assert '"done"' in r.text
    (row,) = usage.rows()
    assert row["what"] == "chat" and row["origin"] == "chat" and row["usd"] == 0.04 and row["model"] == "sonnet"
    assert client.get("/api/usage").json()["totals"]["all"]["runs"] == 1


def test_the_demo_shows_no_costs(client, monkeypatch):
    from oknos import paths

    monkeypatch.setattr(paths, "DEMO", True)
    assert client.get("/api/usage").status_code in (403, 404)


def test_every_kind_has_a_name_in_both_languages():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1] / "web" / "i18n"
    for lang in ("en", "tr"):
        strings = json.loads((root / f"{lang}.json").read_text(encoding="utf-8"))
        assert all(f"usage_kind_{k}" in strings for k in usage.KINDS), lang
        assert all(f"usage_basis_{b}" in strings for b in ("api", "estimate", "credits", "quota", "voice")), lang


def test_a_codex_chat_turn_is_counted_from_its_json(client, learner, tmp_path, monkeypatch):
    fake = tmp_path / "fake_codex.py"
    fake.write_text(textwrap.dedent('''
        import json, sys
        sys.stdin.buffer.read()
        args = sys.argv[1:]
        assert "--json" in args
        open(args[args.index("-o") + 1], "w", encoding="utf-8").write("Evet.")
        print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": 5000, "cached_input_tokens": 4000,
                                                              "output_tokens": 200}}), flush=True)
    '''), encoding="utf-8")
    monkeypatch.delenv("OKNOS_CHAT_CMD", raising=False)
    monkeypatch.setattr(chat, "pick", lambda profile: ("codex", [sys.executable, str(fake)]))
    r = client.post("/api/chat", json={"message": "Merhaba", "thread_id": None, "context": {"screen": "home"}})
    assert '"done"' in r.text, r.text
    (row,) = usage.rows()
    assert row["agent"] == "codex" and row["basis"] == "estimate"
    assert row["tokens"] == {"in": 1000, "out": 200, "cache_read": 4000, "cache_write": 0} and row["usd"] > 0
