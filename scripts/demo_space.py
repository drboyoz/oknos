"""Run the public demo (deploy/huggingface/): the app in demo mode with a fresh demo learner every day.

    python scripts/demo_space.py [--data /data] [--port 7860] [--hours 24]

What it does, over and over:
1. makes a new demo learner in a new folder under --data (scripts/demo_learner.py: 24 days of simulated
   practice with the open content only, ending today, and first tries at the exam-format items);
2. starts the app on --port with OKNOS_DEMO=1 (one shared learner; nothing a visitor types is kept,
   src/oknos/server.py) and OKNOS_HOST=0.0.0.0 (so the container's port reaches it);
3. after --hours, makes the next day's learner first, then swaps the app over to it (a few seconds
   down) and deletes the old folder.

It never touches learner/: every folder it uses is under --data. Never run it on a learner's own install.
"""

from __future__ import annotations

import argparse
import os
import shutil
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from demo_learner import ROOT, answer_exam_items, log, make_learner, start_app


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def new_learner(data: Path) -> Path:
    """A fresh demo learner in its own folder (its first tries are made through a private app run)."""
    folder = data / datetime.now().strftime("learner-%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    os.environ["OKNOS_LEARNER_DIR"] = str(folder)  # the packs this process reads are the demo learner's
    make_learner(folder)
    port = free_port()
    proc = start_app(folder, port)
    try:
        answer_exam_items(f"http://127.0.0.1:{port}")
    finally:
        proc.terminate()
        proc.wait(timeout=30)
    for name in (".port", ".last-port"):
        (folder / name).unlink(missing_ok=True)
    return folder


def serve(folder: Path, port: int) -> subprocess.Popen:
    env = {**os.environ, "OKNOS_LEARNER_DIR": str(folder), "OKNOS_DEMO": "1", "OKNOS_HOST": "0.0.0.0",
           "PYTHONIOENCODING": "utf-8"}
    return subprocess.Popen([sys.executable, "-m", "oknos", "start", "--foreground", "--no-browser",
                             "--port", str(port)], env=env)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="/data", help="where the demo learners live (never learner/)")
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--hours", type=float, default=24, help="how long a demo learner lasts")
    args = ap.parse_args()
    private = ROOT / "content" / "private"
    if private.is_dir() and any(private.iterdir()):
        raise SystemExit("content/private/ holds material: the public demo runs from a fresh clone only, "
                         "so no private content can reach it.")
    data = Path(args.data).resolve()
    data.mkdir(parents=True, exist_ok=True)
    for old in data.glob("learner-*"):  # whatever a previous run left
        shutil.rmtree(old, ignore_errors=True)
    folder = new_learner(data)
    while True:
        log(f"the demo runs on port {args.port} with {folder.name}")
        proc = serve(folder, args.port)
        until = time.monotonic() + args.hours * 3600
        while time.monotonic() < until and proc.poll() is None:
            time.sleep(30)
        try:
            nxt = new_learner(data)  # ready before the swap, so the demo is down only for a moment
        except Exception as e:  # keep the old learner rather than no demo
            log(f"could not make a new demo learner ({e}); keeping {folder.name}")
            nxt = folder
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=30)
        if nxt != folder:
            shutil.rmtree(folder, ignore_errors=True)
        folder = nxt


if __name__ == "__main__":
    raise SystemExit(main())
