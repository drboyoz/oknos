# Oknos in Docker

The web app only: no agent (coach) and no local speech recognition (faster-whisper) inside the container.
Your record lives in `./data` next to the compose file, so the container can be rebuilt freely.

## First run

```
git clone -b docker https://github.com/drboyoz/oknos
cd oknos
mkdir -p data cache          # create them yourself, so they belong to you and not to root
docker compose up -d --build
docker compose logs -f       # "Oknos is running" means it is up
```

Open `http://<server-ip>:8642` from any device on the home network, or over Tailscale at the server's tailnet address.

The container runs as uid 1000. If your user on the server has another uid (`id -u`), run
`sudo chown -R 1000:1000 data cache`.

## Update

```
git pull
docker compose up -d --build
```

To take in the original repository's changes: `git remote add upstream https://github.com/soulipaco/oknos`
(once), then `git pull upstream main` on this branch.

## Notes

- Do not forward port 8642 on the router: the app has no accounts or passwords.
- `OKNOS_HOST=0.0.0.0` (set in the Dockerfile) makes the server listen on every address inside the
  container. Outside Docker the default stays `127.0.0.1`.
- Voice keys, if you add any, go in `data/secrets.env` (see `docs/VOICE.md`).
