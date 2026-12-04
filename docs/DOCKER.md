# Oknos in Docker

Docker runs Oknos as one ready-made box (a *container*), with nothing else to install: no uv, no Python.
It suits a computer that is always on: a home server, a NAS, a Raspberry Pi. You then study from your
laptop, tablet or phone in the browser. On your own laptop the usual way (the README's Quick start) is
simpler and gives you more.

**What the container holds:** the whole web app, as in the README's "Without an agent": the book with its
voice, the daily practice, the pictures, the podcasts, the films, the exam practice, Progress and Settings.
**What it leaves out:** the agent. The coach, the chat and the Coach screen's runs need Claude Code, Codex or
another agent signed in on the same computer, and the container has none. Run the agent on a computer that
has the code (the usual install), or study in the container and coach elsewhere. It also leaves out ffmpeg,
which would more than double its size: the recorded voice and the 26 podcast episodes play without it, and only
making a new episode or a Gemini voice clip needs it ("Building it yourself" below adds it).

The image is built from this repository for every release and published as `ghcr.io/soulipaco/oknos`, for
ordinary PCs and servers (amd64) and for ARM boards (arm64). The idea and the first version came from
[drboyoz](https://github.com/drboyoz)'s fork.

## First start

You need Docker: Docker Desktop on Windows or a Mac, or Docker Engine with the compose plugin on Linux.

1. Make a folder, for example `oknos`, and put [`compose.yaml`](../compose.yaml) in it (from this repository,
   or download it: `curl -fsSLO https://raw.githubusercontent.com/soulipaco/oknos/main/compose.yaml`).
2. In that folder:
   ```
   docker compose up -d
   ```
   The first time it downloads the image (about 600 MB on disk: the recorded voice, podcasts and pictures
   are inside). Then the app is at `http://127.0.0.1:8642`.

`docker compose logs -f` shows what it is doing; `docker compose ps` says `healthy` once it answers.

## Opening it from your other devices

The app has **no accounts and no passwords**: whoever can reach its address can use it and read your record.
So `compose.yaml` opens it on the computer it runs on only (`127.0.0.1:8642:8642`). Two ways to go wider:

- **The devices of your home network.** In `compose.yaml` change the line to `"8642:8642"` and run
  `docker compose up -d` again; then open `http://<the server's address>:8642`. Never forward this port on
  your router, and don't do this on a network you share with people you don't know.
  The app answers to an address (`http://192.168.1.20:8642`) as it is. If you open it by a name instead, such
  as `http://nas.local:8642`, add the name to `compose.yaml` (`OKNOS_ALLOWED_HOSTS=nas.local`, the line is
  there to uncomment); by any name it does not know the app answers "403". That is on purpose: it is what stops
  a web page from reaching the app through DNS rebinding (`SECURITY.md`).
- **Your phone, anywhere: Tailscale** (`docs/HOSTING.md`). Install Tailscale on the server and on the phone,
  keep the line as it is, and on the server run `tailscale serve --bg 8642` once. The phone opens the address
  Tailscale gives it (`https://<server>.<your tailnet>.ts.net`). Only your own devices can reach it, and the
  traffic is encrypted. Never use Tailscale **Funnel**, which puts it on the internet.

## Your record

Your progress, settings, writing and recordings live in a Docker *volume* called `oknos-data`, not in the
container, so updating or removing the container keeps them. To make a copy:

```
docker run --rm -v oknos-data:/data -v "$PWD":/backup busybox tar czf /backup/oknos-data.tgz -C /data .
```

To move an existing record into Docker, copy the contents of your `learner/` folder into the volume (with
the container stopped):

```
docker compose down
docker run --rm -v oknos-data:/data -v /path/to/learner:/from busybox sh -c "cp -a /from/. /data/ && chown -R 1000:1000 /data"
docker compose up -d
```

Voice keys, if you use a voice service (`docs/VOICE.md`), go in `secrets.env` inside that volume, as they
would in `learner/`.

## Updating

```
docker compose pull
docker compose up -d
```

`latest` is the newest release. To stay on one, write its number instead, for example
`image: ghcr.io/soulipaco/oknos:0.5.0`; Settings → This computer shows which version runs.

## Building it yourself

With the code checked out, in its folder: swap `image:` for `build: .` in `compose.yaml` and run
`docker compose up -d --build`. To have ffmpeg in it, add under `build:` the line `args: {WITH_FFMPEG: "1"}`
(about 1.2 GB then). The image never holds `learner/`, `content/private/`, keys or the maintainer's own film
voices: `.dockerignore` follows `.gitignore`, so a local build holds what a fresh clone holds.

## Settings

- `TZ` in `compose.yaml`: your time zone, which says when a study day ends (`Europe/Athens`,
  `Europe/Istanbul`…).
- Inside the container the app listens on every address (`OKNOS_HOST=0.0.0.0`) and keeps its record in
  `/data` (`OKNOS_LEARNER_DIR`). Which addresses outside may connect is only the `ports` line above.
- The container runs as an ordinary user (uid 1000), never as root.

## For developers

The image is built in two stages, so uv stays out of it. `.github/workflows/docker.yml` builds it and starts it once on every pull request and push, and it
must answer `/health` with the version in `pyproject.toml` and keep its record in `/data`. A release tag
(`vX.Y.Z`) also publishes it for amd64 and arm64 as `X.Y.Z`, `X.Y` and `latest`. The first time, the
package is private: make it public once on GitHub (the repository → Packages → oknos → Package settings →
Change visibility). The public demo has its own image, `deploy/demo/Dockerfile`.

Tried on Windows 11 with Docker Desktop 4.101 (WSL 2) on 2026-12-04: the image built in about 1.5 minutes; the
compose file's container became healthy, kept its record in the volume across `down`/`up` and across a new
image, answered on 127.0.0.1 only (not from the home network's address), and the backup command above worked.
