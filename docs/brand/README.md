# The name and the look

## Oknos

**Oknos** (Ὄκνος, said "OK-nos") is the figure of sloth and hesitation in Greek myth. Pausanias (10.29.1–2) describes him in Polygnotus' painting in the Lesche of the Cnidians at Delphi: a man seated, plaiting a rope, while a she-donkey beside him eats the rope as fast as he plaits it. The Ionians said of someone labouring at nothing that he was "plaiting the rope of Oknos".

That is the learner's problem: what you learn unravels unless it is reviewed. The app's job is to stop the donkey. The name also says who the app is for: someone who has struggled to keep studying, not a model student.

In ancient Greek ὄκνος first meant shrinking back, hesitation; in modern Greek οκνηρός means lazy.

The app was called **Greek Coach** until 2026-11-21. The old command (`greek-coach`), the old environment variables (`GREEK_COACH_*`), the old database name (`learner/greek-coach.db`) and the old cache folder still work; the files are renamed the first time the app uses them.

Checked on 2026-11-21: no OKNOS trademark found in the US aggregators, and `oknos` was free on PyPI, npm and GitHub. This was not a legal search: the EU and Greek registers (TMview) were not checked.

## The look

The direction is Aegean: paper white, ink, Aegean blue, with olive and terracotta for right and wrong, and a thin meander as an optional motif. The colours are the tokens at the top of `web/style.css` (light and dark). Headings, Greek text and the wordmark use Noto Serif (shipped in `web/fonts/`); the interface uses the system font.

**Tagline:** "Learn Greek the lazy way. Your agent does the rest." Second line: "You plait the rope. The donkey carries the load."

## The design system: "Defter" (the notebook), 2026-12-02

Chosen by the maintainer from three directions (notebook, Aegean tiles, workbench), with two borrowings: from the Aegean tiles, the home's deep-Aegean today tile; from the workbench, its table. The app reads like a well-set book: paper and ink, serif headings, hairlines instead of boxes, no shadow on the page, one accent for the one thing to do. Everything is a token or a component at the top of `web/style.css`; a screen's own section only lays things out. **A new screen needs no new colour, size, radius or shadow, and no new kind of box.**

**Tokens**

| | Values |
|---|---|
| Type | 13 / 15 / 17 (body) / 21 / 28 / 40 / 56, a fourth apart: `--t-xs` … `--t-3xl` (`--t-read` = 21, Greek to read; `--t-2xs` = 12, a tab's or a badge's caption). Headings in Noto Serif, weight 500; the interface in the system sans; Greek in the serif. |
| Space | 4 / 8 / 12 / 16 / 24 / 32 / 48 / 64: `--s1` … `--s8` |
| Radius | 6 px for a control (`--r-sm`, also `--r-pill`: nothing is a pill), 10 px for a sheet (`--r-md`), 4 px for a badge (`--r-xs`) |
| Elevation | none on the page (`--e-1` is `none`); `--e-0` a switch's knob; `--e-2` what floats (a popover, a sheet from below, the chat panel); the today tile has its own soft shadow |
| Stroke | icons 1.5 px (`--icon-w`) |

**Colours** (light / dark)

| Token | Light | Dark | Means |
|---|---|---|---|
| `--bg` (paper) | #f6f2ea | #141a1e | the page |
| `--surface` | #fffdf8 | #1a2126 | a sheet on the paper |
| `--ink` / `--muted` | #1e2a32 / #5d6970 | #ebe5da / #9ba4a9 | text; muted is 5.1:1 on the page (AA) |
| `--line` / `--line-strong` | #e2dacb / #cfc4ae | #2a3338 / #3a454b | the hairline; a control's edge, a heading's rule |
| `--accent` (Aegean blue) | #1f5f8b | #86b8dc | the one thing to do, links, the screen you are on |
| `--good` (olive) | #4f7227 | #a7c879 | right, learned, above the pass line |
| `--bad` (terracotta) | #b0503a | #e59b85 | wrong, and only wrong (and below the pass line) |
| `--hero` | #22699a → #174a6d | #1d4f74 → #12324a | the gradient of the home's today tile, and nothing else |

**Components**

- **The sheet** (`.tile` and the older screens' boxes: `.card`, `.panel`, `.bk-tile`, `.pg-panel`, `.set-group` …, all in one rule): the surface, a hairline, 10 px corners, no shadow.
- **The one raised panel:** the home's today tile (`.hero`: the Aegean gradient, a faint meander at its foot, its primary button in the paper colour). On Koç the suggestion (`.proposal`) is a sheet with a 3 px Aegean edge. Inside a sheet: `.inset`. Above: the overlay look.
- **The home:** columns split by a hairline (`.cols`), a row of three numbers like a newspaper's (`.stats`), the coach's note as a quote in the serif's italic.
- **Koç:** a list, not tiles: groups under a serif heading on a rule (`.co-group`), a row per action (`.act`: icon, what it does, a `.meta` line of time and cost in words, one button at the right), runs as rows with a state ring, "what to say" as a list of two columns (`.say`).
- **Buttons:** `.primary` (filled), `.secondary` (an outline), `.link-button` (quiet), `.icon-btn`; sizes `.small-btn` (a size only, never a colour), the default, and `.start` (large). 6 px corners.
- **The table** (from the workbench): `.tbl` and the rows of Progress and Exam (`.pg-area-row`, `.pg-unit`, `.pg-weak li`, `.exam-unit`): rows on hairlines, numbers right-aligned in figures of one width (`.num`), a state as a dot and its words (`.st`, `stateMark` in `app.js`). The readiness bar (`.rbar`) is a 6 px line, its range tinted, the estimate a small ring.
- **Small things:** one badge (`.chip`, `.pill`, `.date-chip`, `.tag`: a thin outline), one choice chip (`.choice`, `.rep-chip`, `.chat-chip`), one segmented control (`.lang-switch`, `.set-seg`, `.segmented`: an outlined row, the chosen one in ink), one switch (`.set-switch` on a checkbox, `.co-switch` on a button), one label (`.eyebrow`: 13 px semibold muted, never in capitals), one page head (`.page-head` and the screens' `*-head`, the title in the serif), one field look, `.empty-state`.
- **The shell:** the sidebar sits on the paper behind a hairline; the screen you are on is ink on a faint tint, its icon in the accent. On a phone the tab bar is on the paper under one hairline. Every page keeps room at its foot for the chat button (and the tab bar), so neither covers the last row.
- **Noto Serif ships with the app:** `web/fonts/noto-serif.woff2` (56 KB: Latin, Latin Extended-A and Greek, weights 400–700, made from the cached font with fontTools), under the SIL Open Font Licence (`web/fonts/OFL.txt`), so headings and Greek look the same on every computer.

## Three marks, three roles

| Mark | Role | Files |
|---|---|---|
| **The rope ring** | The logo: the lockup, the README, the social preview, the app bar. Also progress: a stage's ring closes as it is learned, and the session bar is a plaited rope. | `oknos-lockup-{light,dark}.svg`, `oknos-mark-{light,dark}.svg`, `oknos-mark-small-{light,dark}.svg` (16–32 px) |
| **The donkey** | The mascot, standing for the agent ("works like a donkey"). Only where the agent has done something: the coach's note, feedback ready, an empty day, "how it works". Never in the logo. Three moods, shown by the ears. | `donkey-{ready,working,resting}-{light,dark}.svg` |
| **Ὄ** | The app icon and favicon: an omicron whose breathing (short ear) and accent (long ear) are a donkey's ears, splayed sideways. It also reads as the Turkish ö. Linen on an Aegean tile. | `oknos-icon.svg` (also `web/favicon.svg`), `oknos-o-{light,dark}.svg` |

Also: `meander.svg` (a repeatable border tile) and `social-preview.png` (1280×640, for GitHub's social preview: the lockup and tagline beside two cards from the app, made with the README's screenshots by `scripts/readme_images.py`, see `docs/DEVELOPING.md`).

In a README, show the light or dark file with `<picture>` and `prefers-color-scheme`. Inline in the app, give each rope's mask a unique id.

In the app, `web/app.js` draws them with the same geometry, in the theme's colours: `ropeBar` (every progress bar: the session, a stage, the book), `ropeRing` (a stage's ring in the book and on the home screen, with its number inside), `donkey` (the coach's note, the end of a session, an empty screen) and `icon` (one line style for the theme switch, the flag, the book and the lock; no emoji).

## Remaking the files

All of them come from one script, so a change is made there, never by hand in an SVG:

```
uv run --with fonttools python scripts/make_brand.py
```

It needs Noto Serif (SIL Open Font Licence) in `.cache/oknos/fonts/`, from <https://github.com/google/fonts/tree/main/ofl/notoserif>; the wordmark is turned into outlines, so the font is not needed to show it. The social preview is made with the README's screenshots, by `scripts/readme_images.py`.
