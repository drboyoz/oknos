"""OpenCode's rules, environment and output (src/oknos/opencode.py). docs/design/OPENCODE.md has the live probes."""

import json
import sys

import pytest

from oknos import opencode, paths, usage


def effect(rules: list[dict], action: str, resource: str) -> str:
    """What OpenCode would decide: the last matching rule wins; `*` matches anything (also across folders)."""
    import fnmatch
    out = "ask"
    for r in rules:
        if fnmatch.fnmatchcase(action, r["action"]) and fnmatch.fnmatchcase(resource, r["resource"]):
            out = r["effect"]
    return out


def test_the_chat_only_reads_and_never_the_keys_file(learner):
    rules = opencode.chat_config()["permissions"]
    assert rules[0] == {"action": "*", "resource": "*", "effect": "deny"}
    assert effect(rules, "read", "content/open/x.json") == "allow"
    assert effect(rules, "read", "learner/secrets.env") == "deny"
    for action in ("edit", "shell", "grep", "webfetch", "websearch", "skill", "subagent", "context7_search"):
        assert effect(rules, action, "learner/x.json") == "deny", action


def test_a_run_writes_only_in_the_learner_folder_and_private_content(learner, monkeypatch):
    rel = learner.resolve().relative_to(paths.REPO_ROOT.resolve()).as_posix() if learner.resolve().is_relative_to(
        paths.REPO_ROOT.resolve()) else None
    rules = opencode.run_config(online=False)["permissions"]
    assert rules[0]["effect"] == "deny" and rules[0]["action"] == "*"
    assert effect(rules, "edit", "content/private/greek-helper/items/a.json") == "allow"
    assert effect(rules, "edit", "content/open/x.json") == "deny"
    assert effect(rules, "edit", "AGENTS.md") == "deny"
    assert effect(rules, "grep", "FAKE_KEY") == "deny"          # grep cannot be kept out of a folder
    assert effect(rules, "shell", "uv run oknos reload") == "deny"
    assert effect(rules, "webfetch", "https://example.com") == "deny"
    assert effect(rules, "skill", "mark") == "allow"
    assert effect(rules, "read", "learner/secrets.env") == "deny" and effect(rules, "read", "x/secrets.env") == "deny"
    if rel is None:    # the tests' learner folder lies outside the repository: matched by its full path
        place = learner.resolve().as_posix()
        assert effect(rules, "external_directory", f"{place}/coach/x.json") == "allow"
        assert effect(rules, "edit", f"{place}/coach/x.json") == "allow"
    else:
        assert effect(rules, "edit", f"{rel}/coach/x.json") == "allow"
    online = opencode.run_config(online=True)["permissions"]
    assert effect(online, "webfetch", "https://example.com") == "allow" and effect(online, "websearch", "x") == "allow"


def test_no_paid_key_reaches_opencode_and_no_update_check(monkeypatch):
    base = {"OPENAI_API_KEY": "a", "ANTHROPIC_API_KEY": "b", "OPENROUTER_API_KEY": "c", "AWS_SECRET_ACCESS_KEY": "d",
            "PATH": "x", "OPENCODE_CONFIG_CONTENT": "theirs"}
    env = opencode.config_env({"permissions": []}, base, project=False)
    assert not any(k.endswith("_API_KEY") or k.startswith("AWS_") for k in env)
    assert env["PATH"] == "x" and env["OPENCODE_DISABLE_AUTOUPDATE"] == "1" and env["OPENCODE_DISABLE_CLAUDE_CODE"] == "1"
    assert json.loads(env["OPENCODE_CONFIG_CONTENT"]) == {"permissions": []}
    assert env["OPENCODE_DISABLE_PROJECT_CONFIG"] == "1"
    assert "OPENCODE_DISABLE_PROJECT_CONFIG" not in opencode.config_env({}, base, project=True)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows install folders; faking os.name breaks pathlib on Linux")
def test_the_real_program_comes_before_a_cmd_stand_in(monkeypatch, tmp_path):
    exe = tmp_path / "Local" / "Programs" / "ai.opencode.desktop" / "resources" / "opencode-cli.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setattr(opencode.shutil, "which", lambda name: str(tmp_path / "bin" / "opencode.cmd"))
    assert opencode.find() == str(exe)
    exe.unlink()
    assert opencode.find().endswith("opencode.cmd")


def test_the_model_and_its_free_fallback():
    assert opencode.model_for({}) == opencode.DEFAULT_MODEL == "opencode/hy4-flash-free"
    assert opencode.model_for({"opencode": {"model": "openai/gpt-6.1-terra"}}) == "openai/gpt-6.1-terra"
    assert opencode.fallback("opencode/hy4-flash-free") == "opencode/deepseek-v4.1-flash-free"
    assert opencode.fallback("openai/gpt-6.1-terra") is None   # a paid model is never swapped for another
    assert opencode.free("opencode/big-pickle") and not opencode.free("opencode/gpt-6.1-sol")


def test_its_output_is_read_into_labels_refusals_and_errors():
    read = {"tool": "read", "state": {"status": "completed", "input": {"path": "C:/r/docs/COACHING.md"}}}
    assert opencode.label(read) == "Read: COACHING.md"
    refused = {"tool": "write", "state": {"status": "error", "input": {"path": "C:/r/docs/x.md"},
                                          "error": "Permission denied: edit"}}
    assert opencode.denied(refused) == "write: C:/r/docs/x.md" and opencode.denied(read) is None
    limit = {"type": "error", "error": {"type": "provider.free-limit", "message": "Free usage limit reached.", "status": 429}}
    assert opencode.free_limit(limit) and opencode.error_kind(limit) == "limit"
    assert opencode.error_kind({"error": {"type": "provider.auth", "message": "Unauthorized", "status": 401}}) == "login"


def test_each_step_is_counted_with_opencodes_own_cost():
    steps = [{"type": "step_finish", "part": {"cost": 0.0123, "tokens": {"input": 100, "output": 10, "reasoning": 5,
                                                                         "cache": {"read": 1000, "write": 50}}}},
             {"type": "step_finish", "part": {"cost": 0.001, "tokens": {"input": 20, "output": 30, "reasoning": 0,
                                                                        "cache": {"read": 1100, "write": 0}}}}]
    m = usage.measure(steps, "opencode")
    assert m["tokens"] == {"in": 120, "out": 45, "cache_read": 2100, "cache_write": 50}
    assert m["usd"] == 0.0133 and m["cost_basis"] == "opencode" and m["turns"] == 2
    free = usage.measure([{"type": "step_finish", "part": {"cost": 0, "tokens": {"input": 1}}}], "opencode")
    assert free["usd"] == 0 and free["measured"]
