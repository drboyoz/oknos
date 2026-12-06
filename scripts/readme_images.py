"""Make the README's pictures from a demo learner: the screenshots, the hero, the films' preview, the social preview.

    uv run --with playwright --with pillow python scripts/readme_images.py [--port 8690] [--keep]

Run it in a fresh clone (only the open content): it refuses when content/private/ holds anything,
so no private material can reach a tracked image. It never touches learner/:
1. a throwaway learner folder gets 24 days of simulated practice (scripts/simulate.py), a profile
   (English, B1, 20 minutes) and a coach's note, as the agent would write it;
2. a demo coach pack copies the open exam-format items three times, and the demo learner answers
   them once, about half right, so the exam screen has evidence to show (the open content alone has
   too few such items for numbers, docs/STATE.md "Known limits"; a real learner gets them from the coach);
3. the app runs on its own port (8690, never the maintainer's) with that folder; the demo learner aims
   at A2 + history, takes the reading and listening parts of the A1 level test early, and hands in an
   e-mail, which is marked as the `mark` skill marks one (a feedback file and three exercises from its
   errors, written here: no agent runs);
4. headless Chrome (Playwright's "chrome" channel, or Edge) photographs the screens in light and dark;
5. docs/img/app-*.webp, docs/img/hero-{light,dark}.webp, docs/img/loop-{light,dark}.webp (write, marked,
   practise: a short animated WebP), docs/img/film-preview.webp (film 1, a short animated WebP from the
   film's own player) and docs/brand/social-preview.png are written;
6. the app is stopped and the folder deleted (--keep keeps it and prints where it is).

Playwright and Pillow are used only here, through `uv run --with`; they are not the app's dependencies.
"""

from __future__ import annotations

import argparse
import io
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "docs" / "img"
BRAND = ROOT / "docs" / "brand"
FILMS = BRAND / "animations"
FONT = ROOT / "web" / "fonts" / "noto-serif.woff2"  # the app's own serif (Defter), shipped with the repo

# name: (address, viewport width, what to photograph, width of docs/img/app-<name>-<theme>.webp, None for none)
SHOTS = {
    "home": ("", 1100, "top:760", None),  # only in the hero (the sidebar shows from 1024 px)
    "reader": ("?lesson=lesson-01", 720, "dialogue", 820),  # the Oknos book (the default course)
    "picture": ("?practice={seen_pictures}", 720, "card", 820),  # "pick the picture": only for words seen before
    "scene": ("?practice=open-book/ch05-scene-fournos", 720, "card:900", 820),
    "exam": ("?exam", 720, "top:1180", 820),  # the next step and the road with its parts
    "ready": ("?exam", 720, "ready:1200", 820),  # "would you pass today?", down to its verdict
    "answers": ("?mock={run}", 720, "top:1100", 820),  # the A1 test's listening part, "See the answers" open
    "marked": ("?submission={submission}", 720, "summary:1080", 820),  # the e-mail, marked, down to the corrected text
    "coach": ("?coach", 720, "top:780", 820),
    "write": ("?practice={write}", 720, "card:1300", None),  # only in the loop
    "exercise": ("?practice={exercise}", 720, "card:760", None),  # only in the loop
    "book": ("?book", 720, "top:900", 820),
    "films": ("?films", 720, "top:700", 820),
    "progress": ("?progress", 720, "top:860", 820),
}
SELECTORS = {"dialogue": ".ch-dialogue", "card": "article.card", "ready": "section.ex-card:visible",
             "summary": "section.summary"}
FILM = "1-oknos-and-the-donkey.html"
FILM_SHOTS = [0, 2, 5, 7, 8]  # the shots of film 1 in the preview (0-based)


def log(*a):
    print(*a, flush=True)


# ---------- the demo learner (scripts/demo_learner.py, also the public demo's) ----------

from demo_learner import answer_exam_items, make_learner, start_app  # noqa: E402

# ---------- what an agent adds: a level test taken early, an e-mail marked ----------

WRITE_KEY = "open-everyday-a1a2/w-lift-broken"  # the lift e-mail, A2 + history's semi-formal e-mail
EMAIL = ("Αγαπητέ κύριε Παπαδόπουλε,\nγράφω για το ασανσέρ της πολυκατοικίας. Δεν δουλεύει από μία εβδομάδα. "
         "Η μητέρα μου είναι ογδόντα χρονών και μένουμε στον πέμπτο όροφο, έτσι είναι πολύ δύσκολο για αυτήν. "
         "Μπορείτε να καλέστε τον τεχνικό αυτή την εβδομάδα;\nΕυχαριστώ πολύ.\nΜε εκτίμηση")
CHOOSE = {"el": "Διαλέγω το σωστό.", "en": "Choose the right form.", "tr": "Doğru biçimi seç."}
EXERCISES = [  # what the mark skill writes for errors that matter (its §2.7), close to the learner's sentences
    {"prompt": {"el": "Μπορείτε να ___ τον ηλεκτρολόγο σήμερα;", "en": "Can you call the electrician today?",
                "tr": "Bugün elektrikçiyi arayabilir misiniz?"},
     "options": ["καλέσετε", "καλέστε", "καλείτε"],
     "explain": {"en": "After να: the subjunctive, να καλέσετε. Καλέστε is the order (Call!).",
                 "tr": "να'dan sonra dilek kipi: να καλέσετε. Καλέστε emir kipidir (Arayın!)."}},
    {"prompt": {"el": "Θα ήθελα να ___ το ενοίκιο την Παρασκευή.", "en": "I would like to pay the rent on Friday.",
                "tr": "Kirayı cuma günü ödemek isterim."},
     "options": ["πληρώσω", "πληρώστε", "πλήρωσα"],
     "explain": {"en": "να + the subjunctive: να πληρώσω, once, on Friday.",
                 "tr": "να + dilek kipi: να πληρώσω, bir kez, cuma günü."}},
    {"prompt": {"el": "Το καλοριφέρ δεν λειτουργεί ___ τρεις μέρες.", "en": "The heating has not worked for three days.",
                "tr": "Kalorifer üç gündür çalışmıyor."},
     "options": ["εδώ και", "από", "σε"],
     "explain": {"en": "Up to now, for a length of time: εδώ και τρεις μέρες. Από goes with a point in time: "
                       "από τη Δευτέρα.",
                 "tr": "Şimdiye kadar süren bir süre: εδώ και τρεις μέρες. Από bir zaman noktasıyla: από τη Δευτέρα."}},
]


def call(base: str, path: str, body: dict | None = None) -> dict:
    import json
    import urllib.request
    req = urllib.request.Request(base.rstrip("/") + path, json.dumps(body).encode() if body is not None else None,
                                 {"Content-Type": "application/json"}, method="GET" if body is None else "POST")
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def coach_demo(base: str, folder: Path) -> dict:
    """The demo learner aims at A2 + history, tries the A1 level test's reading and listening early, and
    hands in an e-mail that is marked the way the mark skill marks one. Everything goes through the app's
    own API or the coach's files (docs/COACHING.md §7); no agent runs."""
    import json
    import random
    from datetime import date, datetime
    sys.path.insert(0, str(ROOT / "tests"))
    from oknos import packs
    from test_scheduler import _answer  # the same right/wrong helper the tests and simulate.py use

    profile = folder / "profile.json"
    data = json.loads(profile.read_text(encoding="utf-8"))
    profile.write_text(json.dumps({**data, "target_exam": "a2ltr"}, ensure_ascii=False), encoding="utf-8")

    catalog = packs.load_all()
    run_id = call(base, "/api/mocks/a1-form-1/start", {})["run_id"]
    rng = random.Random(3)
    for unit, share in (("reading", 0.75), ("listening", 0.55)):
        sec = call(base, f"/api/mock-runs/{run_id}/sections/{unit}", {})
        for card in sec["cards"]:
            item = catalog.items[card["item_key"]][1]
            call(base, f"/api/mock-sections/{sec['section_id']}/answer",
                 {"item_key": card["item_key"], "response": _answer(card, item, rng.random() < share)})
        call(base, f"/api/mock-sections/{sec['section_id']}/close", {"by": "learner"})

    s = call(base, "/api/session", {"kind": "practice", "items": [WRITE_KEY], "ui_lang": "en"})
    sid = call(base, "/api/attempt", {"session_id": s["session_id"], "item_key": WRITE_KEY, "card": s["cards"][0],
                                      "response": {"text": EMAIL}, "latency_ms": 900000})["submission_id"]
    call(base, f"/api/session/{s['session_id']}/end", {})
    from oknos.mock import word_count
    words = word_count(EMAIL)
    stem = f"{date.today().isoformat()}-sub{sid}"
    items = [{"id": f"{stem}-{n}", "type": "mcq", "skill": "grammar", "level": "A2", "topics": ["home"],
              "rubric": CHOOSE, "answer": 0, **ex} for n, ex in enumerate(EXERCISES, 1)]
    pack = folder / "generated" / "coach-writing"
    (pack / "items").mkdir(parents=True, exist_ok=True)
    (pack / "pack.json").write_text(json.dumps(
        {"id": "coach-writing", "title": {"en": "From your writing", "tr": "Yazdıklarından"}, "version": 1,
         "levels": ["A2"], "visibility": "generated", "licence": "CC-BY-SA-4.0",
         "source": "Written from the demo learner's marked e-mail, for the README's pictures only."},
        ensure_ascii=False), encoding="utf-8")
    (pack / "items" / f"{stem}.json").write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    feedback = {
        "submission_id": sid, "item_key": WRITE_KEY, "kind": "writing", "lang": "en",
        "marked_at": datetime.now().isoformat(timespec="seconds"),
        "summary": "Polite and clear: every point the task asks for is there, with the right opening and closing. "
                   "Next time, check the verb after να.",
        "corrected": EMAIL.replace("Δεν δουλεύει από", "Δεν λειτουργεί εδώ και").replace("να καλέστε", "να καλέσετε"),
        "errors": [
            {"original": "να καλέστε", "fix": "να καλέσετε",
             "why": "After να comes the subjunctive: να καλέσετε. Καλέστε is an order (Call!)."},
            {"original": "από μία εβδομάδα", "fix": "εδώ και μία εβδομάδα",
             "why": "For a length of time up to now, εδώ και: εδώ και μία εβδομάδα. Από goes with a point in time: "
                    "από τη Δευτέρα."},
            {"original": "δουλεύει", "fix": "λειτουργεί",
             "why": "For a lift or a machine, λειτουργεί. Δουλεύει is fine in speech, but a letter to the manager "
                    "reads better with λειτουργεί."}],
        "score": {"exam": "a2ltr", "task": "a2ltr.writing.email_formal", "points": 7.5, "out_of": 10,
                  "unverified": True, "criteria": [
                      {"name": "Task", "points": 4, "out_of": 4,
                       "comment": "All the points: the problem, since when, what you want."},
                      {"name": "Language", "points": 2, "out_of": 4, "comment": "Two verb forms and a time phrase."},
                      {"name": "Register and length", "points": 1.5, "out_of": 2,
                       "comment": f"Formal, {words} words."}]},
        "exercises": [f"coach-writing/{it['id']}" for it in items]}
    (folder / "feedback").mkdir(exist_ok=True)
    (folder / "feedback" / f"{sid}.json").write_text(json.dumps(feedback, ensure_ascii=False, indent=1),
                                                     encoding="utf-8")
    call(base, "/api/reload", {})
    log(f"took two parts of the A1 test (run {run_id}), marked e-mail {sid}")
    return {"run": run_id, "submission": sid, "write": WRITE_KEY, "exercise": feedback["exercises"][0]}


def to_webp(png: bytes, width: int, path: Path, quality: int = 80) -> None:
    from PIL import Image
    im = Image.open(io.BytesIO(png)).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(path, "WEBP", quality=quality, method=6)
    log(f"wrote {path.relative_to(ROOT)} ({path.stat().st_size // 1024} KB)")


def launch(p):
    for channel in ("chrome", "msedge"):
        try:
            return p.chromium.launch(channel=channel, headless=True)
        except Exception:  # noqa: BLE001 - try the next browser
            continue
    return p.chromium.launch(headless=True)


def seen_picture_words() -> str:
    """The words with a picture that the demo learner has already met, for the "pick the picture" card."""
    from oknos import db, packs, scheduler
    from oknos.packs import VocabItem, picture_url
    catalog = packs.load_all()
    conn = db.open_db()
    try:
        seen = scheduler.all_states(conn)
    finally:
        conn.close()
    # a word seen once is always asked the other way round (session.vocab_direction): leave those out
    keys = [k for k in seen if k in catalog.items and isinstance(catalog.items[k][1], VocabItem)
            and picture_url(catalog.items[k][1]) and seen[k].reps != 1]
    if not keys:
        raise SystemExit("the demo learner has met no word with a picture yet")
    return keys[:8]


def before_shot(page, name: str) -> None:
    """What a learner does on the screen before it is photographed."""
    if name == "answers":  # the listening part's answers, the one with a mistake
        page.get_by_role("button", name="See the answers").nth(1).click()
        page.wait_for_selector(".mock-review")
    elif name == "ready":  # the table and its verdict; the details and the small print stay out
        page.add_style_tag(content="section.ex-card details, section.ex-card details ~ * { display: none !important; }")
    elif name == "write":
        box = page.locator("article.card textarea")
        box.fill(EMAIL)
        box.evaluate("t => { t.style.height = (t.scrollHeight + 8) + 'px'; t.scrollTop = 0 }")  # the whole e-mail
        page.add_style_tag(content=".keyboard { display: none !important; }")
    elif name == "exercise":
        page.locator("article.card .option").first.click()
    else:
        return
    page.wait_for_timeout(600)


def screenshots(browser, base: str, raw: Path, demo: dict) -> None:
    seen_pictures = seen_picture_words()
    for theme in ("light", "dark"):
        for name, (query, width, what, out_w) in SHOTS.items():
            ctx = browser.new_context(viewport={"width": width, "height": 1000}, device_scale_factor=2,
                                      color_scheme=theme, reduced_motion="reduce")
            ctx.add_init_script(f"try {{ localStorage.setItem('gc-theme', '{theme}') }} catch (e) {{}}")
            page = ctx.new_page()
            for attempt in range(30):  # "pick the picture" comes up at random: ask again, a new word first each time
                turn = attempt % len(seen_pictures)
                keys = ",".join(seen_pictures[turn:] + seen_pictures[:turn])
                page.goto(base + query.format(seen_pictures=keys, **demo), wait_until="networkidle")
                page.wait_for_timeout(900)
                if name != "picture" or page.locator(".picture-option").count():
                    break
            before_shot(page, name)
            page.evaluate("document.activeElement && document.activeElement.blur()")
            page.add_style_tag(content=".chat-launcher, .tabbar { display: none !important; }")  # fixed: they float over a crop
            kind, _, limit = what.partition(":")
            if kind == "top":
                clip = {"x": 0, "y": 0, "width": width, "height": int(limit)}
            else:
                box = page.locator(SELECTORS[kind]).first.bounding_box()
                y = box["y"] + page.evaluate("scrollY")
                pad, top = 20, 152 if kind == "dialogue" else 20  # a dialogue with its heading and the line before it
                clip = {"x": max(0, box["x"] - pad), "y": max(0, y - top), "width": box["width"] + 2 * pad,
                        "height": min(box["height"], int(limit or 820)) + pad + top}
            png = page.screenshot(clip=clip, full_page=True)
            (raw / f"{name}-{theme}.png").write_bytes(png)
            if out_w:
                to_webp(png, out_w, IMG / f"app-{name}-{theme}.webp")
            ctx.close()


def film_preview(browser, base: str, raw: Path) -> None:
    """Film 1 in about twenty seconds: five shots, each with its cross-fade, camera and caption."""
    from PIL import Image
    html = (FILMS / FILM).read_text(encoding="utf-8")
    shots = [(m[0], float(m[1])) for m in re.findall(r'"src": "frames/(f\d-\d+)\.webp",\s*"d": ([\d.]+)', html)]
    starts = [sum(d for _, d in shots[:i]) for i in range(len(shots))]
    ctx = browser.new_context(viewport={"width": 720, "height": 600})
    page = ctx.new_page()
    frames, durations = [], []
    for n in FILM_SHOTS:
        t0 = starts[n]
        times = ([] if n == 0 else [(t0 + x * 0.3, 130) for x in range(4)])  # the cross-fade from the shot before
        times += [(t0 + 0.9 + x * 0.5, 500) for x in range(6)] + [(t0 + 3.9, 1000)]
        for t, ms in times:
            page.goto(f"{base}films/{FILM}?embed=welcome&lang=en&theme=dark&voice=none&still={t:.2f}",
                      wait_until="networkidle")
            page.wait_for_timeout(300)
            im = Image.open(io.BytesIO(page.screenshot(clip={"x": 0, "y": 0, "width": 720, "height": 592})))
            frames.append(im.convert("RGB").resize((560, 460), Image.LANCZOS))
            durations.append(ms)
    ctx.close()
    frames[0].save(raw / "film-first.png")
    out = IMG / "film-preview.webp"
    frames[0].save(out, "WEBP", save_all=True, append_images=frames[1:], duration=durations, loop=0, quality=60,
                   method=6, minimize_size=True)
    log(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB, {sum(durations) / 1000:.0f} s)")


TOKENS = {  # the Defter tokens at the top of web/style.css
    "light": {"bg": "#f6f2ea", "surface": "#fffdf8", "ink": "#1e2a32", "muted": "#5d6970", "line": "#e2dacb",
              "aegean": "#1f5f8b", "shadow": "rgba(30, 42, 50, .16)"},
    "dark": {"bg": "#141a1e", "surface": "#1a2126", "ink": "#ebe5da", "muted": "#9ba4a9", "line": "#2a3338",
             "aegean": "#86b8dc", "shadow": "rgba(0, 0, 0, .5)"},
}


def page_style(t: dict) -> str:
    font = f'@font-face {{ font-family: "Noto Serif"; src: url("{FONT.as_uri()}"); font-weight: 100 900; }}' \
        if FONT.exists() else ""
    return f"""{font}
html, body {{ margin: 0; overflow: hidden; background: {t["bg"]}; }}
.shot {{ position: absolute; border-radius: 10px; overflow: hidden; border: 1px solid {t["line"]};
         box-shadow: 0 22px 54px {t["shadow"]}, 0 2px 6px {t["shadow"]}; background: {t["surface"]}; }}
.shot img {{ display: block; width: 100%; }}
.band {{ position: absolute; left: 0; right: 0; height: 28px; opacity: .5;
         background: url("{(BRAND / "meander.svg").as_uri()}") repeat-x center / 28px 28px; }}"""


def photograph(browser, html: str, size: tuple[int, int], scale: int, folder: Path) -> bytes:
    page_file = folder / "compose.html"
    page_file.write_text(html, encoding="utf-8")
    ctx = browser.new_context(viewport={"width": size[0], "height": size[1]}, device_scale_factor=scale)
    page = ctx.new_page()
    page.goto(page_file.as_uri(), wait_until="networkidle")
    page.wait_for_timeout(300)
    png = page.screenshot()
    ctx.close()
    return png


def hero(browser, raw: Path) -> None:
    """The README's first picture: the home screen, with a picture card and a chapter's scene over it."""
    for theme, t in TOKENS.items():
        src = lambda n: (raw / f"{n}-{theme}.png").as_uri()  # noqa: E731
        html = f"""<!doctype html><meta charset="utf-8"><style>{page_style(t)}
body {{ width: 1280px; height: 640px; }}
.glow {{ position: absolute; inset: 0; background: radial-gradient(60% 70% at 72% 45%, {t["aegean"]}22, transparent 70%); }}
</style><div class="glow"></div>
<div class="shot" style="left: 32px; top: 40px; width: 820px"><img src="{src('home')}"></div>
<div class="shot" style="left: 826px; top: 64px; width: 290px"><img src="{src('picture')}"></div>
<div class="shot" style="left: 958px; top: 262px; width: 290px; max-height: 350px"><img src="{src('scene')}"></div>"""
        to_webp(photograph(browser, html, (1280, 640), 2, raw), 2560, IMG / f"hero-{theme}.webp", 82)


LOOP = [  # the agent loop in three steps: (raw shot, the step's words)
    ("write", "You write the e-mail in the app"),
    ("marked", "Your agent marks it against the exam"),
    ("exercise", "Your mistakes come back as practice"),
]


def agent_loop(browser, raw: Path) -> None:
    """A short animated WebP of the loop: an e-mail written, marked, its mistakes practised."""
    from PIL import Image
    w, h = 760, 640
    for theme, t in TOKENS.items():
        stills = []
        for i in range(len(LOOP)):
            steps = "".join(
                f'<li class="{"now" if j == i else ""}"><b>{j + 1}</b>{words}</li>' for j, (_, words) in enumerate(LOOP))
            html = f"""<!doctype html><meta charset="utf-8"><style>{page_style(t)}
body {{ width: {w}px; height: {h}px; }}
ol {{ position: absolute; left: 24px; right: 24px; top: 18px; margin: 0; padding: 0; list-style: none;
      display: flex; gap: 10px; font: 500 14px/1.3 "Segoe UI", system-ui, sans-serif; }}
li {{ flex: 1; color: {t["muted"]}; border-top: 3px solid {t["line"]}; padding-top: 8px; }}
li.now {{ color: {t["ink"]}; border-color: {t["aegean"]}; }}
li b {{ display: inline-block; width: 22px; height: 22px; line-height: 22px; text-align: center; border-radius: 50%;
        border: 1px solid currentColor; margin-right: 7px; font-size: 12px; }}
.shot {{ left: 50px; right: 50px; top: 84px; bottom: 0; border-bottom: 0; border-radius: 10px 10px 0 0; }}
.shot img {{ width: 100%; height: 100%; object-fit: cover; object-position: {"bottom" if LOOP[i][0] == "write" else "top"}; }}
</style><ol>{steps}</ol><div class="shot"><img src="{(raw / f"{LOOP[i][0]}-{theme}.png").as_uri()}"></div>"""
            stills.append(Image.open(io.BytesIO(photograph(browser, html, (w, h), 1, raw))).convert("RGB"))
        frames, durations = [], []
        for i, im in enumerate(stills):
            frames.append(im)
            durations.append(3600)
            nxt = stills[(i + 1) % len(stills)]
            for k in range(1, 6):  # a short cross-fade to the next step
                frames.append(Image.blend(im, nxt, k / 6))
                durations.append(70)
        out = IMG / f"loop-{theme}.webp"
        frames[0].save(out, "WEBP", save_all=True, append_images=frames[1:], duration=durations, loop=0, quality=72,
                       method=6, minimize_size=True)
        log(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")


def social_preview(browser, raw: Path) -> None:
    """GitHub's social preview (1280×640 PNG): the lockup and tagline beside two cards from the app."""
    t = TOKENS["light"]
    src = lambda n: (raw / f"{n}-light.png").as_uri()  # noqa: E731
    tagline = "Learn Greek the lazy way.<br>Your agent does the rest."
    html = f"""<!doctype html><meta charset="utf-8"><style>{page_style(t)}
body {{ width: 1280px; height: 640px; }}
.top {{ top: 22px; }} .bottom {{ bottom: 22px; }}
.text {{ position: absolute; left: 96px; top: 150px; width: 600px; }}
.text img {{ height: 104px; display: block; margin: 0 0 30px -8px; }}
h1 {{ font: 600 44px/1.2 "Noto Serif", Georgia, serif; color: {t["ink"]}; margin: 0 0 16px; letter-spacing: -.3px; }}
p {{ font: 400 25px/1.4 "Segoe UI", system-ui, sans-serif; color: {t["muted"]}; margin: 0; }}
</style><div class="band top"></div><div class="band bottom"></div>
<div class="text"><img src="{(BRAND / "oknos-lockup-light.svg").as_uri()}" alt="Oknos">
<h1>{tagline}</h1><p>You plait the rope. The donkey carries the load.</p></div>
<div class="shot" style="left: 730px; top: 150px; width: 270px; max-height: 410px"><img src="{src('scene')}"></div>
<div class="shot" style="left: 940px; top: 76px; width: 270px"><img src="{src('picture')}"></div>"""
    from PIL import Image
    png = photograph(browser, html, (1280, 640), 1, raw)
    out = BRAND / "social-preview.png"
    Image.open(io.BytesIO(png)).convert("RGB").save(out, optimize=True)
    log(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")


# ---------- main ----------

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8690)
    ap.add_argument("--keep", action="store_true", help="keep the demo learner folder")
    args = ap.parse_args()
    private = ROOT / "content" / "private"
    if private.is_dir() and any(private.iterdir()):
        raise SystemExit("content/private/ holds material: run this in a fresh clone, so no private content "
                         "reaches a tracked picture.")
    folder = Path(tempfile.mkdtemp(prefix="oknos-readme-"))
    os.environ["OKNOS_LEARNER_DIR"] = str(folder)
    sys.path.insert(0, str(ROOT / "src"))
    IMG.mkdir(parents=True, exist_ok=True)
    make_learner(folder)
    proc = start_app(folder, args.port)
    base = f"http://127.0.0.1:{args.port}/"
    try:
        answer_exam_items(base.rstrip("/"))
        demo = coach_demo(base, folder)
        from playwright.sync_api import sync_playwright
        raw = folder / "raw"
        raw.mkdir()
        with sync_playwright() as p:
            browser = launch(p)
            screenshots(browser, base, raw, demo)
            agent_loop(browser, raw)
            film_preview(browser, base, raw)
            hero(browser, raw)
            social_preview(browser, raw)
            browser.close()
    finally:
        proc.terminate()
        proc.wait(timeout=20)
        if args.keep:
            log(f"the demo learner is in {folder}")
        else:
            shutil.rmtree(folder, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
