# The public demo of Oknos (render.yaml at the repository's root; docs/DEVELOPING.md "The public demo").
# Built from the repository itself, with only the open content (.dockerignore leaves learner/ and
# content/private/ out, and scripts/demo_server.py refuses to run if private content is there).
FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends tzdata \
 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv

RUN useradd --uid 1000 --create-home oknos \
 && mkdir /app /demo \
 && chown oknos:oknos /app /demo
USER oknos
ENV UV_CACHE_DIR=/tmp/uv-cache \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONUTF8=1 \
    PYTHONIOENCODING=utf-8 \
    TZ=Europe/Athens
WORKDIR /app

# The dependencies first, so a change to the content or the code does not reinstall them.
COPY --chown=oknos:oknos pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY --chown=oknos:oknos . .
# The demo learner is made while the image builds, so a start takes seconds, not minutes.
RUN uv sync --frozen --no-dev \
 && .venv/bin/python scripts/demo_server.py --make-seed /app/demo-seed

EXPOSE 10000
CMD [".venv/bin/python", "scripts/demo_server.py", "--seed", "/app/demo-seed", "--data", "/demo"]
