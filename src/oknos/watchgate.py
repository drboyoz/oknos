"""The scheduled exam-dates check runs its agent only when an official page changed (2026-12-06).

The weekly `watch` run read the official exam and course pages with the agent (about $4 API-equivalent a run on
Opus) and found nothing new in 3 runs of 3: the pages change a few times a year. Now a scheduled run first fetches
those pages itself, keeps a fingerprint of their text (and of the PDF links on them), and starts the agent only
when one changed, the first time, or when the last full check is older than FORCE_DAYS, so a fingerprint that
misses something cannot hide an announcement for long. A check the learner taps in the app always runs.

Reading the dates out of the pages without an agent (Greek text, PDFs, tables) stays the agent's work: it is
fragile, and a date must only ever be written when a page says it (the watch skill's rule).

The fingerprints are in learner/coach/watch-fingerprints.json. Deleting that file makes the next run a full one;
`runs.watch_gate: false` in profile.json turns the gate off (the rollback switch).
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

from . import coachfiles, db, paths

FORCE_DAYS = 35
TIMEOUT_S = 30
USER_AGENT = "Mozilla/5.0 (compatible; Oknos exam-date check)"


def state_file() -> Path:
    return coachfiles.coach_dir() / "watch-fingerprints.json"


def sources() -> list[str]:
    """Every page the watch skill reads: each exam blueprint's `watch` urls and exams/watch-sources.json."""
    urls: list[str] = []
    folder = paths.REPO_ROOT / "exams"
    for f in sorted(folder.glob("*.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        blocks = [data.get("watch")] if isinstance(data.get("watch"), dict) else []
        blocks += [s for s in data.get("sources") or [] if isinstance(s, dict)]
        for b in blocks:
            urls += [u for u in b.get("urls") or [] if isinstance(u, str) and u not in urls]
    return urls


def text_of(raw: str) -> str:
    """A page's visible text and its PDF links, without scripts, styles, tags or spacing (what changes with an
    announcement, not with a session cookie)."""
    pdfs = sorted(set(re.findall(r'href=["\']([^"\']+\.pdf)["\']', raw, flags=re.I)))
    raw = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", raw)
    raw = re.sub(r"(?s)<!--.*?-->", " ", raw)
    text = html.unescape(re.sub(r"(?s)<[^>]+>", " ", raw))
    text = " ".join(text.split())
    return text + "\nPDF:" + "\n".join(pdfs)


def fingerprint(url: str) -> str | None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
            raw = r.read(4_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")
    except Exception:  # noqa: BLE001 - an unreachable page is not a change; the agent would not reach it either
        return None
    return hashlib.sha256(text_of(raw).encode("utf-8")).hexdigest()


def _read() -> dict:
    try:
        data = json.loads(state_file().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _write(data: dict) -> None:
    state_file().parent.mkdir(parents=True, exist_ok=True)
    state_file().write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def _enabled() -> bool:
    try:
        profile = json.loads(paths.profile_path().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return True
    runs = profile.get("runs") if isinstance(profile, dict) else None
    return not (isinstance(runs, dict) and runs.get("watch_gate") is False)


def should_run(log) -> tuple[bool, str]:
    """Whether the scheduled check needs its agent. Returns (run, why)."""
    if not _enabled():
        return True, "the gate is off (runs.watch_gate)"
    state = _read()
    now = db.current()
    seen = {url: fingerprint(url) for url in sources()}
    state["pending"] = {u: h for u, h in seen.items() if h}
    state["checked_at"] = db.now()
    _write(state)
    unreachable = [u for u, h in seen.items() if not h]
    log.write(f"[watch gate] {len(seen) - len(unreachable)} of {len(seen)} pages fetched"
              + (f"; unreachable: {', '.join(unreachable)}" if unreachable else "") + "\n")
    last = state.get("last_full_run")
    if not state.get("pages") or not last:
        return True, "first check"
    try:
        if now - datetime.fromisoformat(last) > timedelta(days=FORCE_DAYS):
            return True, f"the last full check was more than {FORCE_DAYS} days ago"
    except ValueError:
        return True, "first check"
    changed = [u for u, h in state["pending"].items() if state["pages"].get(u) != h]
    if changed:
        log.write("[watch gate] changed: " + ", ".join(changed) + "\n")
        return True, "changed: " + ", ".join(changed)
    return False, f"no official page changed since {last[:10]}"


def remember() -> None:
    """After a full check: the pages as it saw them become the ones to compare against."""
    state = _read()
    pending = state.pop("pending", None)
    if pending is None:
        pending = {u: h for u in sources() if (h := fingerprint(u))}
    state["pages"] = {**(state.get("pages") or {}), **pending}
    state["last_full_run"] = db.now()
    _write(state)
