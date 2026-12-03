# Oknos in a container: the web app only (no agent, no local speech recognition).
# docker/README.md says how to run it.
FROM python:3.12-slim

# ffmpeg joins podcast audio; tzdata makes TZ (the compose file) take effect.
RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg tzdata \
 && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONUTF8=1 \
    PYTHONIOENCODING=utf-8 \
    OKNOS_HOST=0.0.0.0 \
    OKNOS_LEARNER_DIR=/data

WORKDIR /app

# Dependencies first, so a content or code change does not reinstall them.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY . .
RUN uv sync --frozen --no-dev \
 && useradd --uid 1000 --create-home oknos \
 && mkdir -p /data /app/.cache \
 && chown -R oknos:oknos /data /app/.cache

USER oknos
VOLUME ["/data"]
EXPOSE 8642

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
  CMD ["/app/.venv/bin/python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8642/health', timeout=4)"]

CMD ["/app/.venv/bin/oknos", "start", "--foreground", "--no-browser", "--port", "8642"]
