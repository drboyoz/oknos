"""Which names the app answers to: a guard against DNS rebinding.

The app has no accounts or passwords; what keeps a web page from reaching it is that it listens on this computer
only. DNS rebinding gets round that: a page on a site the attacker owns asks for its own name again, and the
attacker's DNS now answers 127.0.0.1. The browser then treats the app as that site, so the page can read the
learner's record, start the chat's agent or write a key, and an Origin check does not help (the page's origin
and the Host header are the same name). The defence is to answer only requests whose Host is a name an attacker
cannot point at this computer:

- an IP address (127.0.0.1, ::1, or a home network's address when the app runs in Docker): rebinding needs a
  name, and an address is never one;
- localhost and *.localhost (browsers resolve these to this computer themselves);
- *.ts.net, the names Tailscale gives the devices of a tailnet (docs/HOSTING.md): only Tailscale answers for them;
- the names in OKNOS_ALLOWED_HOSTS (comma-separated; "*.example.lan" allows its subdomains), for a home server
  opened by a name of its own, such as nas.local (docs/DOCKER.md).

Anything else gets 403 before the app sees the request, for every path, page and file alike.

A page on another site can also make the browser send a request to the app's own address (no rebinding needed):
it cannot read the answer, but a POST still acts (abandon a mock exam, send a recording, reload). So a request
that changes something (any method but GET, HEAD and OPTIONS) is refused when the browser says it comes from
another page: an Origin header naming another host, or "null" (a sandboxed frame, a file). The app's own page
sends its own origin; the oknos command line and scripts send none.

The public demo (OKNOS_DEMO) answers on its own public name and holds no learner's data, so it skips both.
"""
from __future__ import annotations

import ipaddress

from . import paths

BUILT_IN_SUFFIXES = (".localhost", ".ts.net")


def host_name(header: str | None) -> str:
    """The name in a Host header, without the port, lower case ("[::1]:8642" -> "::1")."""
    value = (header or "").strip().lower()
    if value.startswith("["):  # an IPv6 address with a port
        return value[1:value.find("]")] if "]" in value else value
    if value.count(":") == 1:
        value = value.split(":", 1)[0]
    return value.rstrip(".")


def _is_ip(name: str) -> bool:
    try:
        ipaddress.ip_address(name)
        return True
    except ValueError:
        return False


def extra_names() -> list[str]:
    return [n.strip().lower().rstrip(".") for n in (paths.env("ALLOWED_HOSTS") or "").split(",") if n.strip()]


SAFE_METHODS = ("GET", "HEAD", "OPTIONS")


def same_origin(origin: str | None, host: str | None) -> bool:
    """Whether a request's Origin header is the app's own page (or absent: not sent by a browser page)."""
    if origin is None:
        return True
    return origin.strip().lower().split("://", 1)[-1].rstrip("/") == (host or "").strip().lower()


def allowed(header: str | None) -> bool:
    name = host_name(header)
    if not name:
        return False
    if _is_ip(name) or name == "localhost" or name.endswith(BUILT_IN_SUFFIXES):
        return True
    for extra in extra_names():
        if extra.startswith("*.") and name.endswith(extra[1:]):
            return True
        if name == extra:
            return True
    return False


class HostGuard:
    """ASGI middleware: refuses a request whose Host the app does not answer to, and a request that would change
    something (or a WebSocket) sent by another site's page."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket") or paths.DEMO:
            return await self.app(scope, receive, send)
        headers = {k: v.decode("latin-1") for k, v in scope.get("headers") or [] if k in (b"host", b"origin")}
        host, origin = headers.get(b"host"), headers.get(b"origin")
        if not allowed(host):
            text = ("Oknos answers only on this computer's own address (127.0.0.1 or localhost), a Tailscale name or "
                    "a name in OKNOS_ALLOWED_HOSTS. If you opened it by another name, see docs/DOCKER.md.\n")
        elif (scope["type"] == "websocket" or scope.get("method") not in SAFE_METHODS) and not same_origin(origin, host):
            text = "Only the app's own page may change something here.\n"
        else:
            return await self.app(scope, receive, send)
        if scope["type"] == "websocket":
            await send({"type": "websocket.close", "code": 1008})
            return
        body = text.encode()
        await send({"type": "http.response.start", "status": 403,
                    "headers": [(b"content-type", b"text/plain; charset=utf-8"),
                                (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body})
