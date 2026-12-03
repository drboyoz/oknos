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
