"""What the agent work costs: one line per agent run in learner/usage.jsonl, and the sums the app shows.

Every place Oknos starts an agent records here what the agent's own output said it spent:
- a run (scheduled, or tapped on the Coach screen, or offered in the chat): `scheduling.execute`;
- a chat turn: `chat.turn`;
- the voice chat keeps its own count (learner/voice-chat/usage.jsonl, minutes and Codex's meter), read in here.

What each agent reports, and so what a line holds:
- Claude Code (stream-json): its `result` event's usage (input, output, cache read, cache write), the models
  used and `total_cost_usd`. On a subscription (Pro, Max) nothing is billed per token: that dollar figure is what
  the same work would cost at API prices, so it is labelled "API-equivalent", never "spent".
- Codex (`--json`): tokens per turn (`turn.completed`), no price and no model. The dollar figure is our own
  estimate from OpenAI's API price for its default model (PRICES), labelled as one.
- Antigravity: the weekly quota left before and after (`agy -p /usage`), and the result's usage when it has one.
- GitHub Copilot: the AI credits spent (`--usage-output-file`; 1 credit = $0.01).
- OpenCode (`--format json`): each step's tokens and its cost in dollars (`step_finish`), OpenCode's own figure: 0 on
  its free models (basis "free") and on a plan's sign-in, a real price on a provider's API key.

Nothing here leaves the computer. A line never holds what the learner wrote or said, only sizes and costs.
"""
from __future__ import annotations

import json
import re
import statistics
from datetime import date, datetime, timedelta
from pathlib import Path

from . import db, paths

# API prices in US dollars per million tokens, for the estimates of agents that give no price of their own (Codex).
# From the official pricing pages, checked on the date given; see docs/AGENT-PLANS.md.
PRICES: dict[str, dict] = {
    # OpenAI's API price for gpt-6.1-sol, the model Codex's CLI page shows (short context), from
    # https://developers.openai.com/api/docs/pricing, checked 2026-12-06. Codex does not say which model it used.
    "codex-default": {"in": 2.0, "cached": 0.10, "out": 10.0, "label": "gpt-6.1-sol"},
}
CREDIT_USD = 0.01          # GitHub Copilot: 1 AI credit = $0.01
VOICE_USD_PER_MINUTE = 0.05  # OpenAI: Codex voice uses the Codex budget at $0.05 a minute

KINDS = ("daily-prep", "watch", "coach", "mark", "capture", "plan", "mock-exam", "podcast", "tutor", "level-test",
         "official-papers", "chat", "voice")
BASIS = {"claude": "api", "codex": "estimate", "copilot": "credits", "antigravity": "quota", "opencode": "opencode"}


def log_path() -> Path:
    return paths.learner_dir() / "usage.jsonl"


# ---------- reading an agent's output ----------

def _int(x) -> int:
    try:
        return int(x or 0)
    except (TypeError, ValueError):
        return 0


def measure(events: list[dict], agent: str | None) -> dict:
    """What an agent's own events say a run (or a chat turn) spent: tokens in/out/cached, the model, a price."""
    tok = {"in": 0, "out": 0, "cache_read": 0, "cache_write": 0}
    out: dict = {"tokens": tok}
    cost, models, seen, turns = 0.0, {}, False, 0
    for ev in events:
        if not isinstance(ev, dict):
            continue
        kind = ev.get("type")
        if kind == "result" and isinstance(ev.get("usage"), dict):  # Claude Code
            u = ev["usage"]
            tok["in"] += _int(u.get("input_tokens"))
            tok["out"] += _int(u.get("output_tokens"))
            tok["cache_read"] += _int(u.get("cache_read_input_tokens"))
            tok["cache_write"] += _int(u.get("cache_creation_input_tokens"))
            if isinstance(ev.get("total_cost_usd"), (int, float)):
                cost += float(ev["total_cost_usd"])
                out["cost_basis"] = "api"
            turns += _int(ev.get("num_turns"))
            if isinstance(ev.get("duration_ms"), (int, float)):
                out["seconds"] = round(out.get("seconds", 0) + ev["duration_ms"] / 1000)
            for name, m in (ev.get("modelUsage") or {}).items():
                if isinstance(m, dict):
                    models[name] = models.get(name, 0.0) + float(m.get("costUSD") or 0)
            seen = True
        elif kind == "turn.completed" and isinstance(ev.get("usage"), dict):  # Codex: input includes the cached part
            u = ev["usage"]
            cached = _int(u.get("cached_input_tokens"))
            tok["in"] += max(_int(u.get("input_tokens")) - cached, 0)
            tok["cache_read"] += cached
            tok["out"] += _int(u.get("output_tokens"))
            turns += 1
            seen = True
        elif kind == "step_finish" and isinstance((ev.get("part") or {}).get("tokens"), dict):  # OpenCode, per step
            part = ev["part"]
            t = part["tokens"]
            cache = t.get("cache") if isinstance(t.get("cache"), dict) else {}
            tok["in"] += _int(t.get("input"))
            tok["out"] += _int(t.get("output")) + _int(t.get("reasoning"))
            tok["cache_read"] += _int(cache.get("read"))
            tok["cache_write"] += _int(cache.get("write"))
            if isinstance(part.get("cost"), (int, float)):
                cost += float(part["cost"])
            turns += 1
            seen = True
        elif ev.get("event") == "result" and isinstance((ev.get("result") or {}).get("usage"), dict):  # Antigravity
            u = ev["result"]["usage"]
            for key, val in u.items():
                k = key.lower()
                if not isinstance(val, (int, float)) or "total" in k:
                    continue
                if "cache" in k or "cached" in k:
                    tok["cache_read"] += int(val)
                elif "input" in k or "prompt" in k:
                    tok["in"] += int(val)
                elif "output" in k or "candidate" in k or "response" in k:
                    tok["out"] += int(val)
            seen = True
        if isinstance(ev.get("model"), str) and ev["model"]:   # Codex, Copilot or Antigravity naming its model
            models.setdefault(ev["model"], 0.0)
        data = ev.get("data") if isinstance(ev.get("data"), dict) else {}
        for key in ("model", "selectedModel"):
            if isinstance(data.get(key), str) and data[key]:
                models.setdefault(data[key], 0.0)
    if models:
        out["model"] = _model_name(max(models, key=lambda m: models[m]))
        if len(models) > 1:
            out["models"] = sorted(_model_name(m) for m in models)
    if turns:
        out["turns"] = turns
    if cost:
        out["usd"] = round(cost, 4)
    if agent == "opencode" and seen:   # its own figure: 0 on a free model and on a plan's sign-in
        out["usd"] = round(cost, 4)
        out["cost_basis"] = "opencode"
    elif not cost and agent == "codex" and seen:
        out["usd"] = estimate_codex(tok)
        out["cost_basis"] = "estimate"
    out["measured"] = seen
    return out


def _model_name(raw: str) -> str:
    return re.sub(r"-\d{8}$", "", raw)   # claude-haiku-4-5-20251001 → claude-haiku-4-5


def estimate_codex(tok: dict) -> float:
    p = PRICES["codex-default"]
    return round((tok.get("in", 0) * p["in"] + tok.get("cache_read", 0) * p["cached"] + tok.get("out", 0) * p["out"]) / 1e6, 4)


# ---------- writing a line ----------

def record(what: str, agent: str | None, *, origin: str | None = None, ok: bool = True, seconds: float | None = None,
           measured: dict | None = None, credits: float | None = None, quota_before=None, quota_after=None,
           run_id: str | None = None, when: str | None = None, extra: dict | None = None) -> dict | None:
    """Append one line. Never raises: the count is a help, never a reason for a run or a chat to fail."""
    m = dict(measured or {})
    row = {"id": run_id or f"{what}-{db.current().strftime('%Y%m%d%H%M%S%f')}", "when": when or db.now(),
           "what": what, "origin": origin, "agent": agent, "model": m.get("model"), "ok": bool(ok),
           "seconds": round(seconds) if seconds is not None else m.get("seconds"), "turns": m.get("turns"),
           "tokens": m.get("tokens") if m.get("measured") else None, "usd": m.get("usd"),
           "basis": m.get("cost_basis") or BASIS.get(agent or "")}
    if m.get("models"):
        row["models"] = m["models"]
    if credits is not None:
        row["credits"] = credits
        row["usd"] = round(credits * CREDIT_USD, 4)
        row["basis"] = "credits"
    if quota_before is not None or quota_after is not None:
        row["quota_before"], row["quota_after"] = quota_before, quota_after
    if extra:
        row.update(extra)
    row = {k: v for k, v in row.items() if v is not None}
    try:
        log_path().parent.mkdir(parents=True, exist_ok=True)
        with log_path().open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        return None
    return row


def rows() -> list[dict]:
    try:
        lines = log_path().read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict) and row.get("what"):
            out.append(row)
    return out


# ---------- what was spent before this count began (2026-12-06) ----------

HEADER = re.compile(r"^--- (\S+) (\S+)(?: with (\S+))?(?: \(job ([\w-]+)\))? ---$")


def _segments(log_file: Path) -> list[dict]:
    """A run log holds one run after another, each after a `--- <time> <skill> with <agent> (job <id>) ---` line."""
    out: list[dict] = []
    try:
        data = log_file.read_bytes()
    except OSError:
        return out
    pos = 0
    for raw in data.splitlines(keepends=True):
        line = raw.decode("utf-8", "replace").strip()
        head = HEADER.match(line) if line.startswith("--- ") else None
        if head:
            out.append({"when": head.group(1), "skill": head.group(2), "agent": head.group(3),
                        "job": head.group(4), "offset": pos + len(raw), "events": []})
        elif out and line.startswith("{"):
            try:
                out[-1]["events"].append(json.loads(line))
            except json.JSONDecodeError:
                pass
        pos += len(raw)
    return out


def _runs_log() -> list[dict]:
    """learner/coach/runs.log: `<time> <skill> ok|failed exit=… <m>min log=…`."""
    try:
        lines = (paths.learner_dir() / "coach" / "runs.log").read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        m = re.match(r"^(\S+) (\S+) (ok|failed) .*?([\d.]+)min log=(\S+)", line)
        if m:
            out.append({"when": m.group(1), "skill": m.group(2), "ok": m.group(3) == "ok",
                        "minutes": float(m.group(4)), "log": m.group(5)})
    return out


def _jobs() -> dict[str, dict]:
    folder = paths.learner_dir() / "coach" / "jobs"
    out = {}
    for p in folder.glob("*.json") if folder.is_dir() else []:
        try:
            j = json.loads(p.read_text(encoding="utf-8"))
            out[j["id"]] = j
        except (OSError, json.JSONDecodeError, KeyError, TypeError):
            continue
    return out


def backfill() -> int:
    """Add the runs already on disk (the run logs, runs.log, the job files) that have no line yet. A run whose log
    holds Claude Code's result gets its real figures; an older run logged as plain text gets its minutes only, and
    a cost estimated from the measured runs of the same skill (marked "estimate": "minutes"). Returns how many."""
    have = {r.get("id") for r in rows()}
    jobs = _jobs()
    by_log: dict[str, list[dict]] = {}
    for r in _runs_log():
        by_log.setdefault(r["log"], []).append(r)
    found = []
    logs = paths.log_dir() / "runs"
    for f in sorted(logs.glob("*.log")) if logs.is_dir() else []:
        rel = f.relative_to(paths.learner_dir()).as_posix()
        for seg in _segments(f):
            if seg["skill"] not in KINDS:
                continue
            rid = seg["job"] or f"log:{f.name}:{seg['offset']}"
            if rid in have:
                continue
            job = jobs.get(seg["job"] or "", {})
            agent = seg["agent"] or job.get("agent") or "claude"   # before 2026-12-02 runs were Claude Code only
            m = measure(seg["events"], agent)
            done = next((r for r in by_log.get(rel, []) if r["skill"] == seg["skill"] and r["when"] >= seg["when"]), None)
            if done:
                by_log[rel].remove(done)
            if not m["measured"] and not done and not job:
                continue   # a run that never got going (the agent missing, another run holding the lock)
            seconds = m.get("seconds") or (done["minutes"] * 60 if done else (job.get("minutes") or 0) * 60) or None
            found.append({"id": rid, "when": seg["when"], "what": seg["skill"], "agent": agent, "m": m,
                          "seconds": seconds, "ok": done["ok"] if done else job.get("state") == "ok",
                          "origin": job.get("origin") or ("schedule" if seg["when"][11:16] in ("18:30", "18:00") else None),
                          "credits": job.get("credits"), "qb": job.get("quota_before"), "qa": job.get("quota_after")})
    # Dollars a minute of each skill, from the measured runs, for the runs logged as plain text.
    rate: dict[str, list[float]] = {}
    for r in [*rows(), *({"what": x["what"], "usd": x["m"].get("usd"), "seconds": x["seconds"], "agent": x["agent"]}
                         for x in found)]:
        if r.get("agent") == "claude" and r.get("usd") and r.get("seconds") and not r.get("estimate"):
            rate.setdefault(r["what"], []).append(r["usd"] / (r["seconds"] / 60))
    every = [v for vals in rate.values() for v in vals]
    for x in found:
        extra = {"backfill": True}
        if not x["m"]["measured"] and x["seconds"] and x["agent"] == "claude":
            per_min = statistics.median(rate.get(x["what"]) or every) if (rate.get(x["what"]) or every) else None
            if per_min:
                x["m"]["usd"] = round(per_min * x["seconds"] / 60, 2)
                x["m"]["cost_basis"] = "api"
                extra["estimate"] = "minutes"
        record(x["what"], x["agent"], origin=x["origin"], ok=x["ok"], seconds=x["seconds"], measured=x["m"],
               credits=x["credits"], quota_before=x["qb"], quota_after=x["qa"], run_id=x["id"], when=x["when"],
               extra=extra)
    return len(found)


# ---------- the sums the app shows ----------

def _when(row: dict) -> datetime | None:
    try:
        return datetime.fromisoformat(str(row.get("when")))
    except ValueError:
        return None


def _voice_rows() -> list[dict]:
    """The voice chat's own count, as lines of this log (Codex, priced at OpenAI's $0.05 a minute)."""
    try:
        lines = (paths.learner_dir() / "voice-chat" / "usage.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            v = json.loads(line)
        except json.JSONDecodeError:
            continue
        minutes = float(v.get("minutes") or 0)
        out.append({"id": f"voice-{v.get('thread')}-{v.get('date')}", "when": v.get("date"), "what": "voice",
                    "agent": "codex", "model": "realtime", "ok": True, "seconds": round(minutes * 60),
                    "usd": round(minutes * VOICE_USD_PER_MINUTE, 4), "basis": "voice",
                    "quota_before": v.get("before"), "quota_after": v.get("after")})
    return out


def _sum(rs: list[dict]) -> dict:
    tok = {"in": 0, "out": 0, "cache_read": 0, "cache_write": 0}
    usd, credits, seconds, estimated = 0.0, 0.0, 0, 0
    for r in rs:
        for k in tok:
            tok[k] += _int((r.get("tokens") or {}).get(k))
        usd += float(r.get("usd") or 0)
        credits += float(r.get("credits") or 0)
        seconds += _int(r.get("seconds"))
        estimated += 1 if r.get("estimate") else 0
    return {"runs": len(rs), "usd": round(usd, 2), "credits": round(credits, 2), "minutes": round(seconds / 60, 1),
            "tokens": tok, "estimated": estimated}


def summary(today: date | None = None, *, fill: bool = True) -> dict:
    """Per day (the last 14), per week (the last 8, from Monday), by kind of work and by agent and model, and the
    totals: this week, the last 30 days, and everything counted so far."""
    if fill:
        try:
            backfill()
        except OSError:
            pass
    today = today or db.today()
    rs = [r for r in [*rows(), *_voice_rows()] if _when(r)]
    rs.sort(key=lambda r: _when(r))
    for r in rs:
        r["_day"] = _when(r).date()
    monday = today - timedelta(days=today.weekday())
    days = []
    for i in range(13, -1, -1):
        d = today - timedelta(days=i)
        days.append({"date": d.isoformat(), **_sum([r for r in rs if r["_day"] == d])})
    weeks = []
    for i in range(7, -1, -1):
        start = monday - timedelta(weeks=i)
        weeks.append({"week": start.isoformat(),
                      **_sum([r for r in rs if start <= r["_day"] < start + timedelta(days=7)])})

    def group(key) -> list[dict]:
        groups: dict = {}
        for r in rs:
            groups.setdefault(key(r), []).append(r)
        out = []
        for k, members in groups.items():
            s = _sum(members)
            n = len(members)
            out.append({"key": list(k) if isinstance(k, tuple) else k, **s,
                        "avg_usd": round(s["usd"] / n, 2) if n else 0, "avg_minutes": round(s["minutes"] / n, 1) if n else 0,
                        "basis": sorted({m.get("basis") for m in members if m.get("basis")})})
        return sorted(out, key=lambda g: (-g["usd"], -g["runs"]))

    first = rs[0]["_day"].isoformat() if rs else None
    measured = [r for r in rs if r.get("tokens")]
    span = max((today - rs[0]["_day"]).days + 1, 1) if rs else 0
    total = _sum(rs)
    return {
        "first": first, "measured_from": measured[0]["_day"].isoformat() if measured else None, "days_counted": span,
        "totals": {"week": _sum([r for r in rs if r["_day"] >= monday]),
                   "month": _sum([r for r in rs if r["_day"] > today - timedelta(days=30)]),
                   "all": total},
        "per_day_usd": round(total["usd"] / span, 2) if span else 0,
        "days": days, "weeks": weeks,
        "by_kind": group(lambda r: r["what"]),
        "by_agent": group(lambda r: (r.get("agent") or "?", r.get("model") or "")),
        "recent": [{k: v for k, v in r.items() if not k.startswith("_")} for r in rs[-12:][::-1]],
    }
