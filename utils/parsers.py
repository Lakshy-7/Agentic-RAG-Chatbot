"""One parser per supported file format. Each returns the file's text."""

import docx
import pandas as pd
import pymupdf
from docx.table import Table
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

# cp1252 covers files saved by Windows programs; latin1 never fails.
_ENCODINGS = ("utf-8-sig", "cp1252", "latin1")


def parse_txt(path) -> str:
    with open(path, "rb") as f:
        raw = f.read()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):  # Notepad "Unicode" files
        return raw.decode("utf-16")
    for encoding in _ENCODINGS:
        try:
            return raw.decode(encoding).replace("\r\n", "\n")
        except UnicodeDecodeError:
            continue
    return ""


def parse_pdf(path) -> str:
    with pymupdf.open(path) as doc:
        return "\n\n".join(page.get_text() for page in doc).strip()


def parse_docx(path) -> str:
    lines = []
    for block in docx.Document(str(path)).iter_inner_content():
        if isinstance(block, Table):
            for row in block.rows:
                lines.append(" | ".join(cell.text.strip() for cell in row.cells))
        else:
            lines.append(block.text)
    return "\n".join(line for line in lines if line.strip())


def _shape_text(shape):
    if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
        for child in shape.shapes:
            yield from _shape_text(child)
    elif shape.has_text_frame:
        yield shape.text_frame.text
    elif getattr(shape, "has_table", False) and shape.has_table:
        for row in shape.table.rows:
            yield " | ".join(cell.text.strip() for cell in row.cells)


def parse_pptx(path) -> str:
    slides = []
    for number, slide in enumerate(Presentation(str(path)).slides, start=1):
        parts = [text for shape in slide.shapes for text in _shape_text(shape)]
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            parts.append(slide.notes_slide.notes_text_frame.text)
        body = "\n".join(p for p in parts if p.strip())
        if body:
            slides.append(f"Slide {number}:\n{body}")
    return "\n\n".join(slides)


def read_csv(path) -> pd.DataFrame:
    for encoding in _ENCODINGS:
        try:
            return pd.read_csv(path, encoding=encoding, dtype=str, keep_default_na=False)
        except UnicodeDecodeError:
            continue
    raise ValueError("Could not decode the CSV file.")
