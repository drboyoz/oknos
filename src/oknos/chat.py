"""The chat beside the app: the learner talks to their own agent (Claude Code, Codex, Antigravity, GitHub Copilot or
OpenCode) on this computer.

Each message goes with a picture of the screen it was sent from (the exercise and the answer given, the
chapter section and the line picked), so "why is this wrong?" needs no copying. The agent only reads: it may
look at the repository's content to check something, but it never edits a file, runs a command or saves
anything. What it can do in the app it offers as actions at the end of its reply (a quick try, the report
form for the item on screen, a screen to open), and only the learner's tap acts on them.

Conversations are kept in `learner/chats/` (never tracked). With Claude Code each conversation is one Claude
Code session, so the learner can go on with it in a terminal (`claude --resume <id>`); with Antigravity one
Antigravity conversation (`agy -r <id>`); with GitHub Copilot one Copilot session (`copilot --resume=<id>`); with
OpenCode one OpenCode session (`opencode -s <id>`).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import threading
import time
import uuid
from collections.abc import Iterator
from pathlib import Path

from . import db, opencode, paths, scheduling, usage

AGENTS = scheduling.AGENTS   # claude, codex, antigravity, copilot, opencode
NAMES = {"claude": "Claude Code", "codex": "Codex", "antigravity": "Antigravity", "copilot": "GitHub Copilot",
         "opencode": "OpenCode"}
RESUME = {"claude": "claude --resume {id}", "antigravity": "agy -r {id}",   # go on in a terminal
          "copilot": "copilot --resume={id}", "opencode": "opencode -s {id}"}
DEFAULT_MODEL = "sonnet"     # Claude Code's model for the chat: quick enough to talk to
TURN_TIMEOUT_S = 180
MAX_THREADS = 40
HISTORY_TURNS = 12           # what Codex (no sessions here) is given of the conversation
REASONS = ("wrong", "confusing", "audio", "other")
SCREENS = ("home", "book", "lesson", "stage", "practise", "words", "verbs", "podcast", "exam", "writing", "progress",
           "coach")
ACTION = re.compile(r"<<\s*oknos\s+(\{.*?\})\s*>>", re.S)
THREAD_ID = re.compile(r"^[a-f0-9]{12}$")
# The agent may read the repository; it may never change anything or read the learner's keys.
CLAUDE_ALLOWED = ["Read", "Glob", "Grep"]
CLAUDE_DENIED = ["Bash", "Write", "Edit", "MultiEdit", "NotebookEdit", "WebFetch", "WebSearch", "Task",
                 "Read(./learner/secrets.env)", "Read(learner/secrets.env)"]

_running: dict[str, subprocess.Popen] = {}
_stopped: set[str] = set()
_turns = threading.BoundedSemaphore(2)

TEXT = {
    "tr": {
        "none": "Bu bilgisayarda Claude Code, Codex, Antigravity, GitHub Copilot ya da OpenCode bulunamadı.",
        "busy": "Ajan başka bir mesajı yanıtlıyor. Biraz sonra tekrar gönder.",
        "timeout": "Ajan zamanında yanıt vermedi. Mesajını tekrar gönderebilirsin.",
        "failed": "{agent} yanıt veremedi. Oturumunun açık olduğunu kontrol edip tekrar dene.",
        "login": "{agent} oturumunun yenilenmesi gerekiyor: bir terminalde `{cmd}` yazıp giriş yap.",
        "limit": "{agent} kullanım sınırına ulaştı. Daha sonra tekrar dene.",
        "stopped": "Durduruldu.",
    },
    "en": {
        "none": "None of Claude Code, Codex, Antigravity, GitHub Copilot or OpenCode was found on this computer.",
        "busy": "The agent is answering another message. Send it again in a moment.",
        "timeout": "The agent took too long. You can send your message again.",
        "failed": "{agent} could not answer. Check that it is signed in and try again.",
        "login": "{agent} needs you to sign in again: type `{cmd}` in a terminal.",
        "limit": "{agent} has reached its usage limit. Try again later.",
        "stopped": "Stopped.",
    },
}


def _t(lang: str, key: str, **kw) -> str:
    return TEXT.get(lang, TEXT["en"])[key].format(**kw)


# ---------- which agent ----------

def find(agent: str) -> str | None:
    return scheduling.find_agent(agent)


def pick(profile: dict) -> tuple[str | None, list[str] | None]:
    """The agent to talk to and the start of its command line: the profile's choice, else the first found.
    OKNOS_CHAT_CMD (a JSON list) stands in for Claude Code in the tests."""
    override = paths.env("CHAT_CMD")
    if override:
        return "claude", json.loads(override)
    wanted = (profile.get("chat") or {}).get("agent")
    order = [wanted] if wanted in AGENTS else []
    order += [a for a in AGENTS if a not in order]
    for agent in order:
        exe = find(agent)
        if exe:
            return agent, [exe]
    return None, None


def status(profile: dict) -> dict:
    if paths.DEMO:
        return {"available": False, "demo": True}
    agent, _ = pick(profile)
    return {"available": agent is not None, "agent": agent, "name": NAMES.get(agent or "", None)}


# ---------- conversations ----------

def chats_dir() -> Path:
    return paths.learner_dir() / "chats"


def _path(thread_id: str) -> Path:
    if not THREAD_ID.match(thread_id or ""):
        raise KeyError(thread_id)
    return chats_dir() / f"{thread_id}.json"


def load(thread_id: str) -> dict:
    for attempt in range(5):
        try:
            return json.loads(_path(thread_id).read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            raise KeyError(thread_id) from None
        except PermissionError:  # Windows, while a save replaces the file (the voice chat saves line by line)
            time.sleep(0.05 * (attempt + 1))
    raise KeyError(thread_id)


def save(thread: dict) -> None:
    chats_dir().mkdir(parents=True, exist_ok=True)
    thread["updated"] = db.now()
    tmp = _path(thread["id"]).with_suffix(".tmp")
    tmp.write_text(json.dumps(thread, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(_path(thread["id"]))
    olds = sorted(chats_dir().glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)[MAX_THREADS:]
    for old in olds:
        old.unlink(missing_ok=True)


def threads() -> list[dict]:
    out = []
    for p in chats_dir().glob("*.json") if chats_dir().is_dir() else []:
        try:
            t = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        out.append({"id": t["id"], "title": t.get("title") or "", "updated": t.get("updated"),
                    "agent": t.get("agent"), "messages": len(t.get("messages", [])),
                    "session": t.get("session") if t.get("agent") in RESUME and t.get("started", True) else None,
                    "resume": RESUME[t["agent"]].format(id=t["session"])
                    if t.get("agent") in RESUME and t.get("session") and t.get("started", True) else None})
    return sorted(out, key=lambda t: t["updated"] or "", reverse=True)


def delete(thread_id: str) -> None:
    _path(thread_id).unlink(missing_ok=True)


def new_thread(agent: str) -> dict:
    return {"id": uuid.uuid4().hex[:12], "agent": agent, "session": str(uuid.uuid4()), "started": False,
            "created": db.now(), "updated": db.now(), "title": "", "messages": []}


# ---------- what the learner is looking at ----------

def _clip(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit] + " …"


def describe(context: dict, catalog, conn, lang: str) -> str:
    """The screen the message was sent from, as plain text for the agent: what the client saw, plus the full
    item or chapter section from the catalog (so the agent sees the real content, not just the label)."""
    ctx = context or {}
    lines = [f"screen: {_clip(str(ctx.get('label') or ctx.get('screen') or 'unknown'), 200)}"]
    key = ctx.get("item_key")
    if isinstance(key, str) and key in catalog.items:
        pack, item = catalog.items[key]
        data = item.model_dump(mode="json", exclude_none=True)
        lines.append(f"item {key} (pack {pack.manifest.id}): {_clip(json.dumps(data, ensure_ascii=False), 5000)}")
    ans = ctx.get("answer")
    if isinstance(ans, dict):
        given = _clip(json.dumps(ans.get("given"), ensure_ascii=False), 400)
        lines.append(f"the learner answered: {given}; correct: {ans.get('correct')}; "
                     f"the expected answer: {_clip(json.dumps(ans.get('expected'), ensure_ascii=False), 400)}")
    elif key:
        lines.append("the learner has not answered this card yet")
    stage, section = ctx.get("stage"), ctx.get("section")
    if isinstance(stage, str):
        from . import curriculum
        cur = curriculum.active(catalog)
        ch = catalog.chapter(cur.id, stage) if cur else None
        if ch is not None:
            lines.append(f"chapter: {ch.title.model_dump().get(lang) or ch.title.en} (stage {stage}, {ch.level})")
            if isinstance(section, int) and 0 <= section < len(ch.sections):
                sec = ch.sections[section].model_dump(mode="json", exclude_none=True)
                lines.append(f"section {section} in view: {_clip(json.dumps(sec, ensure_ascii=False), 6000)}")
    line = ctx.get("line")
    if isinstance(line, dict) and line.get("el"):
        lines.append(f"the line the learner picked: {_clip(str(line.get('who') or ''), 40)}: "
                     f"{_clip(str(line['el']), 400)} ({_clip(str(line.get('tr') or ''), 400)})")
    sel = ctx.get("selection")
    if isinstance(sel, str) and sel.strip():
        lines.append(f"text the learner selected: {_clip(sel.strip(), 400)}")
    extra = ctx.get("text")
    if isinstance(extra, str) and extra.strip():
        lines.append(f"also on screen: {_clip(extra.strip(), 1500)}")
    return "\n".join(lines)


def inbox_note() -> str:
    """The files the learner brought, and where their extracted text is (cheaper to read than a picture)."""
    from . import extract
    home = paths.learner_dir()
    lines = []
    for f in extract.inbox_files()[:12]:
        meta = extract.cached(f)
        if meta:
            look = f"; look at {', '.join(meta['needs_vision'])} yourself" if meta["needs_vision"] else ""
            lines.append(f"- {f.as_posix()}: its text is in {(home / meta['text_file']).as_posix()} ({meta['kind']}, "
                         f"{', '.join(meta['method']) or 'not read'}{look})")
        else:
            lines.append(f"- {f.as_posix()} (no extracted text yet)")
    if not lines:
        return ""
    return ("\nFiles the learner brought (photos, letters, PDFs) are in the inbox. Read the extracted text rather "
            "than the file itself when there is one: it costs far less. To turn them into exercises, offer the capture run.\n"
            + "\n".join(lines) + "\n")


def system_prompt(agent: str, profile: dict, lesson: str | None, lang: str) -> str:
    language = "Turkish" if lang == "tr" else "English"
    inbox = inbox_note()
    return f"""You are the chat beside Oknos, a Greek-learning app: the learner's study companion, running as {NAMES[agent]} on their own computer, in the Oknos repository.
Reply in {language} (the app's language) unless the learner writes in another language. Every Greek sentence you give gets its translation.
The learner's level: {profile.get('level') or 'A1'}. Their current lesson: {lesson or 'unknown'}.
Each message begins with SCREEN: what the learner was looking at when they sent it (the exercise and the answer they gave, the chapter section, the line they picked). Words like "this", "bu", "burada", "neden yanlış" refer to it. Earlier screens are history; use them only when the learner points back.
Be a patient tutor: short paragraphs, the one point that matters first, then an example. Before the learner has answered an exercise, give a hint, not the answer, unless they ask for it.
You may read the repository's files (content/, docs/) to check something, but never edit a file, run a command, or read learner/secrets.env.{inbox} You cannot save, report, mark or navigate yourself: offer it as an action below and say the learner can press it. Never say you have done it.
If the content on screen is wrong (a wrong answer key, a bad translation, a bad voice or picture), say so plainly and offer the report action.
Actions: at the very end of a reply you may add up to three lines, each exactly <<oknos {{json}}>>, with nothing after them:
<<oknos {{"do":"practice","instruction":"…","sentence":"Greek with ___","options":["…","…"],"answer":"…","explanation":"…"}}>>  a quick try inside the chat (2 to 4 Greek options, one exact answer). It is not graded and changes nothing in their record.
<<oknos {{"do":"report","reason":"wrong|confusing|audio|other","note":"…"}}>>  opens the report form for the item or section on screen, filled in with your note (one or two sentences in the learner's language). Only the learner's Send makes a report.
<<oknos {{"do":"open","screen":"lesson|stage|book|practise|words|verbs|podcast|exam|writing|progress|coach|home","arg":"a stage id, or null"}}>>  a button to another screen of the app ("coach" lists everything the coach can do).
<<oknos {{"do":"run","action":"checkin|mark|prep|capture|plan|mock|dates|podcast|tutor-save","input":"… or null"}}>>  a card offering a run of the learner's coach, which writes files (exercises, feedback, a plan, a mock exam, an episode script); the learner sees what it costs and starts it with a tap. Offer one when they ask for something only a run can do ("make exercises from this letter", "mark my writing", "a mock exam", "a plan"), at most one per reply. After a tutoring conversation with several Greek exchanges, offer tutor-save so the new words come back as review items. input: for capture, what the learner described; for podcast, a stage id; otherwise null.
<<oknos {{"do":"ask","text":"…"}}>>  a short follow-up the learner might tap, in their language (up to three).
Write plain text with **bold** and short lists only: no headings, no tables, no code blocks."""


def lesson_title(conn, catalog, lang: str) -> str | None:
    from . import curriculum
    try:
        s = curriculum.summary(conn, catalog)
    except Exception:  # noqa: BLE001 - the chat must not fail on progress
        return None
    if not s:
        return None
    cur = s["current"]
    title = cur.get("title") or {}
    return f"{title.get(lang) or title.get('en') or cur.get('id')} ({cur.get('id')})"


# ---------- the reply's actions ----------

def _text(v, limit: int) -> str | None:
    return v.strip()[:limit] if isinstance(v, str) and v.strip() else None


def _action(raw: dict, screens: tuple[str, ...] = SCREENS) -> dict | None:
    kind = raw.get("do")
    if kind == "practice":
        options = raw.get("options")
        if not isinstance(options, list) or not 2 <= len(options) <= 4:
            return None
        opts = [_text(o, 120) for o in options]
        answer = _text(raw.get("answer"), 120)
        sentence = _text(raw.get("sentence"), 400)
        if None in opts or len(set(opts)) != len(opts) or answer not in opts or not sentence:
            return None
        return {"do": "practice", "sentence": sentence, "options": opts, "answer": answer,
                "instruction": _text(raw.get("instruction"), 200) or "", "explanation": _text(raw.get("explanation"), 700) or ""}
    if kind == "report":
        reason = raw.get("reason") if raw.get("reason") in REASONS else "other"
        return {"do": "report", "reason": reason, "note": _text(raw.get("note"), 500) or ""}
    if kind == "open":
        screen = raw.get("screen")
        arg = _text(raw.get("arg"), 60)
        if screen not in screens or (arg and not re.fullmatch(r"[\w.:-]+", arg)):
            return None
        return {"do": "open", "screen": screen, "arg": arg}
    if kind == "ask":
        text = _text(raw.get("text"), 120)
        return {"do": "ask", "text": text} if text else None
    if kind == "run":
        from . import actions
        aid = raw.get("action")
        if aid not in actions.ACTIONS or not actions.ACTIONS[aid].chat:
            return None
        return {"do": "run", "action": aid, "input": _text(raw.get("input"), 1000)}
    return None


def split_actions(text: str, screens: tuple[str, ...] = SCREENS) -> tuple[str, list[dict]]:
    """The reply without its action lines, and the actions that are valid."""
    actions = []
    for m in ACTION.finditer(text):
        try:
            raw = json.loads(m.group(1))
        except json.JSONDecodeError:
            continue
        a = _action(raw, screens) if isinstance(raw, dict) else None
        if a and len(actions) < 6:
            actions.append(a)
    clean = ACTION.sub("", text).strip()
    return clean, actions


# ---------- one turn ----------

def _event(kind: str, **kw) -> bytes:
    return (json.dumps({"type": kind, **kw}, ensure_ascii=False) + "\n").encode("utf-8")


def _tool_label(block: dict) -> str | None:
    inp = block.get("input") or {}
    target = inp.get("file_path") or inp.get("pattern") or inp.get("path") or ""
    if not target:
        return block.get("name")
    return f"{block.get('name')}: {Path(str(target)).name if block.get('name') == 'Read' else _clip(str(target), 60)}"


def _error_kind(text: str) -> str:
    low = text.lower()
    if any(w in low for w in ("401", "unauthorized", "not logged", "login", "invalid api key", "authentication")):
        return "login"
    if any(w in low for w in ("rate limit", "rate_limit", "usage limit", "quota")):
        return "limit"
    return "failed"


def _popen(cmd: list[str], cwd: Path) -> subprocess.Popen:
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", OKNOS_CHAT="1")
    return subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)


def _watchdog(proc: subprocess.Popen, seconds: int) -> threading.Timer:
    timer = threading.Timer(seconds, lambda: proc.poll() is None and proc.kill())
    timer.daemon = True
    timer.start()
    return timer


def _claude(base: list[str], thread: dict, system: str, prompt: str, model: str, lang: str) -> Iterator[bytes | dict]:
    """Run one Claude Code turn; yield stream events, and finally {"final": text} or {"error": text}."""
    session = ["--resume", thread["session"]] if thread.get("started") else ["--session-id", thread["session"]]
    cmd = [*base, "-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages",
           # A full model name: Claude Code's aliases still mean the older models (sonnet = Sonnet 5); the alias
           # stays as the fallback, as for runs (scheduling.MODEL_IDS).
           "--model", scheduling.MODEL_IDS.get(model, model),
           *(["--fallback-model", model] if model in scheduling.MODEL_IDS else []),
           "--strict-mcp-config", "--append-system-prompt", system,
           "--allowedTools", *CLAUDE_ALLOWED, "--disallowedTools", *CLAUDE_DENIED, *session]
    proc = _popen(cmd, paths.REPO_ROOT)
    _running[thread["id"]] = proc
    timer = _watchdog(proc, TURN_TIMEOUT_S)
    final, failure, started, spent = None, None, time.monotonic(), []
    try:
        proc.stdin.write(prompt.encode("utf-8"))
        proc.stdin.close()
        for raw in proc.stdout:
            try:
                ev = json.loads(raw.decode("utf-8", "replace"))
            except json.JSONDecodeError:
                continue
            kind = ev.get("type")
            if kind == "stream_event":
                inner = ev.get("event") or {}
                if inner.get("type") == "content_block_delta" and (inner.get("delta") or {}).get("type") == "text_delta":
                    yield _event("text", text=inner["delta"]["text"])
            elif kind == "assistant":
                for block in (ev.get("message") or {}).get("content") or []:
                    if block.get("type") == "tool_use":
                        yield _event("tool", text=_tool_label(block))
            elif kind == "result":
                spent.append(ev)
                if ev.get("is_error") or ev.get("subtype") != "success":
                    failure = str(ev.get("result") or ev.get("subtype") or "")
                else:
                    final = ev.get("result") or ""
        proc.wait(timeout=10)
    finally:
        timer.cancel()
        _running.pop(thread["id"], None)
        if proc.poll() is None:
            proc.kill()
    yield {"spent": usage.measure(spent, "claude")}
    err = (proc.stderr.read() or b"").decode("utf-8", "replace")
    if thread["id"] in _stopped:
        _stopped.discard(thread["id"])
        yield {"stopped": True}
        return
    if final is not None:
        yield {"final": final}
        return
    if proc.returncode in (-9, 1) and time.monotonic() - started >= TURN_TIMEOUT_S - 1:
        yield {"error": _t(lang, "timeout")}
        return
    detail = (failure or "") + "\n" + err
    if "no conversation found" in detail.lower():
        yield {"lost": True}
        return
    yield {"error": _t(lang, _error_kind(detail), agent=NAMES["claude"], cmd="claude")}


# Codex answers from what it is given: no shell, no plugins or hooks, no web, no project files read in.
CODEX_FLAGS = ["-a", "never", "exec", "--ephemeral", "--ignore-user-config", "--ignore-rules", "--skip-git-repo-check",
               "--sandbox", "read-only", "--disable", "shell_tool", "--disable", "unified_exec", "--disable", "plugins",
               "--disable", "hooks", "--enable", "skip_host_skill_discovery", "-c", "project_doc_max_bytes=0",
               "-c", 'web_search="disabled"', "-c", 'model_reasoning_effort="low"']


def _codex(base: list[str], thread: dict, system: str, prompt: str, lang: str) -> Iterator[bytes | dict]:
    """One Codex turn. Codex keeps no session here, so the recent conversation goes with the prompt;
    it has no tools, so it answers from what it is given."""
    past = [f"{m['role'].upper()}: {m['text']}" for m in thread["messages"][-HISTORY_TURNS:]]
    full = system + "\n\nCONVERSATION SO FAR:\n" + ("\n\n".join(past) or "(none)") + "\n\n" + prompt
    with tempfile.TemporaryDirectory(prefix="oknos-chat-") as folder:
        out = Path(folder) / "reply.txt"
        proc = _popen([*base, *CODEX_FLAGS, "--json", "-o", str(out), "-"], Path(folder))
        _running[thread["id"]] = proc
        timer = _watchdog(proc, TURN_TIMEOUT_S)
        try:
            events, err = proc.communicate(full.encode("utf-8"))
        finally:
            timer.cancel()
            _running.pop(thread["id"], None)
        yield {"spent": usage.measure(_json_lines(events), "codex")}
        if thread["id"] in _stopped:
            _stopped.discard(thread["id"])
            yield {"stopped": True}
            return
        if proc.returncode == 0 and out.is_file():
            yield {"final": out.read_text(encoding="utf-8")}
            return
        yield {"error": _t(lang, _error_kind(err.decode("utf-8", "replace")), agent=NAMES["codex"], cmd="codex login")}


# Antigravity only reads: every write, command, MCP tool and web page is refused by its deny rules (they hold in
# every mode; checked 2026-12-02), and so is the learner's keys file. Its `search_web` tool has no rule to turn it
# off. It runs outside the repository, so the maintainer's AGENTS.md is not read into every turn (it would spend
# the weekly quota); it can still read the repository's files by their full path.
AGY_CHAT_EFFORT = "low"


def agy_chat_settings() -> dict:
    secrets = (paths.learner_dir().resolve() / "secrets.env").as_posix()
    return {"permissions": {"deny": [f"read_file({secrets})", "write_file(*)", "command(*)", "mcp(*)",
                                     "read_url(*)", "execute_url(*)"]}}


def _agy_folder() -> Path:
    folder = Path(tempfile.gettempdir()) / "oknos-chat-antigravity"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _agy_tool(step: dict) -> str | None:
    params = (step.get("tool_info") or {}).get("parameters") or {}
    target = params.get("Path") or params.get("AbsolutePath") or params.get("Query") or params.get("SearchPath") or ""
    name = step.get("tool_name") or ""
    if not target:
        return name or None
    return f"{name}: {Path(str(target)).name if 'file' in name else _clip(str(target), 60)}"


def _antigravity(base: list[str], thread: dict, system: str, prompt: str, lang: str) -> Iterator[bytes | dict]:
    """One Antigravity turn (`agy -p … --output-format stream-json`). The first turn carries the rules; later turns
    resume the same Antigravity conversation (`--conversation`), which keeps them."""
    started = bool(thread.get("started"))
    text = prompt if started else f"{system}\n\nREPO: {paths.REPO_ROOT.as_posix()} (read its content/ and docs/ by full path)\n\n{prompt}"
    cmd = [*base, "-p", text, "--output-format", "stream-json", "--effort", AGY_CHAT_EFFORT,
           "--settings", json.dumps(agy_chat_settings(), ensure_ascii=False)]
    if started:
        cmd += ["--conversation", thread["session"]]
    env = scheduling.agy_env(dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", OKNOS_CHAT="1"))
    proc = subprocess.Popen(cmd, cwd=_agy_folder(), env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
    _running[thread["id"]] = proc
    timer = _watchdog(proc, TURN_TIMEOUT_S)
    final, failure, t0, spent = None, None, time.monotonic(), []
    try:
        for raw in proc.stdout:
            try:
                ev = json.loads(raw.decode("utf-8", "replace"))
            except json.JSONDecodeError:
                continue
            kind = ev.get("event")
            if kind == "init" and ev.get("conversation_id") and not started:
                thread["session"] = str(ev["conversation_id"])
            elif kind == "step_update":
                step = ev.get("step_update") or {}
                if step.get("step_type") == "agent_response" and step.get("text_delta"):
                    yield _event("text", text=step["text_delta"])
                elif step.get("step_type") == "tool" and step.get("state") == "ACTIVE":
                    label = _agy_tool(step)
                    if label:
                        yield _event("tool", text=label)
            elif kind == "result":
                spent.append(ev)
                res = ev.get("result") or {}
                if res.get("status") == "SUCCESS":
                    final = res.get("response") or ""
                else:
                    failure = str(res.get("error") or res.get("status") or "")
        proc.wait(timeout=10)
    finally:
        timer.cancel()
        _running.pop(thread["id"], None)
        if proc.poll() is None:
            proc.kill()
    yield {"spent": usage.measure(spent, "antigravity")}
    err = (proc.stderr.read() or b"").decode("utf-8", "replace")
    if thread["id"] in _stopped:
        _stopped.discard(thread["id"])
        yield {"stopped": True}
        return
    if final is not None:
        yield {"final": final}
        return
    if time.monotonic() - t0 >= TURN_TIMEOUT_S - 1:
        yield {"error": _t(lang, "timeout")}
        return
    detail = (failure or "") + "\n" + err
    if "not found" in detail.lower() and "conversation" in detail.lower():
        yield {"lost": True}
        return
    yield {"error": _t(lang, _error_kind(detail), agent=NAMES["antigravity"], cmd="agy")}


CHAT_CREDITS = 30   # the most one Copilot chat turn may spend (AI credits; Copilot refuses a cap under 30)


def copilot_chat_flags() -> list[str]:
    """GitHub Copilot only reads in the chat: deny rules (which win over every allow) refuse every write, command,
    memory and web page, and the learner's keys file; in -p mode anything else that would ask is refused too. It
    runs from the repository (its file access stops at the working folder) without AGENTS.md read in, which would
    spend credits on every turn."""
    secrets = paths.learner_dir().resolve() / "secrets.env"
    return ["--output-format", "json", "--no-ask-user", "--no-auto-update", "--disable-builtin-mcps",
            "--no-custom-instructions", "--disallow-temp-dir", "--max-ai-credits", str(CHAT_CREDITS),
            "--deny-tool", "write", "--deny-tool", "shell", "--deny-tool", "memory", "--deny-tool", "url",
            "--deny-tool", f"read({secrets})"]


def _copilot(base: list[str], thread: dict, system: str, prompt: str, lang: str) -> Iterator[bytes | dict]:
    """One GitHub Copilot turn (`copilot -p … --output-format json`). The thread's id is the Copilot session's
    (`--session-id` on the first turn, `--resume` after), so the learner can go on in a terminal. The first turn
    carries the rules."""
    started = bool(thread.get("started"))
    text = prompt if started else f"{system}\n\n{prompt}"
    session = ["--resume", thread["session"]] if started else ["--session-id", thread["session"]]
    used = chats_dir() / f".{thread['id']}.usage.json"   # what the turn spent (AI credits), read and removed after
    used.unlink(missing_ok=True)
    proc = _popen([*base, "-p", text, *copilot_chat_flags(), *session, "--usage-output-file", str(used)], paths.REPO_ROOT)
    proc.stdin.close()
    _running[thread["id"]] = proc
    timer = _watchdog(proc, TURN_TIMEOUT_S)
    final, reply, failure, code, t0, spent = None, None, None, None, time.monotonic(), []
    try:
        for raw in proc.stdout:
            try:
                ev = json.loads(raw.decode("utf-8", "replace"))
            except json.JSONDecodeError:
                continue
            kind, data = ev.get("type"), ev.get("data") or {}
            if kind == "assistant.message_delta" and data.get("deltaContent"):
                yield _event("text", text=data["deltaContent"])
            elif kind == "tool.execution_start":
                label = scheduling.copilot_label(data)
                if label:
                    yield _event("tool", text=label)
            elif kind == "assistant.message" and str(data.get("content") or "").strip():
                reply = data["content"]
            elif kind == "session.error":
                failure = str(data.get("message") or "")
            elif kind == "result":
                code = ev.get("exitCode")
                if code in (0, None) and reply is not None:
                    final = reply
            if kind in ("session.start", "session.model_change", "assistant.usage"):
                spent.append(ev)
        proc.wait(timeout=10)
    finally:
        timer.cancel()
        _running.pop(thread["id"], None)
        if proc.poll() is None:
            proc.kill()
    yield {"spent": usage.measure(spent, "copilot") | {"credits": scheduling.copilot_credits([used])}}
    err = (proc.stderr.read() or b"").decode("utf-8", "replace")
    if thread["id"] in _stopped:
        _stopped.discard(thread["id"])
        yield {"stopped": True}
        return
    if final is not None:
        yield {"final": final}
        return
    if time.monotonic() - t0 >= TURN_TIMEOUT_S - 1:
        yield {"error": _t(lang, "timeout")}
        return
    detail = (failure or "") + "\n" + err
    if started and "session" in detail.lower() and any(w in detail.lower() for w in ("not found", "no session")):
        yield {"lost": True}
        return
    yield {"error": _t(lang, _error_kind(detail), agent=NAMES["copilot"], cmd="copilot login")}


def _opencode(base: list[str], thread: dict, system: str, prompt: str, lang: str, model: str) -> Iterator[bytes | dict]:
    """One OpenCode turn (`opencode run --standalone --format json`, the message on stdin). It only reads (its rules
    in OPENCODE_CONFIG_CONTENT, src/oknos/opencode.py) and runs from the repository without AGENTS.md read in. The
    thread keeps OpenCode's session id, so the learner can go on in a terminal (`opencode -s <id>`). The first turn
    carries the rules. A free model at its limit hands the turn once to the next free model."""
    started = bool(thread.get("started"))
    text = prompt if started else f"{system}\n\n{prompt}"
    env = opencode.config_env(opencode.chat_config(), dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
                                                           OKNOS_CHAT="1"), project=False)
    t0, spent, failure, final, used = time.monotonic(), [], None, None, model
    for attempt_model in [model, opencode.fallback(model)]:
        if not attempt_model:
            break
        used = attempt_model
        session = ["--session", thread["session"]] if started else []
        cmd = [*base, *opencode.BASE_FLAGS, "-m", attempt_model, *session]
        proc = subprocess.Popen(cmd, cwd=paths.REPO_ROOT, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        _running[thread["id"]] = proc
        timer = _watchdog(proc, TURN_TIMEOUT_S)
        texts, failure, limited = [], None, False
        try:
            proc.stdin.write(text.encode("utf-8"))
            proc.stdin.close()
            for raw in proc.stdout:
                try:
                    ev = json.loads(raw.decode("utf-8", "replace"))
                except json.JSONDecodeError:
                    continue
                kind, part = ev.get("type"), ev.get("part") or {}
                if ev.get("sessionID") and not started:
                    thread["session"] = str(ev["sessionID"])   # a new session (a second attempt makes its own)
                if kind == "text" and str(part.get("text") or "").strip():
                    yield _event("text", text=("\n\n" if texts else "") + part["text"])
                    texts.append(part["text"])
                elif kind == "tool_use":
                    texts = []   # what it said before looking something up was thinking aloud
                    label = opencode.label(part)
                    if label:
                        yield _event("tool", text=label)
                elif kind == "step_finish":
                    spent.append(ev)
                elif kind == "error":
                    limited = opencode.free_limit(ev)
                    failure = opencode.error_kind(ev)
            proc.wait(timeout=10)
        finally:
            timer.cancel()
            _running.pop(thread["id"], None)
            if proc.poll() is None:
                proc.kill()
        if thread["id"] in _stopped:
            break
        if failure is None and proc.returncode == 0 and texts:
            final = "\n\n".join(texts)
            if attempt_model != model:
                final += "\n\n" + (f"({attempt_model} yanıtladı: {model} şu an kullanım sınırında.)" if lang == "tr"
                                   else f"({attempt_model} answered: {model} is at its usage limit now.)")
            break
        if not limited:
            break
    measured = usage.measure(spent, "opencode") | {"model": used}
    if opencode.free(used) and measured.get("measured"):
        measured["cost_basis"] = "free"
    yield {"spent": measured}
    if thread["id"] in _stopped:
        _stopped.discard(thread["id"])
        yield {"stopped": True}
        return
    if final is not None:
        yield {"final": final}
        return
    if time.monotonic() - t0 >= TURN_TIMEOUT_S - 1:
        yield {"error": _t(lang, "timeout")}
        return
    yield {"error": _t(lang, failure or "failed", agent=NAMES["opencode"], cmd="opencode auth login")}


def turn(thread: dict, message: str, context: dict, *, catalog, profile: dict, lang: str) -> Iterator[bytes]:
    """Stream one turn as NDJSON events: start, text (deltas), tool, then done or error. The thread is saved
    with the learner's message and the reply."""
    agent, base = pick(profile)
    if agent is None:
        yield _event("error", text=_t(lang, "none"))
        return
    if not _turns.acquire(blocking=False):
        yield _event("error", text=_t(lang, "busy"))
        return
    try:
        if thread.get("agent") != agent:   # the learner changed agents: a fresh session, the same conversation
            thread["agent"], thread["session"], thread["started"] = agent, str(uuid.uuid4()), False
        conn = db.open_db()
        try:
            screen = describe(context, catalog, conn, lang)
            lesson = lesson_title(conn, catalog, lang)
        finally:
            conn.close()
        system = system_prompt(agent, profile, lesson, lang)
        prompt = f"SCREEN\n{screen}\n\nLEARNER\n{message}"
        label = _clip(str((context or {}).get("label") or ""), 120)
        if not thread["title"]:
            thread["title"] = _clip(message.strip().splitlines()[0], 70)
        yield _event("start", thread=thread["id"], agent=NAMES[agent], title=thread["title"])
        model = (opencode.model_for(profile) if agent == "opencode"
                 else str((profile.get("chat") or {}).get("model") or DEFAULT_MODEL))
        result, spent, t_start = None, [], time.monotonic()
        for attempt in range(2):
            run = (_claude(base, thread, system, prompt, model, lang) if agent == "claude"
                   else _antigravity(base, thread, system, prompt, lang) if agent == "antigravity"
                   else _copilot(base, thread, system, prompt, lang) if agent == "copilot"
                   else _opencode(base, thread, system, prompt, lang, model) if agent == "opencode"
                   else _codex(base, thread, system, prompt, lang))
            for ev in run:
                if isinstance(ev, bytes):
                    yield ev
                elif "spent" in ev:
                    spent.append(ev["spent"])
                else:
                    result = ev
            if result and result.get("lost") and attempt == 0:
                # The agent no longer has the session (cleaned up): start a new one with the conversation so far.
                past = "\n\n".join(f"{m['role'].upper()}: {m['text']}" for m in thread["messages"][-HISTORY_TURNS:])
                prompt = f"CONVERSATION SO FAR\n{past}\n\n{prompt}"
                thread["session"], thread["started"] = str(uuid.uuid4()), False
                continue
            break
        _count(agent, model, spent, ok=bool(result and "final" in result), seconds=time.monotonic() - t_start)
        if not result or "final" not in result:
            if result and result.get("stopped"):
                yield _event("stopped", text=_t(lang, "stopped"))
            else:
                yield _event("error", text=(result or {}).get("error") or _t(lang, "failed", agent=NAMES[agent], cmd=agent))
            return
        reply, actions = split_actions(result["final"])
        for a in actions:  # the conversation to save is this one; an input never comes from the agent for it
            if a["do"] == "run" and a["action"] == "tutor-save":
                a["input"] = thread["id"]
        thread["started"] = True
        thread["messages"].append({"role": "user", "text": message, "context": label, "ts": db.now()})
        ctx = context or {}
        target = ({"item_key": ctx["item_key"]} if ctx.get("item_key") in catalog.items
                  else {"stage": ctx["stage"], "section": ctx["section"]}
                  if isinstance(ctx.get("stage"), str) and isinstance(ctx.get("section"), int) else None)
        thread["messages"].append({"role": "assistant", "text": reply, "actions": actions, "ts": db.now(),
                                   "agent": NAMES[agent], "target": target})
        save(thread)
        yield _event("done", text=reply, actions=actions, thread=thread["id"])
    finally:
        _turns.release()


def _json_lines(raw: bytes | None) -> list[dict]:
    out = []
    for line in (raw or b"").decode("utf-8", "replace").splitlines():
        if line.startswith("{"):
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def _count(agent: str, model: str, spent: list[dict], *, ok: bool, seconds: float) -> None:
    """One line in learner/usage.jsonl for the turn (both attempts, when the first found its session gone)."""
    if not spent:
        return
    tok = {"in": 0, "out": 0, "cache_read": 0, "cache_write": 0}
    merged: dict = {"tokens": tok, "measured": any(s.get("measured") for s in spent)}
    credits = None
    for s in spent:
        for k in tok:
            tok[k] += int((s.get("tokens") or {}).get(k) or 0)
        if s.get("usd") is not None:   # OpenCode's free models: 0, and said so
            merged["usd"] = round(merged.get("usd", 0) + s["usd"], 4)
            merged["cost_basis"] = s.get("cost_basis") or merged.get("cost_basis")
        if s.get("credits") is not None:
            credits = round((credits or 0) + s["credits"], 2)
        merged["model"] = s.get("model") or merged.get("model")
        merged["turns"] = (merged.get("turns") or 0) + (s.get("turns") or 0) or None
    if agent in ("claude", "opencode") and not merged.get("model"):
        merged["model"] = model
    usage.record("chat", agent, origin="chat", ok=ok, seconds=seconds, measured=merged, credits=credits)


def stop(thread_id: str) -> bool:
    proc = _running.get(thread_id)
    if proc is None or proc.poll() is not None:
        return False
    _stopped.add(thread_id)
    proc.kill()
    return True
