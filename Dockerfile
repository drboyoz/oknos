# Oknos in a container: the web app on a home server, a NAS or a Raspberry Pi (docs/DOCKER.md).
# The app alone: no agent (coach, chat) and no local speech recognition inside the container.
# Based on the Docker setup of the drboyoz/oknos fork. The public demo has its own image
# (deploy/demo/Dockerfile); .dockerignore keeps learner/, content/private/ and keys out of both.
#
# ffmpeg is left out by default: it more than doubles the image (about 450 MB of libraries) and only
# rendering a podcast episode or a Gemini voice clip needs it; the shipped clips and episodes play without
# it. Build with it: docker build --build-arg WITH_FFMPEG=1 .

# ---- build: the dependencies into /app/.venv, with uv ----
FROM python:3.12-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never
WORKDIR /app
# The dependencies first, so a change to the content or the code does not reinstall them.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY . .
RUN uv sync --frozen --no-dev

# ---- the image: Python, the app and its .venv, no uv ----
FROM python:3.12-slim
ARG WITH_FFMPEG=0
# tzdata lets TZ set the day a study day ends.
RUN apt-get update \
 && apt-get install -y --no-install-recommends tzdata $( [ "$WITH_FFMPEG" = "1" ] && echo ffmpeg ) \
 && rm -rf /var/lib/apt/lists/*

# The learner's record lives in /data (a volume), never in the image. OKNOS_HOST=0.0.0.0 lets the
# port Docker publishes reach the app; which addresses outside may connect is the compose file's
# `ports` line (this computer only, by default).
ENV PYTHONUTF8=1 \
    PYTHONIOENCODING=utf-8 \
    OKNOS_HOST=0.0.0.0 \
    OKNOS_LEARNER_DIR=/data \
    TZ=Europe/Athens

RUN useradd --uid 1000 --create-home oknos \
 && mkdir -p /app/.cache /data \
 && chown -R oknos:oknos /app /data
COPY --from=build --chown=oknos:oknos /app /app
USER oknos
WORKDIR /app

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
