"""The app answers only by names an attacker cannot point at this computer (src/oknos/hosts.py): DNS rebinding."""

import pytest
from fastapi.testclient import TestClient

from oknos import hosts, paths


@pytest.mark.parametrize("host", ["127.0.0.1:8642", "localhost:8642", "localhost", "[::1]:8642", "192.168.1.4:8642",
                                  "oknos.localhost", "laptop.tail1234.ts.net", "LAPTOP.TAIL1234.TS.NET."])
def test_its_own_names_are_answered(host):
    assert hosts.allowed(host)


@pytest.mark.parametrize("host", ["evil.example:8642", "127.0.0.1.evil.example", "localhost.evil.example",
                                  "ts.net.evil.example", "evilts.net", "nas.local", "", None])
def test_any_other_name_is_not(host):
    assert not hosts.allowed(host)


def test_a_name_of_ones_own_can_be_added(monkeypatch):
    monkeypatch.setenv("OKNOS_ALLOWED_HOSTS", "nas.local, *.home.lan")
    assert hosts.allowed("nas.local:8642") and hosts.allowed("pi.home.lan") and not hosts.allowed("home.lan.evil.example")
    assert not hosts.allowed("other.local")


def test_a_rebound_page_is_refused_on_every_path(client):
    """A page served by evil.example whose DNS now answers 127.0.0.1: same origin as far as the browser knows."""
    rebound = {"Host": "evil.example:8642", "Origin": "http://evil.example:8642"}
    for method, path, body in [("get", "/health", None), ("get", "/", None), ("get", "/api/home", None),
                               ("get", "/api/chat/threads", None), ("get", "/api/settings/keys", None),
                               ("post", "/api/chat", {"message": "hi"}),
                               ("post", "/api/settings/keys/GOOGLE_TTS_API_KEY", {"value": "x" * 30})]:
        r = getattr(client, method)(path, headers=rebound, **({"json": body} if body else {}))
        assert r.status_code == 403, (path, r.status_code)
        assert "127.0.0.1" in r.text and "learner" not in r.text
    assert client.get("/health").status_code == 200   # the app's own address still works


def test_the_public_demo_answers_on_its_own_name(learner, monkeypatch):
    from oknos.server import create_app

    monkeypatch.setattr(paths, "DEMO", True)
    with TestClient(create_app(), base_url="https://oknos-demo.onrender.com") as c:
        assert c.get("/health").status_code == 200


def test_another_sites_page_cannot_change_anything(client):
    """No rebinding: a page on evil.example posts to the app's own address. The browser sends the page's Origin."""
    foreign = {"Origin": "https://evil.example"}
    for path in ("/api/reload", "/api/films/welcome", "/api/mock-runs/1/abandon", "/api/session/1/end"):
        r = client.post(path, headers=foreign)
        assert r.status_code == 403 and "own page" in r.text, path
    assert client.post("/api/reload", headers={"Origin": "null"}).status_code == 403   # a sandboxed frame, a file
    assert client.get("/health", headers=foreign).status_code == 200                  # reading is the browser's to stop
    own = {"Origin": "http://127.0.0.1:8642"}
    assert client.post("/api/reload", headers=own).status_code == 200
    assert client.post("/api/reload").status_code == 200        # the oknos command line sends no Origin
