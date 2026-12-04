# Oknos in a container: the web app on a home server, a NAS or a Raspberry Pi (docs/DOCKER.md).
# The app alone: no agent (coach, chat) and no local speech recognition inside the container.
# Based on the Docker setup of the drboyoz/oknos fork. The public demo has its own image
# (deploy/demo/Dockerfile); .dockerignore keeps learner/ and content/private/ out of both.
FROM python:3.12-slim

# ffmpeg joins podcast audio (`oknos podcast render`); tzdata lets TZ set the day a study day ends.
RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg tzdata \
 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv

# The learner's record lives in /data (a volume), never in the image. OKNOS_HOST=0.0.0.0 lets the
# port Docker publishes reach the app; which addresses outside may connect is the compose file's
# `ports` line (this computer only, by default).
ENV UV_CACHE_DIR=/tmp/uv-cache \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONUTF8=1 \
    PYTHONIOENCODING=utf-8 \
    OKNOS_HOST=0.0.0.0 \
    OKNOS_LEARNER_DIR=/data \
    TZ=Europe/Athens

RUN useradd --uid 1000 --create-home oknos \
 && mkdir -p /app/.cache /data \
 && chown -R oknos:oknos /app /data
USER oknos
WORKDIR /app

# The dependencies first, so a change to the content or the code does not reinstall them.
COPY --chown=oknos:oknos pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY --chown=oknos:oknos . .
RUN uv sync --frozen --no-dev && rm -rf /tmp/uv-cache

LABEL org.opencontainers.image.title="Oknos" \
      org.opencontainers.image.description="A local-first Greek learning app: the web app, for a home server." \
      org.opencontainers.image.source="https://github.com/soulipaco/oknos" \
      org.opencontainers.image.licenses="MIT AND CC-BY-SA-4.0"

# A named volume starts as a copy of these folders, so it belongs to the oknos user from the start.
VOLUME ["/data", "/app/.cache"]
EXPOSE 8642

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
  CMD ["/app/.venv/bin/python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8642/health', timeout=4)"]

CMD ["/app/.venv/bin/oknos", "start", "--foreground", "--no-browser", "--port", "8642"]
