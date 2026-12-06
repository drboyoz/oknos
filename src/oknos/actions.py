"""What the coach can do for the learner, as a catalogue the app shows and starts (the Koç screen, `?coach`).

Each action is a skill the learner's agent runs headless (`kind="agent"`), a plain program with no agent
(`kind="cli"`), or a conversation that belongs in the chat (`kind="chat"`). Each says what it costs (`cost`:
plan = the agent subscription, online, credits, download, computer), about how long it takes, what it needs, and
where its result shows. The rule: **talk in the chat, act through runs.** The chat never writes; every change is
a run the learner started with a tap, logged in `learner/coach/jobs/` (src/oknos/jobs.py).

Labels and explanations are in web/i18n (`act_<id>_*`); this file holds the facts.
"""
from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from . import chat, coachfiles, db, extract, opencode, paths, scheduling


@dataclass(frozen=True)
class Action:
    id: str
    group: str                          # feedback | practice | exam | listen | talk
    kind: str                           # agent | cli | chat
    skill: str | None = None
    cost: tuple[str, ...] = ("plan",)
    minutes: tuple[int, int] = (2, 10)
    input: str | None = None            # None | text | stage | episode | thread
    shows: str | None = None            # the screen the result is on
    task: str = ""                      # extra instructions for the agent
    deny: tuple[str, ...] = ()          # extra commands the agent may not run in this action
    catalogue: bool = True              # listed on the Koç screen
    chat: bool = True                   # the chat may offer it
    needs: tuple[str, ...] = field(default_factory=tuple)   # ffmpeg, voice, uv


NO_RENDER = ("Bash(uv run oknos podcast render:*)", "Bash(uv run --no-sync oknos podcast render:*)",
             "Bash(uv run oknos podcast queue:*)", "Bash(uv run --no-sync oknos podcast queue:*)")

ACTIONS: dict[str, Action] = {a.id: a for a in [
    Action("checkin", "feedback", "agent", "coach", ("plan", "online"), (5, 15), shows="home",
           task="This is the check-in, started from the app. Skip step 2's questions: if the profile lacks "
                "something, say in one line of the summary that Settings → Study has it. Never ask for a star. "
                "Your summary replaces step 6's message, so keep it to 4 lines; still write coach/message.json."),
    Action("mark", "feedback", "agent", "mark", ("plan",), (2, 6), shows="writing",
           task="Mark every pending submission. Transcribe speaking whenever the speech model is already "
                "downloaded (`uv run --group speech oknos transcribe`, never --download); only if it is not, give "
                "feedback on the task alone and say so."),
    Action("prep", "practice", "agent", "daily-prep", ("plan", "online"), (3, 10), shows="home"),
    Action("capture", "practice", "agent", "capture", ("plan",), (3, 8), input="text", shows="practise",
           task="Capture what the learner brought: every file in inbox/ and the learner's note below, if any. For "
                "the files, first run `uv run oknos extract` and read the text files it names; look at a file or "
                "page yourself only where it says LOOK YOURSELF, or where the text is clearly wrong. The 'help "
                "first' answer (what a document says, a deadline, an amount, where to go) opens your summary."),
    Action("plan", "exam", "agent", "plan", ("plan", "online"), (3, 8), shows="exam",
           task="If minutes or days a week are missing from the profile, use the app's defaults and say so in the "
                "summary instead of asking."),
    Action("mock", "exam", "agent", "mock-exam", ("plan",), (10, 25), shows="exam",
           task="If the target exam is undecided, use the plan's exam, else b1-keg, and say which in the summary. "
                "Write the mock only; the learner takes it later."),
    Action("level-test", "exam", "agent", "level-test", ("plan", "online"), (10, 25), shows="exam",
           task="Write one new form for the level the report's next_step or level_tests points to, and stop after "
                "the blind solve and validate. Write the form only; the learner takes it later."),
    Action("dates", "exam", "agent", "watch", ("plan", "online"), (2, 6), shows="home"),
    Action("podcast", "listen", "agent", "podcast", ("plan",), (8, 15), input="stage", shows="podcast",
           deny=NO_RENDER,
           task="Write the chapter episode for the stage below, in the learner's podcast language, check it with "
                "`uv run oknos podcast check <id>` and fix every problem. Stop before rendering: the app shows the "
                "learner what the audio costs and makes it after their yes. Never run `oknos podcast render` or "
                "the queue."),
    Action("podcast-render", "listen", "cli", None, ("credits", "online"), (3, 15), input="episode", shows="podcast",
           catalogue=False, chat=False, needs=("ffmpeg", "voice")),
    Action("speech", "feedback", "cli", None, ("download", "computer"), (3, 10), shows="writing",
           catalogue=False, chat=False, needs=("uv",)),
    Action("talk", "talk", "chat", catalogue=True, chat=False, cost=("plan",), minutes=(5, 15)),
    Action("tutor-save", "talk", "agent", "tutor", ("plan",), (2, 5), input="thread", shows="practise",
           catalogue=False,
           task="The learner had a conversation in the app's chat; read it from the chat file named below. Do only "
                "the tutor skill's 'Ending the chat' steps 2 and 3: the tutor log and review items for the words "
                "and errors worth keeping. If the chat held no Greek practice, write nothing and say so."),
]}

# Things only a conversation with the agent in a terminal does: the Koç screen explains them, never starts them.
EXPLAIN = ("import", "rebuild", "schedule-talk", "setup")

STAGE = re.compile(r"^[\w.:-]{1,60}$")
EPISODE = re.compile(r"^[\w.-]{1,80}$")


class ActionError(ValueError):
    pass


def get(action_id: str) -> Action:
    if action_id not in ACTIONS:
        raise ActionError(f"no such action: {action_id}")
    return ACTIONS[action_id]


def _profile() -> dict:
    try:
        data = json.loads(paths.profile_path().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def agent_name(profile: dict | None = None) -> str | None:
    """The agent a run would use: the learner's choice for runs, else the schedule's, the chat's, the first found."""
    if paths.env("AGENT_CMD"):
        return "claude"
    return scheduling.runs_agent(None, profile if profile is not None else _profile())


def _pending(conn) -> dict:
    rows = conn.execute("SELECT kind, COUNT(*) n FROM submissions WHERE status='new' GROUP BY kind").fetchall()
    return {r["kind"]: r["n"] for r in rows}


def _past(skill: str | None) -> dict | None:
    """The last run of this skill and its typical length, from runs.log."""
    if not skill:
        return None
    mine = [r for r in coachfiles.runs() if r["skill"] == skill]
    if not mine:
        return None
    mins = []
    for r in mine[-5:]:
        m = re.search(r"(\d+(?:\.\d+)?)min", r["detail"])
        if m and r["ok"]:
            mins.append(float(m.group(1)))
    return {"ts": mine[-1]["ts"], "ok": mine[-1]["ok"], "minutes": round(sorted(mins)[len(mins) // 2]) if mins else None}


def _current_stage(conn, catalog) -> dict | None:
    from . import curriculum
    try:
        s = curriculum.summary(conn, catalog)
    except Exception:  # noqa: BLE001
        return None
    return s["current"] if s else None


def _has_episode(stage: str | None, lang: str) -> bool:
    if not stage:
        return False
    try:
        from . import podcast
        for folder in (podcast.podcasts_dir(), podcast.shipped_dir()):
            if folder.is_dir() and any(p.name.endswith(f".{lang}") and f".{stage}." in f".{p.name}." for p in folder.iterdir()):
                return True
    except Exception:  # noqa: BLE001
        return False
    return False


def catalogue(conn, catalog) -> dict:
    """The Koç screen's data: every action with its state, the runs, the schedules, the inbox, a suggestion."""
    from . import jobs

    profile = _profile()
    lang = profile.get("ui_lang") if profile.get("ui_lang") in ("en", "tr") else "en"
    agent = agent_name(profile)
    pending = _pending(conn)
    inbox = [{"name": p.name, "bytes": p.stat().st_size, "extract": _brief(extract.cached(p))}
             for p in extract.inbox_files()]
    cur = _current_stage(conn, catalog)
    pod_lang = ((profile.get("podcast") or {}).get("lang") or lang) if isinstance(profile.get("podcast"), dict) else lang
    target = profile.get("target_exam")
    plan = coachfiles.plan()
    watch = coachfiles.watch()
    out = []
    for a in ACTIONS.values():
        row = {"id": a.id, "group": a.group, "kind": a.kind, "cost": list(a.cost), "minutes": list(a.minutes),
               "input": a.input, "shows": a.shows, "catalogue": a.catalogue, "chat": a.chat,
               "ready": True, "missing": [], "count": None, "note": None, "last": _past(a.skill)}
        if a.kind == "agent" and not agent:
            row["ready"], row["missing"] = False, ["agent"]
        if a.id == "mark":
            n = sum(pending.values())
            row["count"] = n
            if not n:
                row["ready"], row["note"] = False, "nothing_waiting"
            elif pending.get("speaking") and not profile.get("whisper_ok") and not _speech_model_here():
                row["note"] = "speech_model"
        elif a.id == "capture":
            row["count"] = len(inbox)
        elif a.id == "mock" and target not in ("a2ltr", "b1-keg") and not (plan and getattr(plan, "exam", None)):
            row["note"] = "exam_undecided"
        elif a.id == "podcast":
            row["stage"] = cur["id"] if cur else None
            row["stage_title"] = cur.get("title") if cur else None
            if not cur:
                row["ready"], row["note"] = False, "no_stage"
            elif _has_episode(cur["id"], pod_lang):
                row["note"] = "episode_exists"
            if not shutil.which("ffmpeg"):
                row["missing"].append("ffmpeg")
        elif a.id == "dates" and watch is not None:
            row["checked"] = getattr(watch, "checked_at", None)
        elif a.id == "plan" and plan is not None:
            row["made"] = getattr(plan, "made_at", None)
        elif a.id == "checkin":
            missing = [k for k in ("goal", "target_exam") if not profile.get(k)]
            if missing:
                row["note"] = "profile_missing"
        out.append(row)
    running = jobs.running()
    sched = coachfiles.schedule()
    schedules = {}
    for skill in scheduling.SKILLS:
        task = sched.tasks.get(skill) if sched else None
        schedules[skill] = {"on": task is not None, "every": task.every if task else ("week" if skill == "watch" else "day"),
                            "at": task.at if task else ("18:00" if skill == "watch" else "18:30"),
                            "day": (task.day if task else None) or ("MON" if skill == "watch" else None),
                            "last": _past(skill)}
    return {"actions": out, "agent": {"name": chat.NAMES.get(agent or "", None), "id": agent,
                                      "experimental": agent == "antigravity"},
            "running": running, "jobs": jobs.recent(20), "schedules": schedules, "inbox": inbox,
            "pending": pending, "suggest": suggest(out, inbox, plan, watch, running),
            "tools": extract.tools() if inbox else None, "explain": list(EXPLAIN),
            "lang": lang, "ffmpeg": shutil.which("ffmpeg") is not None}


def _brief(meta: dict | None) -> dict | None:
    if not meta:
        return None
    return {"kind": meta["kind"], "chars": meta["chars"], "method": meta["method"],
            "needs_vision": meta["needs_vision"], "unsupported": meta.get("unsupported", False)}


def suggest(rows: list[dict], inbox: list, plan, watch, running) -> dict | None:
    """The one thing worth offering on the home screen now, or None."""
    if running:
        return None
    by = {r["id"]: r for r in rows}
    if by["mark"]["ready"] and by["mark"]["count"]:
        return {"action": "mark", "count": by["mark"]["count"]}
    if not by["capture"]["missing"] and inbox:
        return {"action": "capture", "count": len(inbox)}
    if by["plan"]["ready"] and plan is None and _profile().get("target_exam") in ("a2ltr", "b1-keg"):
        return {"action": "plan"}
    checked = getattr(watch, "checked_at", None) if watch else None
    try:
        from datetime import datetime
        old = checked is None or (db.current() - datetime.fromisoformat(checked).astimezone(db.current().tzinfo)).days > 7
    except (TypeError, ValueError):
        old = True
    if by["dates"]["ready"] and old and _profile().get("target_exam"):
        return {"action": "dates"}
    return None


# ---------- one run: check the input, say what it will cost ----------

def check_input(a: Action, value) -> str | None:
    if a.input is None:
        return None
    if value in (None, ""):
        if a.input in ("text", "stage"):
            return None
        raise ActionError("this action needs an input")
    if not isinstance(value, str):
        raise ActionError("the input must be text")
    value = value.strip()
    if a.input == "text":
        if len(value) > 1000:
            raise ActionError("the note is too long (1,000 characters at most)")
        return value
    if a.input == "stage":
        if not STAGE.match(value):
            raise ActionError("not a stage id")
        return value
    if a.input == "episode":
        from . import podcast
        if not EPISODE.match(value) or not (podcast.episode_dir(value) / "script.json").is_file():
            raise ActionError("no such episode script")
        return value
    if a.input == "thread":
        try:
            chat.load(value)
        except KeyError:
            raise ActionError("no such conversation") from None
        return value
    return value


def preview(a: Action, value, conn, catalog) -> dict:
    """What the confirm sheet says, with live numbers where there are any."""
    value = check_input(a, value)
    facts: dict = {"action": a.id, "input": value, "cost": list(a.cost), "minutes": list(a.minutes),
                   "last": _past(a.skill), "shows": a.shows, "agent": None}
    if a.kind == "agent":
        agent = agent_name()
        if not agent:
            raise ActionError("no agent (Claude Code, Codex, Antigravity, GitHub Copilot or OpenCode) on this computer")
        facts["agent"] = chat.NAMES.get(agent, agent)
        facts["agent_id"] = agent
        facts["online"] = a.skill in scheduling.ONLINE
        if agent == "opencode":  # its model, and whether it is a free one with an unpublished limit
            facts["model"] = opencode.model_for(_profile())
            facts["free"] = opencode.free(facts["model"])
        if agent == "antigravity":  # experimental: the sheet says what it cannot fence, and the week's quota
            facts["quota"] = scheduling.agy_usage()
    if a.id == "mark":
        facts["count"] = _pending(conn)
    if a.id == "capture":
        files = extract.inbox_files()
        facts["files"] = [p.name for p in files]
        if not files and not value:
            raise ActionError("nothing to capture: add a file or write what you did in class")
    if a.id == "podcast":
        cur = _current_stage(conn, catalog)
        facts["stage"] = value or (cur["id"] if cur else None)
        if not facts["stage"]:
            raise ActionError("no current lesson")
    if a.id == "podcast-render":
        from . import podcast
        c = podcast.check(value)
        if c["problems"]:
            raise ActionError("the script has problems: " + "; ".join(c["problems"][:3]))
        facts["episode"] = {"id": value, "minutes": c["minutes"], "chars": c["cost"]["chars"],
                            "clips": c["cost"]["to_make"],
                            "providers": {n: {k: v.get(k) for k in ("chars", "free", "used_this_month", "credits_left",
                                                                     "requests", "daily_requests", "requests_today", "tokens")}
                                          for n, v in c["cost"]["by_provider"].items()},
                            "no_service": c["cost"]["no_service"]}
        if not shutil.which("ffmpeg"):
            raise ActionError("ffmpeg is not installed on this computer")
    if a.id == "speech":
        from . import transcribe
        facts["model_cached"] = transcribe.model_cached()
        facts["size_mb"] = 500
        if not shutil.which("uv"):
            raise ActionError("uv was not found on this computer")
    return facts


def agent_text(a: Action, value: str | None, lang: str) -> str:
    """The prompt of a tapped run."""
    extra = a.task
    if a.input == "text" and value:
        extra += f"\n\nThe learner's note: {value}"
    if a.input == "stage":
        extra += f"\n\nThe stage: {value}."
    if a.input == "thread" and value:
        extra += f"\n\nThe chat file: {(chat.chats_dir() / f'{value}.json').as_posix()}"
    return scheduling.prompt(a.skill, extra=extra, lang=lang, tapped=True)


def follow_up(a: Action, started_iso: str | None) -> dict | None:
    """What to offer after a run: the audio of the script just written, marking after the model download."""
    if a.id == "podcast":
        from . import podcast
        folder = podcast.podcasts_dir()
        best = None
        for d in folder.iterdir() if folder.is_dir() else []:
            script = d / "script.json"
            if script.is_file() and not (d / "episode.mp3").is_file():
                mtime = script.stat().st_mtime
                if best is None or mtime > best[0]:
                    best = (mtime, d.name)
        if best and (not started_iso or best[0] >= db.datetime.fromisoformat(started_iso).timestamp() - 5):
            return {"action": "podcast-render", "input": best[1]}
    if a.id == "speech":
        return {"action": "mark", "input": None}
    return None


def cli_steps(a: Action, value: str | None) -> list[str]:
    """The command a plain-program action runs (no agent)."""
    import sys
    if a.id == "podcast-render":
        return [sys.executable, "-m", "oknos", "podcast", "render", value, "--wait"]
    if a.id == "speech":
        return [shutil.which("uv") or "uv", "run", "--group", "speech", "oknos", "transcribe", "--download"]
    raise ActionError(f"{a.id} is not a program")


def path_ok(p: Path) -> bool:
    return p.resolve().is_relative_to(paths.learner_dir())


def _speech_model_here() -> bool:
    """The speech model is already on this computer: using it needs no yes (whisper_ok is about the download)."""
    from . import transcribe
    return transcribe.model_cached()
