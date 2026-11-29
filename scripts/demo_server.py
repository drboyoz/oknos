"""Run the public demo (deploy/demo/, on Render): the app in demo mode with a demo learner.

    python scripts/demo_server.py --make-seed <folder>          # make a demo learner, then stop (the image's build)
    python scripts/demo_server.py [--seed <folder>] [--data /demo] [--port $PORT or 7860] [--hours 24]

A demo learner (scripts/demo_learner.py) has 24 days of simulated practice with the open content only,
ending the day it is made, and first tries at the exam-format items. Serving:
1. starts from a copy of --seed when given (a start takes seconds, which matters on a free plan that
   sleeps when nobody visits), else makes a new learner first;
2. runs the app with OKNOS_DEMO=1 (one shared learner; nothing a visitor types is kept,
   src/oknos/server.py) and OKNOS_HOST=0.0.0.0 (so the container's port reaches it);
3. after --hours, makes a fresh learner first, then swaps the app over to it (a few seconds down)
   and deletes the old folder; if making one fails, it keeps the old one.

It refuses to run while content/private/ holds anything, and it never touches learner/: every folder it
uses is under --data or --make-seed. Never run it on a learner's own install.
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


def fill(folder: Path) -> Path:
    """Make a demo learner in this (new) folder; its first tries go through a private run of the app."""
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


def stamped(data: Path) -> Path:
    return data / datetime.now().strftime("learner-%Y%m%d-%H%M%S")


def serve(folder: Path, port: int) -> subprocess.Popen:
    env = {**os.environ, "OKNOS_LEARNER_DIR": str(folder), "OKNOS_DEMO": "1", "OKNOS_HOST": "0.0.0.0",
           "PYTHONIOENCODING": "utf-8"}
    return subprocess.Popen([sys.executable, "-m", "oknos", "start", "--foreground", "--no-browser",
                             "--port", str(port)], env=env)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--make-seed", type=Path, help="make a demo learner in this folder and stop")
    ap.add_argument("--seed", type=Path, help="start from a copy of this demo learner")
    ap.add_argument("--data", type=Path, default=Path("/demo"), help="where the demo learners live (never learner/)")
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT") or 7860))
    ap.add_argument("--hours", type=float, default=24, help="how long a demo learner lasts")
    args = ap.parse_args()
    private = ROOT / "content" / "private"
    if private.is_dir() and any(private.iterdir()):
        raise SystemExit("content/private/ holds material: the public demo runs from a fresh clone only, "
                         "so no private content can reach it.")
    if args.make_seed:
        fill(args.make_seed.resolve())
        log(f"the demo learner is in {args.make_seed}")
        return 0

    data = args.data.resolve()
    data.mkdir(parents=True, exist_ok=True)
    for old in data.glob("learner-*"):  # whatever a previous run left
        shutil.rmtree(old, ignore_errors=True)
    if args.seed and args.seed.is_dir():
        folder = Path(shutil.copytree(args.seed, stamped(data)))
    else:
        folder = fill(stamped(data))
    while True:
        log(f"the demo runs on port {args.port} with {folder.name}")
        proc = serve(folder, args.port)
        until = time.monotonic() + args.hours * 3600
        while time.monotonic() < until and proc.poll() is None:
            time.sleep(30)
        try:
            nxt = fill(stamped(data))  # ready before the swap, so the demo is down only for a moment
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
