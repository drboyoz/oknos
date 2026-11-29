# The public demo of Oknos on Hugging Face Spaces (Docker SDK). This folder's two files are the whole
# Space; the app itself is cloned from GitHub when the Space builds. deploy/huggingface/README.md says more.
FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends git ca-certificates \
 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv

# Spaces run the container as user 1000: it owns the app's folder and the demo's.
RUN useradd --uid 1000 --create-home user \
 && mkdir /app /demo \
 && chown user:user /app /demo
USER user
ENV UV_CACHE_DIR=/tmp/uv-cache \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONUTF8=1 \
    PYTHONIOENCODING=utf-8 \
    TZ=Europe/Athens

# Rebuild the Space ("Factory rebuild") to take in the newest main; OKNOS_REF picks another branch or tag.
ARG OKNOS_REF=main
RUN git clone --depth 1 --branch "$OKNOS_REF" https://github.com/soulipaco/oknos.git /app
WORKDIR /app
RUN uv sync --frozen --no-dev

EXPOSE 7860
CMD ["/app/.venv/bin/python", "scripts/demo_space.py", "--data", "/demo", "--port", "7860"]
