"""Load documents from a file or folder and split them into chunks."""

import re
from pathlib import Path

from utils import parsers
from utils.config import CHUNK_OVERLAP, CHUNK_SIZE

_TEXT_PARSERS = {
    ".txt": parsers.parse_txt,
    ".md": parsers.parse_txt,
    ".pdf": parsers.parse_pdf,
    ".docx": parsers.parse_docx,
    ".pptx": parsers.parse_pptx,
}
SUPPORTED_EXTENSIONS = sorted([*_TEXT_PARSERS, ".csv"])


def list_documents(path) -> list[Path]:
    """Return the supported files at `path` (a file or a folder), sorted."""
    path = Path(path)
    if path.is_file():
        candidates = [path]
    elif path.is_dir():
        candidates = [p for p in path.rglob("*") if p.is_file()]
    else:
        return []
    return sorted(
        p for p in candidates
        # "~$name.docx" files are Office lock files, not documents.
        if p.suffix.lower() in SUPPORTED_EXTENSIONS and not p.name.startswith("~$")
    )


def safe_filename(name: str) -> str:
    """Drop folder parts and characters or names that Windows does not allow."""
    name = name.replace("\\", "/").rsplit("/", 1)[-1]
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(". ")
    if re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", name):
        name = f"_{name}"
    return name or "document"


def split_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Pack whole lines into chunks of at most `size` characters.

    Long lines are split between words. Each chunk repeats up to `overlap`
    characters from the end of the previous one. Short documents are kept.
    """
    pieces = []
    for line in text.splitlines():
        line = line.strip()
        while len(line) > size:
            cut = line.rfind(" ", 0, size + 1)
            cut = cut if cut > 0 else size
            pieces.append(line[:cut].strip())
            line = line[cut:].strip()
        if line:
            pieces.append(line)

    chunks, current = [], ""
    for piece in pieces:
        if current and len(current) + 1 + len(piece) > size:
            chunks.append(current)
            tail = current[-overlap:] if overlap else ""
            # Start the repeated part at a word boundary.
            tail = tail.partition(" ")[2] if " " in tail else ""
            current = tail if len(tail) + 1 + len(piece) <= size else ""
        current = f"{current}\n{piece}" if current else piece
    if current:
        chunks.append(current)
    return chunks


def load_csv_chunks(path) -> list[dict]:
    """One overview chunk, then the rows written as "column: value" pairs."""
    frame = parsers.read_csv(path)
    columns = [str(c).strip() for c in frame.columns]
    overview = (
        f"Overview of the CSV file {Path(path).name}: {len(frame)} data rows. "
        f"Columns: {', '.join(columns)}."
    )
    rows = "\n".join(
        "; ".join(f"{col}: {str(val).strip()}" for col, val in zip(columns, row))
        for row in frame.itertuples(index=False, name=None)
    )
    return [{"text": overview, "kind": "overview"}] + [
        {"text": chunk, "kind": "content"} for chunk in split_text(rows, overlap=0)
    ]


def load_chunks(path) -> list[dict]:
    """Return the chunks of one file as {"text", "kind"} dictionaries."""
    path = Path(path)
    ext = path.suffix.lower()
    if ext == ".csv":
        return load_csv_chunks(path)
    if ext not in _TEXT_PARSERS:
        raise ValueError(f"Unsupported file type: {ext}")
    return [{"text": c, "kind": "content"} for c in split_text(_TEXT_PARSERS[ext](path))]
