"""Quest mode. The projection only reads. Study events separately latch first finishes."""

from collections import Counter, defaultdict
from hashlib import sha256
from math import ceil
from statistics import median

from oknos import curriculum, db, levels, listens, podcast, scheduler, session, voice
from oknos.packs import FormItem, VocabItem

REQUIRED = ("chapter", "dialogues", "practice", "podcast")
DEFAULT_TARGET = 2  # SM-2 reaches six days on the second consecutive correct answer.
MIN_SAMPLE = 5     # Do not let one or two unusual cards set a learner's goal.


def dialogues(ch):
    """Stable across reordering, translation, scene and markup edits. New audio needs a new listen."""
    blocks = {}
    occurrences = Counter()
    for sec in ch.sections if ch else ():
        for b in sec.blocks:
            if b.type == "dialogue":
                script = [(line.who, line.el) for line in b.lines]
                digest = sha256(repr(script).encode()).hexdigest()[:24]
                occurrences[digest] += 1
                blocks[f"{digest}-{occurrences[digest]}"] = b
    return blocks


def record_dialogue(conn, catalog, cur, stage, event, block_id=None):
    ids = dialogues(catalog.chapter(cur.id, stage))
    if not ids or event not in ("play", "self", "undo") or (event == "play" and block_id not in ids):
        raise ValueError("unknown dialogue or event")
    with conn:
        if event == "undo":
            conn.execute("DELETE FROM dialogue_listens WHERE curriculum=? AND stage=? AND source='self'",
                         (cur.id, stage))
        else:
            # A play upgrades a self-report. The reverse, repeated plays and undo cannot erase it.
            conn.executemany("""
                INSERT INTO dialogue_listens VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(curriculum, stage, block_id) DO UPDATE SET source='play', heard_at=excluded.heard_at
                WHERE dialogue_listens.source='self' AND excluded.source='play'
            """, [(cur.id, stage, key, db.now(), event) for key in ([block_id] if event == "play" else ids)])
        remember(conn, catalog, [cur])


def study_level(conn, catalog):
    """The learner's stage when answering, even while reviewing a much earlier card."""
    p = curriculum.progress(conn, catalog)
    return p.stages[p.current]["level"] if p else session.learner_level()


def _episodes(conn, catalog, lang):
    heard = listens.all_listens(conn)
    out = defaultdict(list)
    for ep in podcast.course_episodes(curriculum.usable(catalog)):
        if ep["id"] in heard:
            ep.update(listens.status(heard[ep["id"]], ep.get("rendered")))
        else:
            ep.update(status="unplayed", position=0, earlier=False)
        if ep["kind"] == "chapter":
            out[ep["curriculum"], ep["stage"], "podcast"].append(ep)
        else:
            for c in ep["covers"]:
                out[c["curriculum_id"], c["stage_id"], "review"].append(ep)
    # All editions count. Prefer a finished or resumed one, then the preferred language and newest.
    for editions in out.values():
        editions.sort(key=lambda e: (e["status"] == "listened", e["status"] == "in_progress",
                                     e["lang"] == lang, not e.get("stale")), reverse=True)
    return out


def _evidence(conn, cid):
    finishes = dict(conn.execute("SELECT stage, finished_at FROM quest_finishes WHERE curriculum=?", (cid,)))
    heard = {(s, k): source for s, k, source in conn.execute(
        "SELECT stage, block_id, source FROM dialogue_listens WHERE curriculum=?", (cid,))}
    return finishes, heard


def _task(done, total=1, started=False):
    status = "absent" if not total else "done" if done == total else "started" if done or started else "left"
    return {"done": int(done), "total": total, "left": total - done, "status": status}


def _voyage(st, blocks, heard, episodes):
    ch = st["chapter"]
    return {
        "chapter": _task(bool(ch and ch["read"]), int(bool(ch)), ch and ch["opened"]),
        "dialogues": _task(sum((st["id"], key) in heard for key in blocks), len(blocks)),
        "practice": _task(st["mastered"], started=st["tried"]),
        "podcast": _listening(episodes),
    }


def _listening(episodes):
    return _task(any(e["status"] == "listened" for e in episodes), int(bool(episodes)),
                 any(e["status"] == "in_progress" for e in episodes))


def _missing(tasks):
    return [k for k in REQUIRED if tasks[k]["left"]]


def remember(conn, catalog, courses=None, *, item_key=None):
    """Run on writes and startup, never from GET. Cards can also close a later review
    or a quest in a different course. Avoid scanning podcasts until the other gates pass.
    The caller owns the transaction.
    """
    episodes = None
    if courses is None:
        courses = curriculum.usable(catalog).values()
    for cur in courses:
        affected = None
        if item_key:
            assigned, pooled = curriculum.placed(cur, catalog)
            if assigned.get(item_key) is None or item_key in pooled:
                continue
            owner = cur.stages[assigned[item_key]].id
            affected = {owner} | {s.id for s in cur.stages if owner in s.review_of}
        finishes, heard = _evidence(conn, cur.id)
        if affected is not None and affected <= finishes.keys():
            continue
        for st in curriculum.progress(conn, catalog, cur).stages:
            sid = st["id"]
            if affected is not None and sid not in affected:
                continue
            if sid in finishes or not st["mastered"] or (st["chapter"] and not st["chapter"]["read"]):
                continue
            blocks = dialogues(catalog.chapter(cur.id, sid))
            if any((sid, key) not in heard for key in blocks):
                continue
            if episodes is None:
                episodes = _episodes(conn, catalog, None)
            if not _missing(_voyage(st, blocks, heard, episodes[cur.id, sid, "podcast"])):
                conn.execute("INSERT OR IGNORE INTO quest_finishes VALUES (?, ?, ?)", (cur.id, sid, db.now()))


def _repetitions(conn, catalog, prog, states):
    """Replay the first crossing only, counting correct answers including those before a lapse.
    The learned threshold depends on the streak, not ease, speed or hints. Later drilling
    cannot inflate the estimate. Calibrate across the learner's forms, even in other courses.
    """
    forms = {k: item for k, (_, item) in catalog.items.items()
             if isinstance(item, FormItem) and item.cue and item.cue.lemma and item.status == "ok"}
    by_lemma = {}
    placed = [(i, key) for key, i in prog.assigned.items() if i is not None]
    for i, key in sorted(placed):
        if key not in forms:
            continue
        item = forms[key]
        v = by_lemma.setdefault(item.cue.lemma, {"lemma": item.cue.lemma, "first_stage": i,
                                                "forms": [], "answers": Counter()})
        if len(v["forms"]) < 3:
            v["forms"].append(next(iter(item.answer.values()))[0])
    sample = []
    correct, streak = Counter(), Counter()
    for key, level, right in conn.execute("""
        SELECT a.item_key, a.study_level, a.correct FROM attempts a
        JOIN items i USING(item_key) WHERE i.type='form' AND a.correct IS NOT NULL ORDER BY a.id
    """):
        if key not in forms:
            continue
        lemma = forms[key].cue.lemma
        idx = prog.assigned.get(key)
        if level is None and idx is not None:
            level = prog.stages[idx]["level"]
        if lemma in by_lemma and level:
            by_lemma[lemma]["answers"][level] += 1
        if key not in states or streak[key] >= 2:
            continue
        correct[key] += right
        streak[key] = streak[key] + 1 if right else 0
        if streak[key] == 2 and (states[key].interval_days >= curriculum.SECURE_DAYS or states[key].lapses):
            sample.append(correct[key])
    measured = len(sample) >= MIN_SAMPLE
    return list(by_lemma.values()), {"value": ceil(median(sample)) if measured else DEFAULT_TARGET,
                                     "sample": len(sample), "minimum": MIN_SAMPLE,
                                     "source": "median" if measured else "default"}


def _cards(catalog, prog, states, lang):
    cards = defaultdict(list)
    checks = Counter()
    for key, idx in prog.assigned.items():
        if idx is None or key in prog.pooled:
            continue
        item = catalog.items[key][1]
        if item.status != "ok":
            continue
        if item.type not in ("write", "speak"):
            checks[idx] += 1
        if not curriculum.core(item):
            continue
        word = isinstance(item, VocabItem)
        status = session.status_of(states.get(key))
        card = {"key": key, "status": status, "learned": status in ("secure", "known")}
        if word:
            card.update(el=item.el, meaning=session.meaning(item, lang))
        else:
            card.update(text=item.text, answers={n: options[0] for n, options in item.answer.items()},
                        lemma=item.cue.lemma if item.cue else None, tense=item.cue.tense if item.cue else None)
        cards[idx, "words" if word else "verbs"].append(card)
    return cards, checks


def _totals(rows):
    main = [st for st in rows if not st["optional"]]
    begun = any(a["status"] in ("done", "started") for st in main for a in st["activities"].values())
    result = {"quests": _task(sum(st["finished"] for st in main), len(main), begun)}
    for key in (*REQUIRED, "words", "verbs", "check", "review"):
        tasks = [st["activities"][key] for st in main]
        result[key] = _task(sum(t["done"] for t in tasks), sum(t["total"] for t in tasks),
                            any(t["status"] == "started" for t in tasks))
    result["percent"] = result["quests"]["done"] * 100 // max(1, len(main))
    result["remaining"] = {st["id"]: st["missing"] for st in main if not st["finished"]}
    return result


def projection(conn, catalog, cur, lang, podcast_lang):
    p = curriculum.progress(conn, catalog, cur)
    states = scheduler.all_states(conn)
    cards, sizes = _cards(catalog, p, states, lang)
    finishes, heard = _evidence(conn, cur.id)
    episodes = _episodes(conn, catalog, podcast_lang)
    checks = defaultdict(list)
    # Automatic gate and level credits have no session. They pass practice, not the optional test.
    for row in conn.execute("SELECT stage, passed, score FROM stage_checks WHERE curriculum=? "
                            "AND session_id IS NOT NULL ORDER BY id", (cur.id,)):
        checks[row["stage"]].append(row)
    for i, st in enumerate(p.stages):
        sid = st["id"]
        ch = catalog.chapter(cur.id, sid)
        blocks = dialogues(ch)
        lesson = episodes[cur.id, sid, "podcast"]
        reviews = episodes[cur.id, sid, "review"]
        tasks = _voyage(st, blocks, heard, lesson)
        tasks["review"] = _listening(reviews)
        tasks["check"] = _task(any(r["passed"] for r in checks[sid]), int(bool(sizes[i])), checks[sid])
        st.update(activities=tasks, goal=ceil(st["core"] * curriculum.MASTERY), taught=i in p.taught,
                  check_size=min(sizes[i], curriculum.CHECK_SIZE), check_available=i <= p.current + 1,
                  check_score=checks[sid][-1]["score"] if checks[sid] else None,
                  finished_at=finishes.get(sid), finished=sid in finishes or not _missing(tasks),
                  missing=[] if sid in finishes else _missing(tasks), podcast=lesson[0] if lesson else None,
                  reviews=reviews, dialogs=[], samples={}, practice_keys={})
        if ch:
            st["intro"] = next((getattr(b, lang) for sec in ch.sections for b in sec.blocks if b.type == "prose"), "")
        for key, b in blocks.items():
            st["dialogs"].append({"id": key, "source": heard.get((sid, key)),
                                  "picture": f"/pictures/{catalog.chapters[(cur.id, sid)][0].id}/{b.picture}" if b.picture else None,
                                  "setting": b.setting.model_dump() if b.setting else None,
                                  "lines": [ln.model_dump() | {"role": voice.role_of(ln.who)} for ln in b.lines]})
        for kind in ("words", "verbs"):
            own = sorted(cards[i, kind], key=lambda c: c["learned"])
            tasks[kind] = _task(sum(c["learned"] for c in own), len(own), any(c["status"] != "new" for c in own))
            st["samples"][kind] = own[:3]
            if kind == "verbs":
                st["verb"] = next((c for c in own if c["lemma"] and c["tense"]), None)
            if i <= p.current and i in p.taught:
                st["practice_keys"][kind] = [c["key"] for c in own if not c["learned"]] or [c["key"] for c in own]
        required = [k for k in REQUIRED if tasks[k]["total"]]
        st["quest"] = _task(len(required) - len(st["missing"]), len(required),
                            any(task["status"] == "started" for task in tasks.values()))
        indices = [cur.index(s) for s in cur.stages[i].review_of] + [i]
        gate = [c for j in indices for kind in ("words", "verbs") for c in cards[j, kind]]
        st["examples"] = sorted(gate, key=lambda c: c["learned"])[:3]
        if st["review"] and i <= p.current and i in p.taught:
            st["practice_keys"]["review"] = [c["key"] for c in gate if c["status"] == "new"
                                               or not states[c["key"]].reps][:20]
    verbs, target = _repetitions(conn, catalog, p, states)
    groups = {l: _totals([s for s in p.stages if s["level"] == l]) for l in dict.fromkeys(s.level for s in cur.stages)}
    return {"curriculum": cur.id, "title": cur.title.model_dump(), "current": p.stages[p.current]["id"],
            "levels": groups, "totals": _totals(p.stages), "stages": p.stages, "tests": levels.view(conn, catalog, p),
            "verbs": verbs, "target": target, "check_pass": curriculum.CHECK_PASS}
