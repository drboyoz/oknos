"""Settings → Keys: the learner adds, tests and removes their own service keys from the app.

The keys live in learner/secrets.env (gitignored, read again on every use by voice.secrets(), so a
saved key works at once). The app writes that file here, keeping every other line and comment, through
a temporary file and a rename, so a crash never leaves half a file. A value is never sent back to the
browser: only whether it is set, where from, and its last four characters. A key set in the
environment wins over the file, and the row says so.

Test makes the cheapest call that proves the key works with its own service (listing voices or models:
free), and reports ok or the service's own reason. The key goes only to its service, in a header,
never in a URL, and is never logged.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import urllib.error
import urllib.request
from typing import Any

from oknos import voice

KEY_NAMES = voice.KEY_NAMES
VALUE_MAX = 400
_KEY_VALUE = re.compile(r"^[\x21-\x7e]{8,%d}$" % VALUE_MAX)  # printable ASCII, no spaces
_REGION = re.compile(r"^[a-z0-9]{3,40}$")

# The service each key belongs to (the help lines and links are in the UI's strings).
SERVICE = {
    "GOOGLE_TTS_API_KEY": "google",
    "AZURE_SPEECH_KEY": "azure",
    "AZURE_SPEECH_REGION": "azure",
    "OPENAI_API_KEY": "openai",
    "GEMINI_API_KEY": "gemini",
    "ELEVENLABS_API_KEY": "elevenlabs",
}


class Invalid(ValueError):
    """A key the app will not save; the message says why."""


# ---------- the file ----------

def _file_values() -> dict[str, str]:
    """The values set in learner/secrets.env itself (the environment left out)."""
    found: dict[str, str] = {}
    f = voice.secrets_path()
    if f.is_file():
        for line in f.read_text(encoding="utf-8-sig").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                name, value = line.split("=", 1)
                if value.strip():
                    found[name.strip()] = value.strip()
    return found


def _is_line_for(line: str, name: str) -> bool:
    return not line.lstrip().startswith("#") and "=" in line and line.split("=", 1)[0].strip() == name


def _write(lines: list[str]) -> None:
    """Write the file atomically, UTF-8, readable by this user only where the system allows it."""
    target = voice.secrets_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines).rstrip("\n") + "\n" if any(x.strip() for x in lines) else ""
    fd, tmp = tempfile.mkstemp(prefix=".secrets-", suffix=".tmp", dir=target.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as out:
            out.write(text)
        try:
            os.chmod(tmp, 0o600)
        except OSError:  # pragma: no cover - Windows keeps its own permissions
            pass
        os.replace(tmp, target)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _lines() -> list[str]:
    f = voice.secrets_path()
    return f.read_text(encoding="utf-8-sig").splitlines() if f.is_file() else []


def clean(name: str, value: Any) -> str:
    """The value to store, or Invalid. A pasted `NAME=value` line is taken as its value."""
    if name not in KEY_NAMES:
        raise Invalid("not a key the app knows")
    if not isinstance(value, str):
        raise Invalid("the key must be text")
    value = value.strip().strip('"\'').strip()
    if value.startswith(f"{name}="):
        value = value.split("=", 1)[1].strip().strip('"\'').strip()
    if name == "AZURE_SPEECH_REGION":
        value = value.lower().replace(" ", "")
        if not _REGION.match(value):
            raise Invalid("a region is one word of letters and digits, such as westeurope")
        return value
    if not _KEY_VALUE.match(value):
        raise Invalid("a key is 8 to 400 letters, digits or signs, with no spaces")
    return value


def save(name: str, value: Any) -> None:
    """Set one key in learner/secrets.env: its line replaced in place, or added at the end."""
    value = clean(name, value)
    out, done = [], False
    for line in _lines():
        if _is_line_for(line, name):
            if not done:
                out.append(f"{name}={value}")
                done = True
            continue  # a second line for the same key would only confuse: dropped
        out.append(line)
    if not done:
        out.append(f"{name}={value}")
    _write(out)


def remove(name: str) -> None:
    """Remove one key's lines from learner/secrets.env; comments and other keys stay."""
    if name not in KEY_NAMES:
        raise Invalid("not a key the app knows")
    lines = _lines()
    kept = [line for line in lines if not _is_line_for(line, name)]
    if kept != lines:
        _write(kept)


# ---------- what the screen shows ----------

def rows() -> list[dict]:
    """One row per key: set or not, from where, and the last four characters. Never the value."""
    in_file = _file_values()
    out = []
    for name in KEY_NAMES:
        env = os.environ.get(name) or ""
        value = env or in_file.get(name, "")
        out.append({
            "name": name,
            "service": SERVICE[name],
            "set": bool(value),
            "source": "env" if env else "file" if value else None,
            "in_file": name in in_file,  # also in the file, but the environment wins
            "last4": _last4(name, value),
            "testable": True,
        })
    return out


def _last4(name: str, value: str) -> str | None:
    if not value:
        return None
    if name == "AZURE_SPEECH_REGION":
        return value  # a region is no secret: shown whole
    return value[-4:] if len(value) >= 12 else None


# ---------- testing a key ----------

def _call(url: str, headers: dict[str, str], timeout: float = 15) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": voice.USER_AGENT, **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return res.status, res.read()
    except urllib.error.HTTPError as e:
        try:
            body = e.read()
        except Exception:
            body = b""
        return e.code, body


def _reason(body: bytes, secret: str) -> str:
    """The service's own words for a refusal, short, with the key itself never repeated."""
    text = ""
    try:
        data = json.loads(body.decode("utf-8", "replace"))
        err = data.get("error", data.get("detail", data)) if isinstance(data, dict) else data
        if isinstance(err, dict):
            text = str(err.get("message") or err.get("status") or err.get("code") or "")
        elif isinstance(err, str):
            text = err
    except (ValueError, AttributeError):
        text = body.decode("utf-8", "replace")
    text = " ".join(text.split())
    if secret:
        text = text.replace(secret, "…")
    return text[:240]


def test(name: str) -> dict:
    """Prove a key works with its own service, with the cheapest call there is (a free listing).

    {"ok": bool, "code": a short word for the UI, "detail": the service's reason or a fact}."""
    if name not in KEY_NAMES:
        raise Invalid("not a key the app knows")
    keys = voice.secrets()
    service = SERVICE[name]
    if service == "azure":
        key, region = keys.get("AZURE_SPEECH_KEY", ""), keys.get("AZURE_SPEECH_REGION", "")
        if not key or not region:
            return {"ok": False, "code": "azure_pair", "detail": ""}
        status, body = _call(f"https://{region}.tts.speech.microsoft.com/cognitiveservices/voices/list",
                             {"Ocp-Apim-Subscription-Key": key})
        return _verdict(status, body, key, ok_detail=_count(body, "el-GR", "Locale"))
    value = keys.get(name, "")
    if not value:
        return {"ok": False, "code": "missing", "detail": ""}
    if service == "google":
        status, body = _call("https://texttospeech.googleapis.com/v1/voices?languageCode=el-GR",
                             {"X-Goog-Api-Key": value})
        return _verdict(status, body, value)
    if service == "gemini":
        status, body = _call("https://generativelanguage.googleapis.com/v1beta/models?pageSize=1",
                             {"X-Goog-Api-Key": value})
        return _verdict(status, body, value)
    if service == "openai":
        status, body = _call("https://api.openai.com/v1/models", {"Authorization": f"Bearer {value}"})
        if status == 403:  # a restricted key (Audio only) may not list models: it is still a real key
            return {"ok": True, "code": "ok_restricted", "detail": ""}
        return _verdict(status, body, value)
    if service == "elevenlabs":
        status, body = _call("https://api.elevenlabs.io/v1/user/subscription", {"xi-api-key": value})
        detail = ""
        if status == 200:
            try:
                sub = json.loads(body)
                detail = str(int(sub["character_limit"]) - int(sub["character_count"]))
                return {"ok": True, "code": "ok_credits", "detail": detail}
            except (ValueError, KeyError, TypeError):
                pass
        return _verdict(status, body, value)
    return {"ok": False, "code": "no_test", "detail": ""}  # pragma: no cover - every service has one


def _count(body: bytes, locale: str, field: str) -> str:
    try:
        return str(sum(1 for v in json.loads(body) if v.get(field) == locale))
    except (ValueError, TypeError, AttributeError):
        return ""


def _verdict(status: int, body: bytes, secret: str, ok_detail: str = "") -> dict:
    if 200 <= status < 300:
        return {"ok": True, "code": "ok", "detail": ok_detail}
    if status == 0:
        return {"ok": False, "code": "offline", "detail": ""}
    reason = _reason(body, secret) or _PLAIN.get(status, "")  # Azure refuses with no words at all
    return {"ok": False, "code": "refused", "detail": f"{status}: {reason}".rstrip(": ")}


_PLAIN = {401: "the key was not accepted", 403: "the key may not do this",
          404: "not found (is the region right?)", 429: "too many requests, or no credit left"}


def safe_test(name: str) -> dict:
    """test(), with a network failure reported as such instead of raised."""
    try:
        return test(name)
    except Invalid:
        raise
    except (urllib.error.URLError, OSError, TimeoutError) as e:
        reason = getattr(e, "reason", e)
        return {"ok": False, "code": "offline", "detail": str(reason)[:200]}
