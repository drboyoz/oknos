"""The voice chat beside the app: a spoken conversation with a Greek tutor, on the learner's own Codex sign-in.

Codex's app server (`codex app-server`, the machinery behind Codex's own voice mode) can run a realtime voice
session on a thread. The browser sends the microphone here as 24 kHz PCM16 (`hear`), the server passes it on to
Codex (`thread/realtime/appendAudio`), and the tutor's voice comes back the same way and goes to the browser on
the event stream. Codex also sends the transcript of both sides, which is saved as an ordinary chat thread
(`"mode": "voice"`, learner/chats/), so it shows in the chat's history and "Save the words" (the tutor-save run)
can turn it into review items. No audio is kept.

Codex's WebRTC transport (the browser talking to OpenAI directly) is refused on a ChatGPT sign-in with
codex-cli 0.171 ("AVAS requires OpenAI-Alpha: quicksilver=v2", 2026-12-02), so the audio goes through Codex's
own connection instead.

The realtime methods are marked EXPERIMENTAL in Codex and are not in its documentation: a Codex update may
change them, and then the voice chat says so and the text chat goes on. It is off until the learner says yes
(`voice_chat.enabled`, Settings → Agents), because their voice goes to OpenAI. It uses the Codex plan's budget
(OpenAI: "Voice … uses your existing Codex usage budget at $0.05 per minute"), so each session records Codex's
usage meter before and after it.

Checked on 2026-12-02 with codex-cli 0.171.0-alpha on a ChatGPT Plus sign-in: a session heard a Greek clip
exactly and answered in Greek with a Turkish gloss.
"""
from __future__ import annotations

import base64
import json
import os
import queue
import subprocess
import threading
import time
from collections.abc import Iterator
from datetime import datetime, timedelta
from pathlib import Path

from . import chat, db, paths, scheduling

# The voices of Codex's realtime "v2" (`thread/realtime/listVoices`, 2026-12-02), the version its websocket
# transport runs on a ChatGPT sign-in. A name of another version is refused ("not supported for v2"), so the
# start asks for the list again, leaves out a voice Codex no longer has, and if Codex still refuses the voice,
# starts once more with Codex's own.
VOICES = ("marin", "cedar", "alloy", "ash", "ballad", "coral", "echo", "sage", "shimmer", "verse")
DEFAULT_VOICE = "marin"
REPLY_TIMEOUT_S = 30
SAMPLE_RATE = 24000         # what the browser sends: mono PCM16
MAX_MINUTES = 30
USD_PER_MINUTE = 0.05       # OpenAI: "Voice … uses your existing Codex usage budget at $0.05 per minute"            # a session ends by itself after this long

_lock = threading.Lock()
_session: "Session | None" = None


class VoiceError(RuntimeError):
    """Why a voice session could not start; `code` is the key of the message the panel shows."""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(detail or code)
        self.code = code


def settings(profile: dict) -> dict:
    v = profile.get("voice_chat") or {}
    voice = v.get("voice") if v.get("voice") in VOICES else DEFAULT_VOICE
    return {"enabled": v.get("enabled") is True, "voice": voice}


def status(profile: dict) -> dict:
    if paths.DEMO:
        return {"available": False}
    return {"available": scheduling.find_agent("codex") is not None, **settings(profile),
            "active": _session is not None and _session.alive()}


# ---------- what the tutor is told ----------

def instructions(screen: str, profile: dict, lesson: str | None, lang: str) -> str:
    help_lang = "Turkish" if lang == "tr" else "English"
    return f"""You are a patient Greek tutor in Oknos, a Greek-learning app, talking with the learner by voice.
The learner speaks {help_lang} and is learning Greek at level {profile.get('level') or 'A1'}. Their current lesson: {lesson or 'unknown'}.

How you speak:
- Greek slowly and clearly, with a short pause between sentences. One or two short sentences a turn, then wait.
- Simple Greek at their level: the words of their lesson first, the present tense unless they use another.
- Help and explanations in {help_lang}, short: one rule, one example, then back to Greek. If they answer in {help_lang} or seem stuck, say the Greek sentence they need and ask them to repeat it.
- After a Greek sentence they may not know, add its {help_lang} meaning in a few words.
- At most one correction a turn, as a recast: repeat their sentence correctly and naturally, then name the one change in {help_lang} in a few words. Let small slips pass. Never score their pronunciation: you only hear a transcript-like version of it.
- The learner speaks first (a greeting, or a question). Greet them back in Greek and offer, in {help_lang}, two choices: a role-play of what is on their screen (below), or a short chat about their day. If a chapter dialogue is on screen, offer to play the other person in it.
- Role-plays: you play the other person (a baker, a clerk, a neighbour), they play themselves or Zeynep; set the scene in one {help_lang} sentence first.
- After about 10 to 15 minutes, or when they say "τέλος", "yeter", "bitti" or "enough", end: say in {help_lang} what went well, three to six words or phrases worth keeping, and the one or two errors that came back. Then tell them they can press "Save the words" to get them as review cards.
- Text marked "[A note from the app …]" tells you what is on their screen now; do not answer it, use it when it helps.
- You cannot change anything in the app, save, mark or open screens; never say you did.

What is on their screen now:
{screen}"""


# ---------- one session: a codex app-server process ----------

class Session:
    def __init__(self, exe: str, thread: dict, profile: dict):
        self.thread = thread
        self.profile = profile
        self.events: queue.Queue = queue.Queue()
        self.started = time.monotonic()
        self.closed = False
        self.realtime_thread: str | None = None
        self._next = 0
        self._waiting: dict[int, queue.Queue] = {}
        self._ready: queue.Queue = queue.Queue()
        self._write = threading.Lock()
        self._saving = threading.Lock()
        work = paths.learner_dir() / "voice-chat"
        work.mkdir(parents=True, exist_ok=True)
        self.work = work
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        override = paths.env("VOICE_CMD")  # tests: a stand-in for `codex app-server` (a JSON list)
        cmd = json.loads(override) if override else [exe, "app-server"]
        self.proc = subprocess.Popen(cmd, cwd=work, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL, creationflags=flags)
        threading.Thread(target=self._read, daemon=True).start()
        self._timer = threading.Timer(MAX_MINUTES * 60, self.stop)
        self._timer.daemon = True
        self._timer.start()

    def alive(self) -> bool:
        return not self.closed and self.proc.poll() is None

    # JSON-RPC over stdio, one JSON object a line (no "jsonrpc" field)
    def request(self, method: str, params: dict | None = None, timeout: float = REPLY_TIMEOUT_S) -> dict:
        with self._write:
            self._next += 1
            rid = self._next
            box: queue.Queue = queue.Queue()
            self._waiting[rid] = box
            msg = {"id": rid, "method": method, **({"params": params} if params is not None else {})}
            try:
                self.proc.stdin.write((json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8"))
                self.proc.stdin.flush()
            except OSError as e:
                raise VoiceError("failed", f"codex app-server is gone: {e}") from None
        try:
            reply = box.get(timeout=timeout)
        except queue.Empty:
            raise VoiceError("failed", f"no answer to {method}") from None
        finally:
            self._waiting.pop(rid, None)
        if "error" in reply:
            raise VoiceError(_error_code(json.dumps(reply["error"])), f"{method}: {reply['error']}")
        return reply.get("result") or {}

    def send(self, method: str, params: dict) -> None:
        """A request whose answer nobody waits for (the audio: ten a second)."""
        with self._write:
            self._next += 1
            msg = {"id": self._next, "method": method, "params": params}
            self.proc.stdin.write((json.dumps(msg) + "\n").encode("utf-8"))
            self.proc.stdin.flush()

    def notify(self, method: str) -> None:
        with self._write:
            self.proc.stdin.write((json.dumps({"method": method}) + "\n").encode("utf-8"))
            self.proc.stdin.flush()

    def _read(self) -> None:
        for raw in self.proc.stdout:
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if "id" in msg and ("result" in msg or "error" in msg):
                box = self._waiting.get(msg["id"])
                if box:
                    box.put(msg)
            elif "method" in msg:
                self._on(msg["method"], msg.get("params") or {})
        self.events.put({"type": "closed"})

    def _on(self, method: str, p: dict) -> None:
        if method == "thread/realtime/outputAudio/delta":
            a = p.get("audio") or {}
            if a.get("data"):
                self.events.put({"type": "audio", "data": a["data"], "rate": a.get("sampleRate") or 24000})
        elif method == "thread/realtime/started":
            self._ready.put(("started", ""))
        elif method == "thread/realtime/transcript/delta":
            self.events.put({"type": "delta", "role": _role(p.get("role")), "text": p.get("delta") or ""})
        elif method == "thread/realtime/transcript/done":
            text = (p.get("text") or "").strip()
            if text:
                role = _role(p.get("role"))
                self._save_line(role, text)
                self.events.put({"type": "line", "role": role, "text": text})
        elif method == "thread/realtime/itemAdded" and (p.get("item") or {}).get("type") == "input_audio_buffer.speech_started":
            self.events.put({"type": "hearing"})
        elif method == "thread/realtime/error":
            self._ready.put(("error", p.get("message") or ""))  # while starting, the start waits on this
            self.events.put({"type": "error", "text": p.get("message") or ""})
        elif method == "thread/realtime/closed":
            self.events.put({"type": "closed", "reason": p.get("reason")})

    def _save_line(self, role: str, text: str) -> None:
        msg = {"role": role, "text": text, "ts": db.now(), "mode": "voice"}
        if role == "assistant":
            msg["agent"] = "Codex (voice)"
        self.thread["messages"].append(msg)
        if not self.thread["title"] and role == "user":
            self.thread["title"] = chat._clip(text, 70)
        self.save()

    def save(self) -> None:
        """Transcript lines arrive on the reader's thread while the session is set up: one save at a time,
        and a retry when Windows refuses to replace a file another reader has open."""
        with self._saving:
            for attempt in range(5):
                try:
                    chat.save(self.thread)
                    return
                except PermissionError:
                    time.sleep(0.1 * (attempt + 1))

    def usage(self) -> dict | None:
        """Codex's usage meter (the 5-hour window and the week, in percent), to learn what voice costs."""
        try:
            r = self.request("account/rateLimits/read", {}, timeout=10).get("rateLimits") or {}
        except VoiceError:
            return None
        return {"five_hours": (r.get("primary") or {}).get("usedPercent"),
                "week": (r.get("secondary") or {}).get("usedPercent"), "plan": r.get("planType")}

    def stop(self) -> None:
        if self.closed:
            return
        self.closed = True
        self._timer.cancel()
        if self.realtime_thread and self.proc.poll() is None:
            try:
                self.request("thread/realtime/stop", {"threadId": self.realtime_thread}, timeout=10)
            except VoiceError:
                pass
            after = self.usage()
            self.thread.setdefault("voice", {})["usage_after"] = after
            self.thread["voice"]["minutes"] = round((time.monotonic() - self.started) / 60, 1)
            self.save()
            if self.thread["voice"].get("started"):  # a start that failed costs nothing to count
                _log(self.thread)
        if not self.thread["messages"]:  # a session that never got a word in leaves no empty chat behind
            chat.delete(self.thread["id"])
        try:
            self.proc.kill()
        except OSError:
            pass
        self.events.put({"type": "closed"})


def _voices(s: "Session") -> set[str]:
    """The v2 voices Codex offers now (see VOICES); our own list if it does not say."""
    try:
        v = (s.request("thread/realtime/listVoices", {"threadId": s.realtime_thread}, timeout=10).get("voices") or {})
    except VoiceError:
        return set(VOICES)
    return set(v.get("v2") or VOICES)


# ---------- what voice costs: a line per session, summed by week ----------
# Codex gives no figure for a realtime session (`account/usage/read` has no thread usage for it) and its meter
# moves in whole percents, so Oknos keeps its own count: the minutes, and the meter before and after.

def usage_log() -> Path:
    return paths.learner_dir() / "voice-chat" / "usage.jsonl"


def _log(thread: dict) -> None:
    v = thread.get("voice") or {}
    row = {"date": db.now(), "thread": thread["id"], "minutes": v.get("minutes") or 0,
           "lines": len(thread.get("messages") or []), "before": v.get("usage_before"), "after": v.get("usage_after")}
    try:
        usage_log().parent.mkdir(parents=True, exist_ok=True)
        with usage_log().open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass  # the count is a help, never a reason for the chat to fail


def usage_summary(days: int = 7, now: datetime | None = None) -> dict:
    """The last `days` of voice chat: sessions, minutes, the estimate at OpenAI's price, and Codex's meter as
    the last session left it."""
    now = now or datetime.now().astimezone()
    since = now - timedelta(days=days)
    sessions, minutes, last = 0, 0.0, None
    try:
        lines = usage_log().read_text(encoding="utf-8").splitlines()
    except OSError:
        lines = []
    for line in lines:
        try:
            row = json.loads(line)
            when = datetime.fromisoformat(row["date"])
        except (ValueError, KeyError, TypeError):
            continue
        if when < since:
            continue
        sessions += 1
        minutes += float(row.get("minutes") or 0)
        last = row.get("after") or last
    return {"days": days, "sessions": sessions, "minutes": round(minutes, 1),
            "usd": round(minutes * USD_PER_MINUTE, 2), "meter": last}


def _role(role) -> str:
    return "user" if str(role or "").lower() == "user" else "assistant"


def _error_code(text: str) -> str:
    low = text.lower()
    if any(w in low for w in ("login", "unauthorized", "401", "not signed", "auth")):
        return "login"
    if any(w in low for w in ("rate limit", "usage limit", "quota", "credits")):
        return "limit"
    if any(w in low for w in ("unknown method", "method not found", "unknown variant", "experimental")):
        return "unsupported"
    return "failed"


def start(screen: str, *, profile: dict, lesson: str | None, lang: str,
          thread_id: str | None = None, label: str = "") -> dict:
    """Start a session; returns the chat thread's id. The audio then goes through `hear` and `events`."""
    global _session
    opts = settings(profile)
    if not opts["enabled"]:
        raise VoiceError("consent")
    exe = scheduling.find_agent("codex") or ("codex" if paths.env("VOICE_CMD") else None)
    if not exe:
        raise VoiceError("no_codex")
    with _lock:
        if _session is not None and _session.alive():
            raise VoiceError("busy")
        try:
            thread = chat.load(thread_id) if thread_id else None
        except KeyError:
            thread = None
        if thread is None:
            thread = chat.new_thread("codex")
            thread["mode"] = "voice"
            thread["title"] = chat._clip(label, 70) if label else ""
        s = Session(exe, thread, profile)
        _session = s
    try:
        s.request("initialize", {"clientInfo": {"name": "oknos", "title": "Oknos", "version": "1"},
                                 "capabilities": {"experimentalApi": True}})
        s.notify("initialized")
        before = s.usage()
        started = s.request("thread/start", {"cwd": str(s.work), "sandbox": "read-only", "approvalPolicy": "never",
                                             "ephemeral": True})
        s.realtime_thread = ((started.get("thread") or {}).get("id"))
        if not s.realtime_thread:
            raise VoiceError("failed", "codex started no thread")
        voice = opts["voice"] if opts["voice"] in _voices(s) else None
        for attempt in (1, 2):
            s.request("thread/realtime/start", {
                "threadId": s.realtime_thread, "outputModality": "audio", "transport": {"type": "websocket"},
                **({"voice": voice} if voice else {}), "includeStartupContext": False,
                "prompt": instructions(screen, profile, lesson, lang)})
            try:
                kind, message = s._ready.get(timeout=REPLY_TIMEOUT_S)
            except queue.Empty:
                raise VoiceError("failed", "codex never said the session started") from None
            if kind == "started":
                break
            if voice and "voice" in message and "not supported" in message and attempt == 1:
                voice = None  # Codex's own voice rather than none at all
                while not s.events.empty():  # the refusal is not news for the panel
                    s.events.get_nowait()
                continue
            raise VoiceError(_error_code(message), f"codex refused the session: {message}")
        thread["voice"] = {"voice": voice or "", "started": db.now(), "usage_before": before}
        s.save()
        return {"thread": thread["id"], "rate": SAMPLE_RATE}
    except Exception:
        s.stop()
        with _lock:
            _session = None
        raise


def events() -> Iterator[bytes]:
    """The running session's transcript, as NDJSON lines, until it closes."""
    s = _session
    if s is None:
        yield (json.dumps({"type": "closed"}) + "\n").encode("utf-8")
        return
    while True:
        try:
            ev = s.events.get(timeout=15)
        except queue.Empty:
            if not s.alive():
                ev = {"type": "closed"}
            else:
                yield b'{"type":"ping"}\n'
                continue
        yield (json.dumps(ev, ensure_ascii=False) + "\n").encode("utf-8")
        if ev.get("type") == "closed":
            return


def hear(pcm: bytes) -> bool:
    """A piece of the microphone (24 kHz mono PCM16), passed on to Codex."""
    s = _session
    if s is None or not s.alive() or not s.realtime_thread:
        return False
    try:
        s.send("thread/realtime/appendAudio", {"threadId": s.realtime_thread, "audio": {
            "data": base64.b64encode(pcm).decode("ascii"), "numChannels": 1, "sampleRate": SAMPLE_RATE,
            "samplesPerChannel": len(pcm) // 2}})
    except OSError:
        return False
    return True


def tell(screen: str) -> bool:
    """The learner moved to another screen: a quiet note for the tutor. It goes as the learner's text, which
    starts no reply and leaves no transcript line; a developer message would end the session ("Developer
    messages are not supported for realtime sessions", Codex 0.171)."""
    s = _session
    if s is None or not s.alive() or not s.realtime_thread:
        return False
    try:
        s.request("thread/realtime/appendText", {"threadId": s.realtime_thread, "role": "user",
                                                 "text": "[A note from the app, not something the learner said; "
                                                         f"no reply needed.] The learner's screen now shows:\n{screen}"},
                  timeout=10)
    except VoiceError:
        return False
    return True


def stop() -> dict | None:
    """End the session; returns the thread id and Codex's usage before and after."""
    global _session
    with _lock:
        s, _session = _session, None
    if s is None:
        return None
    s.stop()
    v = s.thread.get("voice") or {}
    return {"thread": s.thread["id"], "lines": len(s.thread["messages"]), "minutes": v.get("minutes"),
            "usage_before": v.get("usage_before"), "usage_after": v.get("usage_after"), "week": usage_summary()}
