"""Text out of what the learner brings (`learner/inbox/`): cheap, local, cached, for the agent to read first.

A photo of a letter, a PDF from an office, a Word handout or a spreadsheet costs an agent many tokens to read as
pictures, and the same file is often read twice (the chat, then the capture run). So `oknos extract` does the
cheap part on this computer and leaves only the hard part to the agent's own eyes (the hybrid, AGENTS.md):

- plain files (txt, md, csv, tsv, json, html), Word (docx), Excel (xlsx) and PowerPoint (pptx): read directly,
  tables kept as Markdown tables;
- a PDF: its text layer, with `pdftotext -layout` (poppler; Git for Windows ships it) or `pypdf` when installed;
- a photo or a scanned page: OCR with Tesseract (Greek, English and Turkish) when it is installed.

Whatever could not be read well enough is marked `needs_vision`, with the reason: a page with no text layer and no
OCR, OCR of low confidence, a layout (a timetable, a bill) that plain text loses. The agent then looks at that page
or picture itself, and only at that one.

Results are cached by the file's content in `learner/extract/<sha>.md` (the text) and `.json` (what was done), so
a second reader pays nothing, and a file moved to `inbox/done/` keeps its extraction. Nothing leaves the computer.
"""
from __future__ import annotations

import csv
import hashlib
import html.parser
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from . import db, paths

VERSION = 1                      # raise when the output changes, so old cache entries are redone
MAX_CHARS = 200_000              # an extraction longer than this is cut, with a note
MAX_ROWS = 400                   # rows of one table or sheet
MIN_PAGE_CHARS = 25              # a PDF page with less text than this has no real text layer
OCR_MIN_CONF = 65                # mean word confidence (0-100) under which OCR is not trusted
OCR_LANGS = ("ell", "eng", "tur")

TEXT = {".txt", ".md", ".markdown", ".text"}
TABLE = {".csv", ".tsv"}
OFFICE = {".docx", ".xlsx", ".pptx"}
IMAGE = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".tif", ".tiff", ".bmp"}
VISION = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".pdf"}     # what an agent can look at itself
OTHER = {".json", ".html", ".htm", ".pdf"}
SUPPORTED = TEXT | TABLE | OFFICE | IMAGE | OTHER
UNSUPPORTED_HINT = {
    ".heic": "an iPhone photo format: save or send it as JPEG",
    ".heif": "an iPhone photo format: save or send it as JPEG",
    ".doc": "an old Word format: save it as .docx or PDF",
    ".xls": "an old Excel format: save it as .xlsx or CSV",
    ".ppt": "an old PowerPoint format: save it as .pptx or PDF",
    ".odt": "an OpenDocument file: save it as .docx or PDF",
}

LAYOUT_HINT = ("OCR keeps the reading order but not table columns: if the layout matters (a timetable, a bill, "
               "a form), look at the picture itself.")


# ---------- where ----------

def cache_dir() -> Path:
    return paths.learner_dir() / "extract"


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()[:16]


def _rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(paths.learner_dir()).as_posix()
    except ValueError:
        return str(path)


# ---------- tools on this computer ----------

def _exe(name: str, extra: list[Path]) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    for folder in extra:
        for candidate in (folder / f"{name}.exe", folder / name):
            if candidate.is_file():
                return str(candidate)
    return None


def tesseract() -> str | None:
    override = paths.env("TESSERACT")
    if override is not None:
        return override or None       # tests: "" means not installed
    pf = [Path(os.environ.get(v, "")) for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA") if os.environ.get(v)]
    return _exe("tesseract", [p / "Tesseract-OCR" for p in pf] + [p / "Programs" / "Tesseract-OCR" for p in pf]
                + [Path("/opt/homebrew/bin"), Path("/usr/local/bin")])


def pdftotext() -> str | None:
    override = paths.env("PDFTOTEXT")
    if override is not None:
        return override or None
    pf = [Path(os.environ.get(v, "")) for v in ("ProgramFiles", "ProgramFiles(x86)") if os.environ.get(v)]
    return _exe("pdftotext", [p / "Git" / "mingw64" / "bin" for p in pf] + [Path("/opt/homebrew/bin"), Path("/usr/local/bin")])


def _pypdf():
    try:
        import pypdf  # optional: not a dependency of the app
        return pypdf
    except ImportError:
        return None


_langs: dict[str, str] = {}


def ocr_langs(exe: str) -> str:
    if exe not in _langs:
        try:
            out = subprocess.run([exe, "--list-langs"], capture_output=True, text=True, timeout=20,
                                 creationflags=_NO_WINDOW).stdout
            have = {l.strip() for l in out.splitlines()}
        except (OSError, subprocess.SubprocessError):
            have = set()
        _langs[exe] = "+".join(l for l in OCR_LANGS if l in have) or "eng"
    return _langs[exe]


_NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def tools() -> dict:
    t = tesseract()
    return {"tesseract": bool(t), "ocr_langs": ocr_langs(t) if t else None,
            "pdftotext": bool(pdftotext()), "pypdf": _pypdf() is not None}


# ---------- small readers ----------

def _decode(data: bytes) -> str:
    for enc in ("utf-8-sig", "utf-16") if data[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig",):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            pass
    return data.decode("cp1253", errors="replace")    # Greek Windows, the usual other encoding


def _cell(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def md_table(rows: list[list[str]]) -> str:
    rows = [r for r in rows if any(str(c).strip() for c in r)]
    if not rows:
        return ""
    cut = len(rows) > MAX_ROWS
    rows = rows[:MAX_ROWS]
    width = max(len(r) for r in rows)
    rows = [[_cell(c) for c in r] + [""] * (width - len(r)) for r in rows]
    out = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * width]
    out += ["| " + " | ".join(r) + " |" for r in rows[1:]]
    if cut:
        out.append(f"\n(only the first {MAX_ROWS} rows)")
    return "\n".join(out)


def _broken(text: str) -> bool:
    """A text layer that is there but unreadable: glyph ids, replacement characters, private-use letters."""
    if "(cid:" in text:
        return True
    letters = [c for c in text if not c.isspace()]
    if not letters:
        return False
    bad = sum(1 for c in letters if c == "�" or 0xE000 <= ord(c) <= 0xF8FF)
    return bad / len(letters) > 0.05


class _Strip(html.parser.HTMLParser):
    SKIP = {"script", "style", "head"}
    BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "table", "section", "article"}

    def __init__(self):
        super().__init__()
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        elif tag in self.BLOCK:
            self.out.append("\n")
        elif tag in ("td", "th"):
            self.out.append(" | ")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def _html_text(raw: str) -> str:
    p = _Strip()
    p.feed(raw)
    return re.sub(r"\n\s*\n+", "\n\n", "".join(p.out)).strip()


# ---------- Office files (zip + XML, no library) ----------

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def _w_text(el) -> str:
    out = []
    for node in el.iter():
        if node.tag == W + "t" and node.text:
            out.append(node.text)
        elif node.tag == W + "tab":
            out.append("\t")
        elif node.tag in (W + "br", W + "cr"):
            out.append("\n")
    return "".join(out)


def _docx(path: Path) -> str:
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    body = root.find(W + "body")
    blocks = []
    for el in list(body) if body is not None else []:
        if el.tag == W + "p":
            text = _w_text(el).strip()
            if text:
                blocks.append(text)
        elif el.tag == W + "tbl":
            rows = [[" ".join(_w_text(p).strip() for p in tc.iter(W + "p")).strip() for tc in tr.findall(W + "tc")]
                    for tr in el.findall(W + "tr")]
            table = md_table(rows)
            if table:
                blocks.append(table)
    return "\n\n".join(blocks)


def _col(ref: str) -> int:
    n = 0
    for ch in re.match(r"[A-Z]+", ref or "A").group(0):
        n = n * 26 + ord(ch) - 64
    return n - 1


def _xlsx(path: Path) -> str:
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        shared = []
        if "xl/sharedStrings.xml" in names:
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(S + "si"):
                shared.append("".join(t.text or "" for t in si.iter(S + "t")))
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        rels = {}
        if "xl/_rels/workbook.xml.rels" in names:
            for rel in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")):
                rels[rel.get("Id")] = rel.get("Target", "").lstrip("/").removeprefix("xl/")
        parts = []
        for i, sheet in enumerate(wb.iter(S + "sheet")):
            target = rels.get(sheet.get(R + "id")) or f"worksheets/sheet{i + 1}.xml"
            name = f"xl/{target}"
            if name not in names:
                continue
            rows = []
            for row in ET.fromstring(z.read(name)).iter(S + "row"):
                cells: dict[int, str] = {}
                for c in row.findall(S + "c"):
                    kind, v = c.get("t"), c.find(S + "v")
                    if kind == "s" and v is not None and v.text and v.text.isdigit() and int(v.text) < len(shared):
                        val = shared[int(v.text)]
                    elif kind == "inlineStr":
                        val = "".join(t.text or "" for t in c.iter(S + "t"))
                    else:
                        val = v.text if v is not None and v.text else ""
                    cells[_col(c.get("r"))] = val
                if cells:
                    rows.append([cells.get(j, "") for j in range(max(cells) + 1)])
                if len(rows) > MAX_ROWS:
                    break
            table = md_table(rows)
            if table:
                parts.append(f"## Sheet: {sheet.get('name') or i + 1}\n\n{table}")
    return "\n\n".join(parts)


def _pptx(path: Path) -> str:
    with zipfile.ZipFile(path) as z:
        slides = sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                        key=lambda n: int(re.search(r"(\d+)", n.rsplit("/", 1)[1]).group(1)))
        parts = []
        for i, name in enumerate(slides, 1):
            root = ET.fromstring(z.read(name))
            paras = ["".join(t.text or "" for t in p.iter(A + "t")).strip() for p in root.iter(A + "p")]
            text = "\n".join(p for p in paras if p)
            if text:
                parts.append(f"## Slide {i}\n\n{text}")
    return "\n\n".join(parts)


# ---------- OCR ----------

def ocr(image: Path) -> dict:
    """Tesseract on one picture: {"text", "confidence", "words"} or {"error"}."""
    exe = tesseract()
    if not exe:
        return {"error": "no OCR program (Tesseract) on this computer"}
    with tempfile.TemporaryDirectory(prefix="oknos-ocr-") as folder:
        base = Path(folder) / "out"
        try:
            proc = subprocess.run([exe, str(image), str(base), "-l", ocr_langs(exe), "txt", "tsv"],
                                  capture_output=True, timeout=180, creationflags=_NO_WINDOW)
        except (OSError, subprocess.SubprocessError) as e:
            return {"error": f"OCR did not run: {e}"}
        txt, tsv = base.with_suffix(".txt"), base.with_suffix(".tsv")
        if proc.returncode != 0 or not txt.is_file():
            return {"error": "OCR could not read this picture: " + (proc.stderr or b"").decode("utf-8", "replace").strip()[-200:]}
        text = txt.read_text(encoding="utf-8", errors="replace").strip()
        confs = []
        if tsv.is_file():
            for row in csv.reader(io.StringIO(tsv.read_text(encoding="utf-8", errors="replace")), delimiter="\t",
                                  quoting=csv.QUOTE_NONE):
                if len(row) >= 12 and row[0] == "5" and row[11].strip():
                    try:
                        confs.append(float(row[10]))
                    except ValueError:
                        pass
    confs = [c for c in confs if c >= 0]
    return {"text": text, "words": len(confs), "confidence": round(sum(confs) / len(confs)) if confs else 0}


def _ocr_part(image: Path, label: str) -> tuple[str, dict]:
    res = ocr(image)
    part = {"part": label, "method": "ocr"}
    if "error" in res:
        part |= {"method": "none", "needs_vision": True, "why": res["error"]}
        return "", part
    part |= {"confidence": res["confidence"], "words": res["words"], "chars": len(res["text"])}
    if res["words"] < 3 or res["confidence"] < OCR_MIN_CONF:
        part |= {"needs_vision": True, "why": f"OCR is unsure (confidence {res['confidence']}, {res['words']} words)"}
    else:
        part["hint"] = LAYOUT_HINT
    return res["text"], part


# ---------- PDF ----------

def _pdf_pages_poppler(path: Path) -> list[str] | None:
    exe = pdftotext()
    if not exe:
        return None
    try:
        proc = subprocess.run([exe, "-layout", "-enc", "UTF-8", str(path), "-"], capture_output=True, timeout=180,
                              creationflags=_NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    pages = proc.stdout.decode("utf-8", "replace").split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    return pages


def _pdf_pages_pypdf(path: Path):
    lib = _pypdf()
    if lib is None:
        return None, None
    try:
        reader = lib.PdfReader(str(path))
        pages = []
        for page in reader.pages:
            try:
                pages.append(page.extract_text(extraction_mode="layout") or "")
            except TypeError:  # an older pypdf
                pages.append(page.extract_text() or "")
        return pages, reader
    except Exception:  # noqa: BLE001 - a damaged PDF: the agent reads it itself
        return None, None


def _pdf_page_images(reader, index: int, folder: Path) -> list[Path]:
    """The pictures on one page (a scan is usually one), for OCR. Needs pypdf."""
    out = []
    try:
        for n, img in enumerate(reader.pages[index].images):
            ext = Path(img.name).suffix.lower() or ".png"
            if ext not in IMAGE:
                continue
            target = folder / f"p{index + 1}-{n}{ext}"
            target.write_bytes(img.data)
            out.append(target)
    except Exception:  # noqa: BLE001 - an image pypdf cannot decode
        return out
    return out


def _pdf(path: Path) -> tuple[str, list[dict], list[str]]:
    method = []
    pages = _pdf_pages_poppler(path)
    reader = None
    if pages is not None:
        method.append("pdftotext")
    else:
        pages, reader = _pdf_pages_pypdf(path)
        if pages is not None:
            method.append("pypdf")
    if pages is None:
        why = "no PDF reader on this computer (pdftotext or pypdf)" if not (pdftotext() or _pypdf()) else "the PDF could not be read"
        return "", [{"part": "all pages", "method": "none", "needs_vision": True, "why": why}], method
    if reader is None and _pypdf() is not None and tesseract():
        _, reader = _pdf_pages_pypdf(path)   # only for the scanned pages' pictures
    texts, parts = [], []
    with tempfile.TemporaryDirectory(prefix="oknos-pdf-") as folder:
        for i, raw in enumerate(pages):
            label = f"page {i + 1}"
            text = raw.rstrip()
            if len(text.strip()) >= MIN_PAGE_CHARS and not _broken(text):
                texts.append(f"## Page {i + 1}\n\n{text}")
                parts.append({"part": label, "method": "text-layer", "chars": len(text)})
                continue
            why = "its text layer is unreadable" if text.strip() else "no text layer (a scan or a picture)"
            images = _pdf_page_images(reader, i, Path(folder)) if reader is not None and tesseract() else []
            if images:
                got = [_ocr_part(img, label) for img in images]
                ocr_text = "\n\n".join(t for t, _ in got if t)
                worst = min(got, key=lambda g: g[1].get("confidence", 0))[1]
                part = {**worst, "part": label}
                if ocr_text:
                    texts.append(f"## Page {i + 1} (OCR)\n\n{ocr_text}")
                if "ocr" not in method:
                    method.append("ocr")
                parts.append(part)
            else:
                hint = "" if tesseract() else " and no OCR program"
                if tesseract() and _pypdf() is None:
                    hint = " (OCR of a scanned PDF needs pypdf)"
                parts.append({"part": label, "method": "none", "needs_vision": True, "why": why + hint})
                texts.append(f"## Page {i + 1}\n\n(not extracted: {why}; look at this page itself)")
    return "\n\n".join(texts), parts, method


# ---------- one file ----------

def _read(path: Path) -> tuple[str, str, list[dict], list[str]]:
    """(kind, text, parts, method) for one file."""
    ext = path.suffix.lower()
    if ext in TEXT:
        text = _decode(path.read_bytes())
        return "text", text, [{"part": "all", "method": "read", "chars": len(text)}], ["read"]
    if ext in TABLE:
        raw = _decode(path.read_bytes())
        delim = "\t" if ext == ".tsv" else (csv.Sniffer().sniff(raw[:4096], delimiters=",;\t").delimiter
                                            if raw.strip() else ",")
        rows = list(csv.reader(io.StringIO(raw), delimiter=delim))
        text = md_table(rows)
        return "table", text, [{"part": "all", "method": "read", "rows": len(rows)}], ["read"]
    if ext == ".json":
        raw = _decode(path.read_bytes())
        try:
            text = json.dumps(json.loads(raw), ensure_ascii=False, indent=1)
        except json.JSONDecodeError:
            text = raw
        return "text", text, [{"part": "all", "method": "read", "chars": len(text)}], ["read"]
    if ext in (".html", ".htm"):
        text = _html_text(_decode(path.read_bytes()))
        return "text", text, [{"part": "all", "method": "read", "chars": len(text)}], ["read"]
    if ext in OFFICE:
        reader = {".docx": _docx, ".xlsx": _xlsx, ".pptx": _pptx}[ext]
        try:
            text = reader(path)
        except (zipfile.BadZipFile, KeyError, ET.ParseError) as e:
            return "document", "", [{"part": "all", "method": "none", "needs_vision": False, "unsupported": True,
                                     "why": f"the file could not be opened ({e.__class__.__name__}): save it again or as PDF"}], []
        return "document", text, [{"part": "all", "method": "read", "chars": len(text)}], ["read"]
    if ext == ".pdf":
        text, parts, method = _pdf(path)
        return "pdf", text, parts, method
    if ext in IMAGE:
        text, part = _ocr_part(path, "picture")
        if ext not in VISION and part.get("needs_vision"):
            part["why"] += "; an agent cannot look at this format either: send it as JPEG or PNG"
        return "image", text, [part], ["ocr"] if part["method"] == "ocr" else []
    hint = UNSUPPORTED_HINT.get(ext, "a file type Oknos does not read")
    return "other", "", [{"part": "all", "method": "none", "unsupported": True, "why": hint}], []


def extract(path: Path, *, force: bool = False) -> dict:
    """Extract one file (cached by its content). Returns what was done, with `text_file` to read."""
    path = Path(path)
    sha = file_hash(path)
    folder = cache_dir()
    meta_file, text_file = folder / f"{sha}.json", folder / f"{sha}.md"
    if not force and meta_file.is_file() and text_file.is_file():
        try:
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
            if meta.get("version") == VERSION:
                meta["file"], meta["cached"] = _rel(path), True
                return meta
        except (OSError, json.JSONDecodeError):
            pass
    kind, text, parts, method = _read(path)
    text = text.strip()
    cut = len(text) > MAX_CHARS
    if cut:
        text = text[:MAX_CHARS] + f"\n\n(cut at {MAX_CHARS:,} characters)"
    need = [p["part"] for p in parts if p.get("needs_vision")]
    meta = {"version": VERSION, "file": _rel(path), "name": path.name, "sha": sha, "kind": kind,
            "bytes": path.stat().st_size, "method": method, "parts": parts, "chars": len(text), "cut": cut,
            "needs_vision": need, "unsupported": any(p.get("unsupported") for p in parts),
            "text_file": _rel(text_file), "made": db.now()}
    folder.mkdir(parents=True, exist_ok=True)
    header = f"<!-- extracted by oknos extract from {path.name}; method: {', '.join(method) or 'none'} -->\n\n"
    text_file.write_text(header + text + "\n", encoding="utf-8")
    meta_file.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    meta["cached"] = False
    return meta


def cached(path: Path) -> dict | None:
    """The extraction of this file if it was made already (no work done)."""
    try:
        meta = json.loads((cache_dir() / f"{file_hash(path)}.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return meta if meta.get("version") == VERSION else None


def inbox_files() -> list[Path]:
    from . import coachfiles

    folder = coachfiles.inbox_dir()
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.iterdir() if p.is_file() and not p.name.startswith("."))


def describe(meta: dict) -> str:
    """One plain line for the command line."""
    bits = [meta["kind"], ", ".join(meta["method"]) or "nothing read", f"{meta['chars']:,} characters"]
    confs = [p["confidence"] for p in meta["parts"] if "confidence" in p]
    if confs:
        bits.append(f"OCR confidence {min(confs)}")
    line = f"{meta['file']}: " + "; ".join(bits)
    if meta["needs_vision"]:
        reasons = sorted({p.get("why", "") for p in meta["parts"] if p.get("needs_vision")})
        line += f"\n  LOOK YOURSELF at: {', '.join(meta['needs_vision'])} ({'; '.join(reasons)})"
    elif meta.get("unsupported"):
        line += f"\n  NOT READ: {meta['parts'][0].get('why')}"
    hints = sorted({p["hint"] for p in meta["parts"] if p.get("hint")})
    for hint in hints:
        line += f"\n  note: {hint}"
    return line + f"\n  text: {meta['text_file']}" + (" (cached)" if meta.get("cached") else "")
