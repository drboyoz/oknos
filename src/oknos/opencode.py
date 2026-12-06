"""OpenCode, the fifth agent: where its program is, its rules for the chat and for a run, its environment, and how
to read what it prints (`opencode run --format json`). docs/design/OPENCODE.md has the probes behind every rule here.

What the probes found (OpenCode 2.4.5, 2026-12-06), in short:
- Its rules are a list of {action, resource, effect}; the last rule that matches wins, and its own defaults allow
  everything, so ours start by denying everything. They are given for one call in OPENCODE_CONFIG_CONTENT, which
  wins over the learner's own and the project's config files.
- Only with --standalone: without it `opencode run` hands the work to the user's shared background server, which
  ignores the call's environment, rules included (a write outside was allowed).
- A path inside the working folder is matched as a relative path ("learner/*"); a path outside it needs an
  external_directory rule too, and is matched as an absolute path.
- grep's resource is the search pattern, not the folder, so grep cannot be kept out of a folder: it is denied.
- The free models of OpenCode's own service (`opencode/…-free`) need no account and cost nothing, but each has an
  unpublished limit (`provider.free-limit`).
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from . import paths

NAME = "OpenCode"
# The models Oknos suggests, best first: free, no account, and kept by no one (OpenCode's docs, 2026-12-06).
# Hy4 flash gave the best Greek of the free models tried; DeepSeek is the one tried when Hy4 is at its limit.
FREE_MODELS = ("opencode/hy4-flash-free", "opencode/deepseek-v4.1-flash-free")
DEFAULT_MODEL = FREE_MODELS[0]
# Every turn and run gets a fresh private server: the shared background one ignores the rules (see above).
BASE_FLAGS = ("run", "--standalone", "--format", "json")


def find() -> str | None:
    """OpenCode's program. The real .exe comes before a .cmd stand-in: through a .cmd a long argument breaks and
    Stop would end only cmd.exe. The desktop app keeps its CLI in its own folder (and puts an `opencode.cmd` shim in
    ~/bin); the npm package keeps the program in a platform package beside its node wrapper."""
    home = Path.home()
    local = Path(os.environ.get("LOCALAPPDATA", home / "AppData" / "Local"))
    roaming = Path(os.environ.get("APPDATA", home / "AppData" / "Roaming"))
    places: list[Path] = []
    if os.name == "nt":
        places.append(local / "Programs" / "ai.opencode.desktop" / "resources" / "opencode-cli.exe")
        places += sorted((roaming / "ai.opencode.desktop" / "cli").glob("*/opencode-cli.exe"), reverse=True)
        places += sorted((roaming / "npm" / "node_modules").glob("opencode-*/**/bin/opencode.exe"))
        places += [home / ".opencode" / "bin" / "opencode.exe"]
    else:
        places += [home / ".opencode" / "bin" / "opencode", Path("/opt/homebrew/bin/opencode"),
                   Path("/usr/local/bin/opencode")]
    for place in places:
        if place.is_file():
            return str(place)
    found = shutil.which("opencode")
    return found


def free(model: str | None) -> bool:
    m = str(model or "")
    return m.startswith("opencode/") and (m.endswith("-free") or m == "opencode/big-pickle")


def model_for(profile: dict | None) -> str:
    """The model the learner chose for OpenCode (Settings → Agents), else the default free one."""
    chosen = ((profile or {}).get("opencode") or {}).get("model")
    return chosen if isinstance(chosen, str) and "/" in chosen else DEFAULT_MODEL


def fallback(model: str) -> str | None:
    """The free model to try once when a free one is at its limit."""
    if not free(model):
        return None
    return next((m for m in FREE_MODELS if m != model), None)


# ---------- the environment ----------

PAID_ENV = ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN", "AWS_BEARER_TOKEN_BEDROCK")


def env(base: dict | None = None) -> dict:
    """OpenCode's environment: no provider's API key (a model billed per token would be one flag away: OpenCode
    takes OPENAI_API_KEY and its kind from the environment), no update check, no Claude Code files read in. A learner
    who wants a paid model signs in inside OpenCode itself (`opencode auth login`), which this leaves alone."""
    out = dict(os.environ if base is None else base)
    for key in list(out):
        if key.upper().endswith("_API_KEY") or key.upper() in PAID_ENV:
            out.pop(key, None)
    out |= {"OPENCODE_DISABLE_AUTOUPDATE": "1", "OPENCODE_DISABLE_CLAUDE_CODE": "1"}
    return out


# ---------- the rules ----------

def _rule(action: str, resource: str, effect: str) -> dict:
    return {"action": action, "resource": resource, "effect": effect}


def _secrets_rules() -> list[dict]:
    secrets = paths.learner_dir().resolve() / "secrets.env"
    rules = [_rule("read", "*secrets.env", "deny"), _rule("read", secrets.as_posix(), "deny")]
    try:
        rules.append(_rule("read", secrets.relative_to(paths.REPO_ROOT.resolve()).as_posix(), "deny"))
    except ValueError:
        pass
    return rules


def chat_config() -> dict:
    """The chat only reads: every action is denied but read and glob (no grep: it cannot be kept out of a folder),
    and the learner's keys file. Runs from the repository's root, so it may read the content to check something."""
    return {"permissions": [_rule("*", "*", "deny"), _rule("read", "*", "allow"), _rule("glob", "*", "allow"),
                            *_secrets_rules()]}


def run_config(online: bool) -> dict:
    """A run reads the repository and writes only under the learner folder and content/private/: no shell (the app
    runs the oknos steps), no grep, no subagents, no MCP; the web only for the skills that read it."""
    root = paths.REPO_ROOT.resolve()
    rules = [_rule("*", "*", "deny"), _rule("read", "*", "allow"), _rule("glob", "*", "allow"),
             _rule("skill", "*", "allow")]
    for place in (paths.learner_dir().resolve(), root / "content" / "private"):
        try:
            rules.append(_rule("edit", place.relative_to(root).as_posix() + "/*", "allow"))
        except ValueError:  # a learner folder outside the repository (OKNOS_LEARNER_DIR): matched by its full path
            rules += [_rule("external_directory", place.as_posix() + "/*", "allow"),
                      _rule("edit", place.as_posix() + "/*", "allow")]
    if online:
        rules += [_rule("webfetch", "*", "allow"), _rule("websearch", "*", "allow")]
    return {"permissions": rules + _secrets_rules()}


def config_env(config: dict, base: dict | None = None, *, project: bool) -> dict:
    """The environment for one call with these rules. project=False leaves AGENTS.md out (the chat: it would be read
    into every turn and spend a free model's allowance)."""
    out = env(base)
    out["OPENCODE_CONFIG_CONTENT"] = json.dumps(config, ensure_ascii=False)
    if not project:
        out["OPENCODE_DISABLE_PROJECT_CONFIG"] = "1"
    return out


# ---------- what it prints ----------

def label(part: dict) -> str | None:
    """What a tool call does, in the words the other agents' labels use ("Read: COACHING.md")."""
    name = str(part.get("tool") or "")
    args = (part.get("state") or {}).get("input") or {}
    if not isinstance(args, dict):
        args = {}
    target = str(args.get("path") or args.get("filePath") or "")
    if name == "read":
        return f"Read: {Path(target).name}".rstrip(": ")
    if name in ("write", "edit", "patch"):
        return f"Write: {Path(target).name}".rstrip(": ")
    if name in ("glob", "grep"):
        return f"Search: {str(args.get('pattern') or '')[:80]}".rstrip(": ")
    if name in ("webfetch", "websearch"):
        return f"Web: {str(args.get('url') or args.get('query') or '')[:80]}".rstrip(": ")
    if name == "skill":
        return f"Skill: {args.get('id') or args.get('name') or ''}".rstrip(": ")
    return name or None


def denied(part: dict) -> str | None:
    """A call the rules refused, as "write: learner/x.json"; None for any other call."""
    state = part.get("state") or {}
    if state.get("status") != "error" or "permission denied" not in str(state.get("error") or "").lower():
        return None
    args = state.get("input") if isinstance(state.get("input"), dict) else {}
    target = args.get("path") or args.get("filePath") or args.get("url") or args.get("pattern") or ""
    return f"{part.get('tool') or 'tool'}: {str(target)[:160]}"


def error_kind(ev: dict) -> str:
    """`limit` for a usage limit (a free model's included), `login` for a sign-in, else `failed`."""
    err = ev.get("error") or {}
    text = f"{err.get('type') or ''} {err.get('message') or ''} {err.get('status') or ''}".lower()
    if "limit" in text or "429" in text or "quota" in text:
        return "limit"
    if any(w in text for w in ("401", "unauthorized", "auth", "api key")):
        return "login"
    return "failed"


def free_limit(ev: dict) -> bool:
    return str((ev.get("error") or {}).get("type") or "") == "provider.free-limit"
