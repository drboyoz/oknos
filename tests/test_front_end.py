"""Front-end layout rules that a Python test can still keep in place (there is no JS test runner)."""

from __future__ import annotations

import re

from oknos import paths


def _js() -> str:
    return (paths.WEB_DIR / "app.js").read_text(encoding="utf-8")


def _renderer(js: str, name: str) -> str:
    """The source of RENDERERS.<name>, up to the next top-level definition."""
    start = js.index(f"RENDERERS.{name} = ")
    end = re.compile(r"^(RENDERERS\.|function |async function |const |let )", re.M).search(js, start + 1)
    return js[start:end.start() if end else len(js)]


def _call(src: str, start: int) -> str:
    """The call that starts at src[start], up to its closing parenthesis."""
    depth = 0
    for i in range(src.index("(", start), len(src)):
        depth += {"(": 1, ")": -1}.get(src[i], 0)
        if depth == 0:
            return src[start:i + 1]
    raise AssertionError("unclosed call")


def test_a_card_with_several_typed_cells_has_one_greek_keyboard():
    # 2026-11-30: a table of six cells drew six keyboards, one under another. Cards with several typed
    # inputs (a table, a sentence with several gaps) make their inputs without a keyboard and add one
    # shared keyboard, which types into the input that has the focus.
    js = _js()
    assert "function sharedKeyboard(inputs)" in js and "function greekKeyboard(target" in js
    for name in ("table_fill", "form"):
        src = _renderer(js, name)
        calls = [_call(src, m.start()) for m in re.finditer(r"greekInput\(", src)]
        assert calls, name
        assert all("keyboard: false" in c for c in calls), (name, calls)
        assert src.count("sharedKeyboard(") == 1, name


def test_the_hidden_attribute_always_hides():
    # A class that sets display (the keyboard's grid) must not undo the hidden attribute.
    css = (paths.WEB_DIR / "style.css").read_text(encoding="utf-8")
    assert re.search(r"^\[hidden\]\s*\{\s*display:\s*none\s*!important;\s*\}", css, re.M)


def test_answered_cards_drop_their_keyboards():
    js = _js()
    feedback = js[js.index("function showFeedback("):]
    feedback = feedback[:feedback.index("\n}\n")]
    assert '.querySelectorAll(".keyboard").forEach(k => k.remove())' in feedback


def test_wide_tables_fade_where_they_scroll_on():
    # A chapter's table wider than a phone scrolls in its box; the side it can scroll towards fades.
    js = _js()
    assert js.count('{ class: "table-wrap" }') == 1 and js.count("tableWrap(") >= 4  # only inside tableWrap()
    css = (paths.WEB_DIR / "style.css").read_text(encoding="utf-8")
    assert ".table-wrap.more-right" in css and ".table-wrap.more-left" in css


def test_the_table_hint_goes_once_the_table_is_answered():
    src = _renderer(_js(), "table_fill")
    assert "hint.remove()" in src


def test_a_podcast_plays_only_in_the_dock_at_the_bottom():
    # 2026-12-06: the episode's page had its own <audio>, which scrolled out of view, and the dock at the
    # bottom came and went as the learner moved between screens (a hand-over on every route change). Now
    # there is one player, the dock, fixed to the bottom on every screen; the page's buttons drive it.
    js = _js()
    dock = js[js.index("function podDockLoad("):]
    assert 'h("audio", { controls: "", preload: "metadata" })' in dock[:dock.index("\n}\n")]
    player = js[js.index("function podEpisodePanel("):]
    player = player[:player.index("\n}\n")]
    assert 'h("audio"' not in player and "podDock.audio" in player
    assert "podHandOver" not in js and "pod-audio" not in js
    css = (paths.WEB_DIR / "style.css").read_text(encoding="utf-8")
    assert re.search(r"\.pod-dock \{ position: fixed;[^}]*bottom: 0", css)


def test_podcast_review_rows_are_recordings_ordered_by_coverage():
    """Exercise the review navigator with small stand-ins for the DOM helpers."""
    import shutil
    import subprocess

    import pytest

    node = shutil.which("node")
    if not node:
        pytest.skip("Node is not installed")
    js = _js()
    script = js[js.index("function podReviewGroups("):js.index("async function renderPodcast(")] + """
    const assert = require("node:assert/strict");
    const t = key => key, icon = t, fmtDate = t, podTitle = e => e.id, podStatusSpan = () => null;
    function h(tag, props, ...children) {
      return {tag, ...props, children: children.flat().filter(Boolean), dataset: {kind: props["data-kind"]},
        append(c) {this.children.push(c)}, setAttribute(k,v) {this[k]=v}, removeAttribute(k) {delete this[k]}};
    }
    function fill(el, ...children) {el.children = children.flat()}
    const cover = (curriculum_id, stage_id) => ({curriculum_id, stage_id});
    const entries = [
      {id: "no-links", kind: "daily"},
      {id: "same-stage", kind: "weekly", covers: [cover("short", "bridge")]},
      {id: "intro", kind: "daily", covers: [cover("book", "intro")]},
      {id: "both", kind: "weekly", covers: [cover("book", "intro"), cover("book", "bridge")]},
      {id: "older", kind: "daily", covers: [cover("book", "bridge")]}
    ];
    const groups = podReviewGroups(entries, "book", "bridge");
    assert.deepEqual(groups.map(g => g.label), ["pod_for_current", "pod_from_course", "pod_other_courses", "pod_unlinked"]);
    const picks = [];
    const nav = podReviewNavigator({groups, selected: entries[3], lessonName: (c,s) => c + "/" + s,
      onSelect: (ep, focus) => picks.push([ep.id, focus])});
    function find(el, key) {
      if (typeof el !== "object") return [];
      return [el, ...el.children.flatMap(child => find(child, key))].filter(e => e[key] != null);
    }
    const rows = () => find(nav, "data-review");
    const ids = () => rows().map(b => b["data-review"]);
    const selected = () => rows().filter(b => b["aria-current"]).map(b => b["data-review"]);
    const filter = k => find(nav, "data-kind").find(b => b.dataset.kind === k).onclick();
    assert.deepEqual(ids(), ["both","older","intro","same-stage","no-links"]);
    assert.deepEqual(selected(), ["both"]);
    function labels(el) {
      return typeof el === "string" ? [el] : el.children.flatMap(labels);
    }
    assert.deepEqual(labels(rows()[0]).filter(s => s.startsWith("book/")), ["book/intro", "book/bridge"]);
    assert.ok(!labels(rows()[4]).some(s => s.includes("/")));
    rows()[3].onclick();
    assert.deepEqual(selected(), ["same-stage"]);
    filter("daily");
    assert.deepEqual(ids(), ["older","intro","no-links"]);
    assert.deepEqual(selected(), ["older"]);
    filter("");
    assert.equal(rows().length, 5);
    assert.deepEqual(picks, [["same-stage", true], ["older", false]]);
    assert.deepEqual(podReviewGroups([entries[0]], undefined, undefined), [{label: "pod_unlinked", items: [entries[0]]}]);
    """
    done = subprocess.run([node], input=script.encode("utf-8"), capture_output=True)
    assert done.returncode == 0, done.stderr.decode("utf-8", "replace")


def test_every_pod_reviews_for_call_passes_the_reviews_a_course_and_stages():
    """podReviewsFor(reviews, cid, stages): the Book once broke on a call left in the old (cid, stage) form."""
    js = _js()
    calls = [m.start() for m in re.finditer(r"\bpodReviewsFor\(", js) if not js[:m.start()].endswith("function ")]
    assert calls
    for start in calls:
        call = _call(js, start)
        args, depth, n = call[call.index("(") + 1:-1], 0, 1
        for ch in args:
            depth += {"(": 1, "[": 1, "{": 1, ")": -1, "]": -1, "}": -1}.get(ch, 0)
            n += ch == "," and depth == 0
        assert n == 3, f"podReviewsFor needs (reviews, cid, stages): {call}"


def test_quest_mode_is_in_the_menu_and_on_top_of_progress():
    """The maintainer could not find Quest mode behind a small text link (2026-12-13)."""
    js = _js()
    nav = js[js.index("const NAV_GROUPS = ["):js.index("const TAB_ITEMS")]
    assert '["quest", "quest_mode", "flag", "/quest/"]' in nav
    progress = js[js.index("async function renderProgress("):]
    assert 'h("a", { class: "primary", href: "/quest/" }' in progress


def test_every_script_parses():
    # 2026-12-07: one extra ")" in coach.js (9ae3896) left the Coach screen blank, and no Python test saw it.
    # Each file is parsed as the module the browser loads, with Node when it is there.
    import shutil
    import subprocess

    import pytest

    node = shutil.which("node")
    if not node:
        pytest.skip("Node is not installed")
    for f in sorted(paths.WEB_DIR.rglob("*.js")):
        done = subprocess.run([node, "--input-type=module", "--check"], input=f.read_bytes(), capture_output=True)
        assert done.returncode == 0, f"{f.name}: {done.stderr.decode('utf-8', 'replace')[-400:]}"


def test_a_screen_skips_its_empty_parts():
    """replaceChildren prints a null as the text "null" (the Book screen on Oknos B2, 2026-12-08, where there is
    no next course): every screen is drawn through fill(), which skips null, undefined and false as h() does."""
    js = _js()
    assert "function fill(el, ...children)" in js
    assert not re.search(r"(?<![\w.])app\.replaceChildren\(", js)


def test_the_reader_and_validate_read_chapter_markup_alike():
    """Bold inside italic (`*θέλω να **έρθετε***`) left raw asterisks in 31 explanations of the book, B1 and B2
    (2026-12-08). The reader's inlineParts and chapters.inline_parts must give the same parts for every inline
    text of the open chapters, and none may leave raw markup."""
    import json
    import shutil
    import subprocess

    import pytest

    from oknos import chapters

    texts = ["*θέλω να **έρθετε*** «x»", "***βαθιά** χρώματα* gördün", "**a *b***", "a * b", "[[καλά]] *i [[σπίτι]]*"]
    for pack in sorted((paths.CONTENT_DIR / "open").iterdir()):
        for f in chapters.chapter_files(pack):
            ch = chapters.parse(chapters.read_raw(f))
            assert ch.markup_problems() == [], f.name
            for _, _, b in ch.blocks():
                if isinstance(b, (chapters.Prose, chapters.Tip)):
                    texts += [b.tr, b.en]
    node = shutil.which("node")
    if not node:
        pytest.skip("Node is not installed")
    js = _js()
    start = js.index("function inlineParts(")
    body = js[start:js.index("\nfunction ", start + 1)]
    script = ("const inlineParts = new Function(" + json.dumps(body + "\nreturn inlineParts;") + ")();\n"
              "let d = ''; process.stdin.on('data', c => d += c).on('end', () =>"
              " process.stdout.write(JSON.stringify(JSON.parse(d).map(t => inlineParts(t)))));")
    done = subprocess.run([node, "-e", script], input=json.dumps(texts).encode("utf-8"), capture_output=True)
    assert done.returncode == 0, done.stderr.decode("utf-8", "replace")[-400:]

    def plain(parts):
        return [[k, plain(v) if k in ("b", "i") else v] for k, v in parts]

    got = json.loads(done.stdout.decode("utf-8"))
    for text, parts in zip(texts, got):
        assert parts == plain(chapters.inline_parts(text)), text


def test_the_hover_look_of_what_a_learner_taps_in_a_task_is_for_a_real_pointer_only():
    """iOS keeps :hover on the spot last tapped (PR #1): the options, the Greek keyboard's keys, the
    words of an odd_word line, the gap bank's chips, tappable words and the speaker buttons light up
    on hover only with a mouse or trackpad."""
    import re

    css = (paths.WEB_DIR / "style.css").read_text(encoding="utf-8")
    outside = re.sub(r"@media \(hover: hover\) \{(?:[^{}]|\{[^{}]*\})*\}", "", css)
    for sel in (".option:not(:disabled):hover", ".k:hover", ".odd-w:hover", ".chip-word:hover", ".w:hover", ".speak:hover"):
        assert sel in css and sel not in outside, sel


def test_quest_is_a_separate_static_document_with_one_quiet_entry():
    js = _js()
    assert js.count('href: "/quest/"') == 1
    progress = js[js.index("async function renderProgress("):js.index("function answersButton(")]
    assert 'href: "/quest/"' in progress and 't("quest_mode")' in progress
    shell = (paths.WEB_DIR / "index.html").read_text(encoding="utf-8")
    assert "/quest/" not in shell
    routes = js[js.index("const SCREENS ="):js.index("function navLink(")]
    assert "quest" not in routes.lower()
    assert all(f"{name}: " in routes for name in ("book", "lesson", "practise", "words", "verbs", "exam", "podcast"))
    # Default choices are unchanged. Only a Quest fragment can supply a lesson or tense at boot.
    assert 'location.hash.startsWith("#quest/")' in js and 'await import("./quest/arrive.js")' in js
    assert "practise: () => renderPractise()" in routes and "words: () => renderWords()" in routes
    assert "verbs: (lemma) => renderVerbs(lemma)" in routes
    assert js.count("/api/quest/") == 1
    assert "complete && !ctx.preview" in js and "return complete && run === speakRun" in js
    assert "if (!await say(" in js


def test_quest_localisation_maps_and_panels():
    import json

    root = paths.WEB_DIR / "quest"
    html = (root / "index.html").read_text(encoding="utf-8")
    assert '<dialog id="sheet">' in html and "app.js" not in html
    assets = re.findall(r'(?:src|href)="([^"]+)"', html)
    assert all((root / name).is_file() for name in assets)
    scripts = "\n".join((root / name).read_text(encoding="utf-8") for name in assets if name.endswith(".js"))
    assert "history.pushState" in scripts and "history.replaceState" in scripts and "popstate" in scripts
    assert 'e.key==="Escape"' in scripts and "sheet.showModal()" in scripts and "target.focus(" in scripts
    assert "if (playing!==run) return" in scripts and 'await record("play",block.id)' in scripts
    assert "localService" in scripts and "data-heard" in scripts
    assert '"/api/quest/"' in scripts and 'role="table"' in scripts
    assert not any(token in scripts for token in ("Math.random", "localStorage.setItem", "localhost:"))
    en, tr = (json.loads((root / f"{lang}.json").read_text(encoding="utf-8")) for lang in ("en", "tr"))
    assert en.keys() == tr.keys()
    for key in en:
        assert en[key] and tr[key]
        if isinstance(en[key], list):
            course = json.loads((paths.REPO_ROOT / "curricula" / f"{key}.json").read_text(encoding="utf-8"))
            assert len(en[key]) == len(tr[key]) == len(course["stages"])
        else:
            assert sorted(re.findall(r"{\d+}", en[key])) == sorted(re.findall(r"{\d+}", tr[key]))
    assert set(re.findall(r'\bt\("([a-zA-Z]+)"[,)]', scripts)) <= en.keys()
    for k in ("chapter", "dialogues", "practice", "podcast", "words", "verbs", "check", "review"):
        assert k in en and "cell_" + k in en
    for lang in ("en", "tr"):
        ui = json.loads((paths.WEB_DIR / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
        assert ui["quest_mode"] == (en if lang == "en" else tr)["mode"]


def test_only_a_complete_uninterrupted_dialogue_records_a_play():
    import shutil
    import subprocess

    import pytest

    node = shutil.which("node")
    if not node:
        pytest.skip("Node is not installed")
    js = _js()
    reader = js[js.index("async function speakAll("):js.index("const CHAPTER_BLOCKS =")]
    audio = (paths.WEB_DIR / "quest" / "audio.js").read_text(encoding="utf-8")
    script = reader + audio + """
    const assert = require("node:assert/strict");
    let speakRun = 0;
    const canSpeak = () => true;
    const stopSpeaking = () => speakRun++;
    const say = async text => {
      if (text === "cut") stopSpeaking();
      return text !== "fail";
    };
    const window = {}, enc = encodeURIComponent, icon = t => t, t = k => k;
    const plays = [], record = (event, id) => plays.push([event,id]), message = () => {};
    const button = {dataset:{play:0},setAttribute(){},removeAttribute(){}};
    class Audio {
      pause() {}
      async play() {
        if (this.src.endsWith("cut")) stopAudio();
        else if (this.src.endsWith("fail")) this.onerror();
        else this.onended();
      }
    }
    const selected = {dialogs:[]};
    (async () => {
      for (const lines of [["fail","ok"],["ok","fail"],["cut","ok"],["ok","cut"],["ok","ok"]]) {
        selected.dialogs = [{id:"block",lines:lines.map(el => ({el}))}];
        const done = lines.every(x => x === "ok");
        assert.equal(!!await speakAll(lines),done);
        await playDialogue(button);
        assert.deepEqual(plays,done?[["play","block"]]:[]);
      }
    })().catch(e => { console.error(e); process.exitCode = 1; });
    """
    done = subprocess.run([node], input=script.encode("utf-8"), capture_output=True)
    assert done.returncode == 0, done.stderr.decode("utf-8", "replace")
