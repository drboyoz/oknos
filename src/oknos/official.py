"""The official exam papers (docs/OFFICIAL-PAPERS.md): what the exam screen says about them.

The papers are never in the repository. The learner's agent downloads and converts them, with
the learner's yes, into a private pack `content/private/official-<exam>/` whose `pack.json`
says `"mock_only": true`: its items are kept for its mocks (`mocks/*.json`), and its
`samples/*.json` hold each task's worked example as the paper prints it (question 0, answered
in the paper itself, so showing it spoils nothing).

This module only reads that local copy: which papers are installed, how many questions, how
many wait for review, and a few worked examples to show. Everything it returns comes from the
learner's own computer.
"""

from __future__ import annotations

import json
import logging

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from oknos.packs import Catalog, Pack, Text

log = logging.getLogger(__name__)

# Where each exam's papers come from, and whether the module may convert them (section 2 of
# docs/OFFICIAL-PAPERS.md): the Ministry's A2 + history papers may be turned into mocks on the
# learner's computer; the Centre for the Greek Language forbids adapting its B1 samples without
# written permission, so those are only pointed to.
SOURCES = {
    "a2ltr": {"publisher": "ministry", "url": "https://gsvetlly.minedu.gov.gr/ellinomatheia",
              "convert": True, "session_mb": 75},
    "b1-keg": {"publisher": "keg", "url": "https://www.greek-language.gr/certification/node/12.html",
               "convert": False, "session_mb": None},
}

SAMPLES_SHOWN = 4


class Sample(BaseModel):
    model_config = ConfigDict(extra="forbid")

    paper: str = Field(min_length=1)
    task: str = Field(min_length=1)
    rubric: Text | None = None
    question: str = Field(min_length=1)
    answer: str = Field(min_length=1)


_samples = TypeAdapter(list[Sample])


def samples(pack: Pack) -> list[Sample]:
    """The pack's worked examples (samples/*.json); a broken file is logged and skipped."""
    out: list[Sample] = []
    folder = pack.path / "samples"
    for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        try:
            out.extend(_samples.validate_python(json.loads(path.read_text(encoding="utf-8-sig"))))
        except (OSError, json.JSONDecodeError, ValidationError) as e:
            log.warning("samples %s skipped: %s", path, e.__class__.__name__)
    return out


def packs_for(catalog: Catalog, exam: str) -> list[Pack]:
    return [p for p in catalog.packs if p.manifest.mock_only and exam in p.manifest.exam_blueprints]


def _spread(found: list[Sample], unit_of) -> list[Sample]:
    """A few examples from different parts of the exam, newest paper first."""
    found = sorted(found, key=lambda s: s.paper, reverse=True)
    out, units = [], set()
    for s in found:
        u = unit_of(s.task)
        if u not in units:
            out.append(s)
            units.add(u)
    for s in found:
        if len(out) >= SAMPLES_SHOWN:
            break
        if s not in out:
            out.append(s)
    return out[:SAMPLES_SHOWN]


def overview(catalog: Catalog, defined: list[dict], runs: list[dict]) -> list[dict]:
    """Per exam: where its papers come from, whether they may be converted, and what is installed
    on this computer (papers, questions, questions held back for review, worked examples)."""
    from oknos import exams

    out = []
    for bp in exams.load_blueprints().values():
        src = SOURCES.get(bp.id, {"publisher": None, "url": None, "convert": False, "session_mb": None})
        packs = packs_for(catalog, bp.id)
        pack_dirs = {p.path.name for p in packs}
        papers = []
        for d in defined:
            if d.get("official") and d.get("pack") in pack_dirs and d["blueprint"] == bp.id:
                done = any(r["mock_id"] == d["id"] and r["status"] != "running" for r in runs)
                papers.append({"id": d["id"], "title": d["title"], "created": d["created"],
                               "held_back": d.get("held_back", 0), "taken": done})
        items = [i for p in packs for i in p.items.values()]
        unit_of = lambda task: task.split(".")[1] if task.count(".") >= 2 else task  # noqa: E731
        shown = _spread([s for p in packs for s in samples(p)], unit_of)
        out.append({
            "exam": bp.id, "short": bp.short, "publisher": src["publisher"], "url": src["url"],
            "convert": src["convert"], "session_mb": src["session_mb"],
            "installed": bool(packs), "papers": papers,
            "questions": len([i for i in items if i.status == "ok"]),
            "needs_review": len([i for i in items if i.status == "needs_review"]),
            "samples": [{"paper": s.paper, "task": s.task, "unit": unit_of(s.task),
                         "rubric": s.rubric.model_dump() if s.rubric else None,
                         "question": s.question, "answer": s.answer} for s in shown],
        })
    return out


def pack_checks(pack: Pack) -> tuple[list[str], list[str]]:
    """`oknos validate` for a pack's mocks/ and samples/ (problems, notes): every mock file is a
    valid mock of one of the pack's exams, names only this pack's items, tags each with a task of
    its section's unit; the notes count each task's questions against the blueprint."""
    from collections import Counter

    from oknos import coachfiles, exams, mock

    problems: list[str] = []
    notes: list[str] = []
    name = pack.path.name
    bps = exams.load_blueprints(levels=True)
    in_mocks: set[str] = set()
    folder = pack.path / "mocks"
    files = sorted(folder.glob("*.json")) if folder.is_dir() else []
    for path in files:
        rel = f"{name}/mocks/{path.name}"
        try:
            m = coachfiles.MockDef.model_validate(json.loads(path.read_text(encoding="utf-8-sig")))
        except (OSError, json.JSONDecodeError, ValidationError) as e:
            problems.append(f"{rel}: not a valid mock ({e.__class__.__name__}: {str(e).splitlines()[0]})")
            continue
        if m.id != path.stem:
            problems.append(f"{rel}: the id '{m.id}' must be the file name")
        bp = bps.get(m.blueprint)
        if bp is None:
            problems.append(f"{rel}: unknown exam '{m.blueprint}'")
            continue
        counts: Counter[str] = Counter()
        split: dict[str, float] = {}
        for s in m.sections:
            unit = bp.unit(s.unit)
            if unit is None:
                problems.append(f"{rel}: {bp.id} has no unit '{s.unit}'")
                continue
            problems += [f"{rel}: {p}" for p in mock.split_problems(s, unit)]
            split.update(s.points or {})
            for key in s.items:
                in_mocks.add(key)
                pack_id, _, item_id = key.partition("/")
                item = pack.items.get(item_id) if pack_id == pack.id else None
                if item is None:
                    problems.append(f"{rel}: '{key}' is not an item of this pack")
                    continue
                spec = bp.task_for_tag(item.exam_task, unit)
                if spec is None:
                    problems.append(f"{rel}: '{key}' is tagged {item.exam_task}, not a task of {s.unit}")
                    continue
                if item.status != "ok":
                    notes.append(f"{rel}: '{key}' is {item.status}; the mock runs without it")
                    continue
                counts[spec.id] += mock.parts_of(item)
        for u in bp.units:
            for t in u.tasks:
                if counts.get(t.id, 0) != t.questions:
                    worth = f", worth {split[t.id]:g} points in this paper" if t.id in split else ""
                    notes.append(f"{rel}: {t.id} has {counts.get(t.id, 0)} question(s){worth}; "
                                 f"the blueprint says {t.questions}")
    if pack.manifest.mock_only:
        if not files:
            notes.append(f"{name}: mock_only, but there is no mock in mocks/: its items are never shown")
        loose = sorted(k for k in pack.items if f"{pack.id}/{k}" not in in_mocks)
        if loose:
            notes.append(f"{name}: {len(loose)} item(s) in no mock, so never shown ({', '.join(loose[:5])})")
    sfolder = pack.path / "samples"
    task_ids = {t.id for bp in bps.values() for u in bp.units for t in u.tasks}
    for path in sorted(sfolder.glob("*.json")) if sfolder.is_dir() else []:
        try:
            found = _samples.validate_python(json.loads(path.read_text(encoding="utf-8-sig")))
        except (OSError, json.JSONDecodeError, ValidationError) as e:
            problems.append(f"{name}/samples/{path.name}: not a valid list of samples ({e.__class__.__name__})")
            continue
        for s in found:
            if s.task not in task_ids:
                problems.append(f"{name}/samples/{path.name}: unknown task '{s.task}'")
    return problems, notes
