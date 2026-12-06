"""Runs the learner started from the app (the Koç screen, a home suggestion, a chat card), and scheduled runs.

A run is a file, `learner/coach/jobs/<id>.json`, and a process of its own: the server writes the file and
starts `python -m oknos job <id>` detached, so the run goes on if the app is restarted, and scheduled and tapped
runs share one code path (`scheduling.execute`). The run updates its file (running, then ok / failed / stopped,
with the agent's summary and what to open). The app reads the files; nothing here touches the database, and the
coach's own files are taken in by `reload` at the end.

One run at a time: an agent run holds the lock in `learner/coach/` (scheduled runs wait for it).
"""
from __future__ import annotations

import json
import os
import secrets
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from . import actions, chat, coachfiles, db, paths, scheduling

STATES = ("starting", "running", "ok", "failed", "stopped")
KEEP = 60                                   # job files kept
OPEN_SCREENS = ("home", "book", "lesson", "stage", "practise", "words", "verbs", "podcast", "exam", "writing",
                "submission", "progress", "coach")


def jobs_dir() -> Path:
    return coachfiles.coach_dir() / "jobs"


def _path(job_id: str) -> Path:
    if not isinstance(job_id, str) or not job_id.replace("-", "").isalnum() or len(job_id) > 40:
        raise KeyError(job_id)
    return jobs_dir() / f"{job_id}.json"


def load(job_id: str) -> dict:
    try:
        return json.loads(_path(job_id).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise KeyError(job_id) from None


def save(job: dict) -> None:
    jobs_dir().mkdir(parents=True, exist_ok=True)
    tmp = _path(job["id"]).with_suffix(".tmp")
    tmp.write_text(json.dumps(job, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(_path(job["id"]))


def _all() -> list[dict]:
    out = []
    for p in jobs_dir().glob("*.json") if jobs_dir().is_dir() else []:
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            continue
    return sorted(out, key=lambda j: j.get("created") or "", reverse=True)


def _fresh(job: dict) -> dict:
    """A run that says it is going but whose process is gone was interrupted (the computer slept, it crashed)."""
    if job.get("state") in ("starting", "running"):
        pid = job.get("pid")
        age = 0.0
        try:
            age = (db.current() - db.datetime.fromisoformat(job["created"])).total_seconds()
        except (KeyError, ValueError):
            pass
        if (pid and not scheduling.alive(pid)) or (not pid and age > 120):
            job |= {"state": "failed", "finished": job.get("finished") or db.now(), "detail": "interrupted"}
            try:
                save(job)
            except OSError:
                pass
    return job


def public(job: dict) -> dict:
    """What the app shows: no paths, no process ids; the live activity while it runs."""
    out = {k: job.get(k) for k in ("id", "action", "skill", "kind", "input", "origin", "state", "created", "started",
                                   "finished", "minutes", "summary", "links", "next", "error", "agent",
                                   "outside", "quota_before", "quota_after")}
    if job.get("state") == "running" and job.get("log"):
        out["activity"] = scheduling.activity(paths.learner_dir() / job["log"], job.get("offset") or 0)
    if job.get("denied"):
        out["denied"] = len(job["denied"])
    return out


def recent(limit: int = 20) -> list[dict]:
    return [public(_fresh(j)) for j in _all()[:limit]]


def running() -> dict | None:
    for j in _all()[:10]:
        j = _fresh(j)
        if j.get("state") in ("starting", "running"):
            return public(j)
    return None


def busy() -> dict | None:
    """A run going now, from the app or from the scheduler."""
    job = running()
    if job:
        return job
    held = scheduling.lock_holder()
    return {"action": None, "skill": held.get("skill"), "state": "running", "origin": "schedule"} if held else None


def _prune() -> None:
    for j in _all()[KEEP:]:
        try:
            _path(j["id"]).unlink(missing_ok=True)
        except KeyError:
            pass


def _lang() -> str:
    try:
        lang = json.loads(paths.profile_path().read_text(encoding="utf-8")).get("ui_lang")
    except (OSError, json.JSONDecodeError, AttributeError):
        lang = None
    return lang if lang in ("en", "tr") else "en"


# ---------- start (the server) ----------

def create(action_id: str, value, origin: str = "app") -> dict:
    a = actions.get(action_id)
    if a.kind == "chat":
        raise actions.ActionError("this one happens in the chat")
    value = actions.check_input(a, value)
    job_id = f"{db.today().strftime('%Y%m%d')}-{time.strftime('%H%M%S')}-{secrets.token_hex(2)}"
    job = {"id": job_id, "action": a.id, "skill": a.skill, "kind": a.kind, "input": value, "origin": origin,
           "state": "starting", "created": db.now(), "lang": _lang()}
    save(job)
    _prune()
    return job


def spawn(job: dict) -> None:
    """Start the run as its own process, detached from the server."""
    cmd = [sys.executable, "-m", "oknos", "job", job["id"]]
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    kwargs: dict = {"cwd": paths.REPO_ROOT, "env": env, "stdin": subprocess.DEVNULL,
                    "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    else:
        kwargs["start_new_session"] = True
    proc = subprocess.Popen(cmd, **kwargs)
    job["pid"] = proc.pid
    save(job)


def start(action_id: str, value=None, origin: str = "app") -> dict:
    if busy():
        raise actions.ActionError("busy")
    job = create(action_id, value, origin)
    spawn(job)
    return public(job)


def stop(job_id: str) -> bool:
    job = _fresh(load(job_id))
    if job.get("state") not in ("starting", "running"):
        return False
    pid = job.get("pid")
    job |= {"state": "stopped", "finished": db.now()}
    save(job)
    if pid and scheduling.alive(pid):
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            try:
                os.killpg(pid, signal.SIGTERM)
            except OSError:
                pass
    # The runner never got to release it: a lock held by a dead process no longer counts anyway.
    return True


# ---------- the run itself (`oknos job <id>`, its own process) ----------

def _reload() -> None:
    """Let a running app take in what the run wrote (the skills do it too; this makes sure)."""
    try:
        port = int(paths.port_file().read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return
    req = urllib.request.Request(f"http://127.0.0.1:{port}/api/reload", data=b"{}", method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=60).close()
    except Exception:  # noqa: BLE001 - the app may be stopped: it loads the files when it starts
        pass


def _links(summary: str | None) -> tuple[str | None, list[dict]]:
    if not summary:
        return summary, []
    text, found = chat.split_actions(summary, screens=OPEN_SCREENS)
    return text, [a for a in found if a["do"] == "open"][:2]


def execute(job_id: str) -> int:
    job = load(job_id)
    if job.get("state") not in ("starting",):
        return 1
    a = actions.get(job["action"])
    job |= {"state": "running", "started": db.now(), "pid": os.getpid()}
    save(job)
    ok, summary, error = False, None, None
    try:
        if a.kind == "agent":
            res = scheduling.execute(a.skill, actions.agent_name(), text=actions.agent_text(a, job.get("input"), job["lang"]),
                                     online=a.skill in scheduling.ONLINE, deny=a.deny, job=job_id, wait_lock=0,
                                     on_start=lambda log, offset: _note(job, log, offset), origin=job.get("origin"))
            ok, summary = res["ok"], res["summary"]
            job |= {"log": res["log"], "offset": res["offset"], "denied": res["denied"], "agent": res.get("agent"),
                    "minutes": res.get("minutes"), "detail": res["detail"], **_agy_facts(res)}
            if not ok:
                error = _why(res["detail"])
        else:
            ok, summary, error = _run_program(a, job)
    except Exception as e:  # noqa: BLE001 - the file must say it failed
        error = f"{e.__class__.__name__}: {e}"
    if load(job_id).get("state") == "stopped":
        return 1
    text, links = _links(summary)
    job |= {"state": "ok" if ok else "failed", "finished": db.now(), "summary": text, "links": links, "error": error}
    if ok:
        job["next"] = actions.follow_up(a, job.get("started"))
    save(job)
    _reload()
    return 0 if ok else 1


def _note(job: dict, log: str, offset: int) -> None:
    job |= {"log": log, "offset": offset}
    save(job)


def _agy_facts(res: dict) -> dict:
    """An Antigravity run's own facts (the weekly quota before and after, what it wrote outside its places) and a
    GitHub Copilot run's (the AI credits it spent)."""
    return {k: res[k] for k in ("outside", "quota_before", "quota_after", "credits") if res.get(k) is not None}


def _why(detail: str) -> str:
    low = detail.lower()
    if "wrote outside" in low:
        return "outside"
    if "not found" in low:
        return "no_agent"
    if "another run" in low:
        return "busy"
    if any(w in low for w in ("not logged", "login", "401", "unauthorized", "authentication")):
        return "login"
    if any(w in low for w in ("usage limit", "rate limit", "quota")):
        return "limit"
    if "timeout" in low:
        return "timeout"
    return "failed"


def _run_program(a: actions.Action, job: dict) -> tuple[bool, str | None, str | None]:
    log_dir = paths.log_dir() / "runs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"{db.today().isoformat()}-{a.id}.log"
    job["log"] = log_file.relative_to(paths.learner_dir()).as_posix()
    save(job)
    if a.id == "speech":
        _set_profile("whisper_ok", True)   # the learner's yes, given on the confirm sheet
    started = time.monotonic()
    with log_file.open("a", encoding="utf-8") as log:
        log.write(f"\n--- {db.now()} {a.id} (job {job['id']}) ---\n")
        log.flush()
        try:
            flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            proc = subprocess.run(actions.cli_steps(a, job.get("input")), cwd=paths.REPO_ROOT, stdin=subprocess.DEVNULL,
                                  stdout=log, stderr=subprocess.STDOUT, timeout=scheduling.RUN_TIMEOUT_S,
                                  env=dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8"), creationflags=flags)
            code = proc.returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
        except OSError as e:
            code = f"could not start: {e}"
    job["minutes"] = round((time.monotonic() - started) / 60, 1)
    coachfiles.append_run(a.id, code == 0, f"exit={code} {job['minutes']}min log={job['log']}")
    if code != 0:
        return False, scheduling.last_plain_line(log_file), "failed"
    return True, None, None


def _set_profile(key: str, value) -> None:
    path = paths.profile_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    data[key] = value
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def scheduled(skill: str, agent: str | None = None) -> tuple[bool, str]:
    """A scheduled run (`oknos run <skill>`), recorded as a job too so the Koç screen lists it."""
    by_skill = {a.skill: a.id for a in actions.ACTIONS.values() if a.kind == "agent" and a.catalogue}
    job = None
    if skill in by_skill:
        job = create(by_skill[skill], None, origin="schedule")
        job |= {"state": "running", "started": db.now(), "pid": os.getpid()}
        save(job)
    agent = agent or scheduling.runs_agent(None, scheduled=True)  # Antigravity only when asked for by name
    res = scheduling.execute(skill, agent, text=scheduling.prompt(skill, lang=_lang()), job=job["id"] if job else None,
                             on_start=(lambda log, offset: _note(job, log, offset)) if job else None, origin="schedule")
    if job:
        text, links = _links(res["summary"])
        job |= {"state": "ok" if res["ok"] else "failed", "finished": db.now(), "summary": text, "links": links,
                "log": res["log"], "offset": res["offset"], "minutes": res.get("minutes"), "agent": res.get("agent"),
                "error": None if res["ok"] else _why(res["detail"]), "detail": res["detail"], **_agy_facts(res)}
        save(job)
    return res["ok"], res["detail"]
