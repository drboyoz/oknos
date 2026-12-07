"""The Settings screen (`?settings`): what a learner may change in learner/profile.json from the app.

Before 2026-12-02 only the agent changed the profile. The app now reads and writes a fixed list of
its keys (FIELDS), each checked here; any other key in the profile is the coach's and is left as it is.
What needs the agent or the learner's own yes outside the app (scheduled runs, Tailscale) is shown
read-only. The service keys have their own tab (src/oknos/keys.py); here a key shows only as present
or not, never its value.
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from typing import Any

from oknos import __version__, chat, coachfiles, curriculum, opencode, paths, tailnet, voice, voicechat
from oknos.packs import Catalog

LEVELS = ("A1", "A2", "B1", "B2")
EXAMS = ("b1-keg", "a2ltr", "b2-keg", "undecided")
CHAT_MODELS = ("sonnet", "opus", "haiku")
KEY_NAMES = voice.KEY_NAMES
TEXT_MAX = 200
LIST_MAX = 12


class Invalid(ValueError):
    """A change the Settings screen may not make; the message says why."""


@dataclass
class Field:
    key: str                         # a dotted path in profile.json: "podcast.personal"
    kind: str                        # choice | int | bool | order | text | list
    options: tuple = ()              # choice and order: the allowed values
    default: Any = None              # what applies when the profile says nothing
    unset: bool = False              # None (or an empty value) removes the key: "automatic"
    lo: int = 0
    hi: int = 0
    extra: dict = field(default_factory=dict)


def _fields(catalog: Catalog | None, profile: dict) -> dict[str, Field]:
    providers = tuple(voice.providers())
    model_now = (profile.get("chat") or {}).get("model")
    models = CHAT_MODELS + ((model_now,) if isinstance(model_now, str) and model_now and model_now not in CHAT_MODELS else ())
    oc_now = (profile.get("opencode") or {}).get("model")   # another model the coach set stays a choice
    oc_models = opencode.FREE_MODELS + ((oc_now,) if isinstance(oc_now, str) and "/" in oc_now
                                        and oc_now not in opencode.FREE_MODELS else ())
    return {f.key: f for f in [
        Field("ui_lang", "choice", ("tr", "en"), default="en"),
        Field("minutes", "int", default=10, lo=1, hi=120),
        Field("days_per_week", "int", default=7, lo=1, hi=7),
        Field("level", "choice", LEVELS, default="A1", unset=True),
        Field("curriculum", "choice", tuple(_curricula(catalog)) + ("off",), unset=True),
        Field("target_exam", "choice", EXAMS, unset=True),
        Field("name", "text", unset=True),
        Field("goal", "text", unset=True),
        Field("interests", "list", unset=True),
        Field("edge_tts_ok", "bool", default=False),
        Field("podcast.lang", "choice", ("tr", "en"), unset=True),
        Field("podcast.personal", "bool", default=False),
        Field("podcast.providers", "order", providers, unset=True),
        Field("podcast.elevenlabs_queue", "bool", default=False),
        Field("chat.agent", "choice", chat.AGENTS, unset=True),
        Field("chat.model", "choice", models, default=chat.DEFAULT_MODEL, unset=True),
        Field("runs.agent", "choice", chat.AGENTS, unset=True),
        # OpenCode's model, for its chat and its runs: a free one of OpenCode's own service by default.
        Field("opencode.model", "choice", oc_models, default=opencode.DEFAULT_MODEL, unset=True),
        # A run's Claude Code model and effort, and the two rollback switches of 2026-12-06 (docs/AGENT-PLANS.md).
        Field("runs.model", "choice", CHAT_MODELS, default="sonnet", unset=True),
        Field("runs.model_light", "choice", CHAT_MODELS, default="haiku", unset=True),
        Field("runs.effort", "choice", ("low", "medium", "high"), default="medium", unset=True),
        Field("runs.app_steps", "bool", default=True),
        Field("runs.watch_gate", "bool", default=True),
        Field("voice_chat.enabled", "bool", default=False),
        Field("voice_chat.voice", "choice", voicechat.VOICES, default=voicechat.DEFAULT_VOICE, unset=True),
    ]}


def _curricula(catalog: Catalog | None) -> dict[str, curriculum.Curriculum]:
    """The courses this install can follow: the open ones, and a book's whose pack is loaded."""
    if catalog is None:
        return {}
    loaded = {p.id for p in catalog.packs}
    return {cid: c for cid, c in curriculum.available(catalog).items() if not c.for_pack or c.for_pack in loaded}


# ---------- the profile, read and written by dotted key ----------

def read_profile() -> dict:
    try:
        data = json.loads(paths.profile_path().read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _get(profile: dict, key: str) -> Any:
    node: Any = profile
    for part in key.split("."):
        if not isinstance(node, dict):
            return None
        node = node.get(part)
    return node


def _set(profile: dict, key: str, value: Any) -> None:
    *parents, last = key.split(".")
    node = profile
    for part in parents:
        if not isinstance(node.get(part), dict):
            node[part] = {}
        node = node[part]
    if value is None:
        node.pop(last, None)
    else:
        node[last] = value


# ---------- checking a change ----------

def _clean(f: Field, value: Any) -> Any:
    """The value to store (None: remove the key), or Invalid."""
    if value is None or (value in ("", []) and f.kind in ("choice", "text", "list", "order")):
        if f.unset:
            return None
        raise Invalid(f"{f.key} cannot be left empty")
    if f.kind == "choice":
        if value not in f.options:
            raise Invalid(f"{f.key} must be one of: {', '.join(map(str, f.options))}")
        return value
    if f.kind == "int":
        if isinstance(value, bool) or not isinstance(value, int) or not f.lo <= value <= f.hi:
            raise Invalid(f"{f.key} must be a whole number from {f.lo} to {f.hi}")
        return value
    if f.kind == "bool":
        if not isinstance(value, bool):
            raise Invalid(f"{f.key} must be true or false")
        return value
    if f.kind == "order":
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            raise Invalid(f"{f.key} must be a list of names")
        if len(set(value)) != len(value) or any(v not in f.options for v in value):
            raise Invalid(f"{f.key} takes each of {', '.join(f.options)} at most once")
        return value
    if f.kind == "text":
        if not isinstance(value, str):
            raise Invalid(f"{f.key} must be text")
        value = " ".join(value.split())
        if len(value) > TEXT_MAX:
            raise Invalid(f"{f.key} is longer than {TEXT_MAX} characters")
        return value or (None if f.unset else value)
    if f.kind == "list":
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            raise Invalid(f"{f.key} must be a list of words")
        items = [" ".join(v.split()) for v in value]
        items = list(dict.fromkeys(v for v in items if v))
        if len(items) > LIST_MAX or any(len(v) > 60 for v in items):
            raise Invalid(f"{f.key} takes at most {LIST_MAX} short entries")
        return items or None
    raise Invalid(f"{f.key} cannot be changed here")  # pragma: no cover - every kind is handled above


def apply(changes: dict[str, Any], catalog: Catalog | None) -> dict:
    """Check every change first, then write them all at once (none if one is wrong)."""
    if not isinstance(changes, dict) or not changes:
        raise Invalid("nothing to change")
    profile = read_profile()
    fields = _fields(catalog, profile)
    cleaned = {}
    for key, value in changes.items():
        if key not in fields:
            raise Invalid(f"{key} is not a setting the app changes")
        cleaned[key] = _clean(fields[key], value)
    for key, value in cleaned.items():
        _set(profile, key, value)
    for parent in {k.split(".")[0] for k in cleaned if "." in k}:
        if profile.get(parent) == {}:
            profile.pop(parent)
    paths.ensure_learner_dir()
    paths.profile_path().write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return profile


# ---------- what the screen shows ----------

def current(catalog: Catalog | None, port: int | None = None) -> dict:
    profile = read_profile()
    fields = _fields(catalog, profile)
    out: dict[str, Any] = {}
    for key, f in fields.items():
        row: dict[str, Any] = {"kind": f.kind, "value": _get(profile, key), "default": f.default, "unset": f.unset}
        if f.kind in ("choice", "order"):
            row["options"] = list(f.options)
        if f.kind == "int":
            row |= {"min": f.lo, "max": f.hi}
        out[key] = row
    curricula = _curricula(catalog)
    active = curriculum.active(catalog) if catalog is not None else None
    out["curriculum"]["titles"] = {cid: c.title.model_dump() for cid, c in curricula.items()}
    out["curriculum"]["active"] = active.id if active else None
    out["podcast.providers"]["labels"] = {n: p.label for n, p in voice.providers().items()}
    out["podcast.providers"]["follows"] = voice.order(profile)  # the voice order, used while this is unset
    data: dict[str, Any] = {"fields": out, "editable": not paths.DEMO, "demo": paths.DEMO}
    if not paths.DEMO:
        data["status"] = status(port)
    return data


def status(port: int | None) -> dict:
    """What the app shows but does not change: the agent's part, or the learner's own yes outside it."""
    keys = voice.secrets()
    sched = coachfiles.schedule()
    runs = [{"skill": skill, "every": task.every, "day": task.day, "at": task.at, "agent": sched.agent}
            for skill, task in sched.tasks.items()] if sched else []
    ts = tailnet.check(port)
    return {
        "version": __version__,  # this install's release (semver, CHANGELOG.md)
        "keys": {name: bool(keys.get(name)) for name in KEY_NAMES},  # present or not, never the value
        "agents": {a: chat.find(a) is not None for a in chat.AGENTS},
        "schedule": runs,
        "tailscale": {"installed": ts["installed"], "serving": port in ts["serve_ports"] if port else bool(ts["serve_ports"]),
                      "ports": ts["serve_ports"], "funnel": ts["funnel"]},
        "ffmpeg": shutil.which("ffmpeg") is not None,
        "voice_week": voicechat.usage_summary(),  # the voice chat's last 7 days, to weigh against the Codex budget
    }
