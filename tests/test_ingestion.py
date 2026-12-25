from pathlib import Path

import docx
import pymupdf
import pytest
from pptx import Presentation
from pptx.util import Inches

from agents import coordinator_agent as coordinator
from agents.ingestion_agent import run_ingestion_agent
from utils import config
from utils.file_loader import load_chunks, safe_filename, split_text

ROOT = Path(__file__).resolve().parents[1]

def make_file(folder, extension, text):
    path = folder / f"sample{extension}"
    if extension in (".txt", ".md"):
        path.write_text(text, encoding="utf-8")
    elif extension == ".csv":
        path.write_text(f"name,note\nrow1,{text}\n", encoding="utf-8")
    elif extension == ".pdf":
        with pymupdf.open() as doc:
            doc.new_page().insert_text((72, 72), text)
            doc.save(path)
    elif extension == ".docx":
        doc = docx.Document()
        doc.add_paragraph("Intro")
        doc.add_table(rows=1, cols=1).cell(0, 0).text = text
        doc.save(path)
    elif extension == ".pptx":
        deck = Presentation()
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        box = slide.shapes.add_textbox(Inches(1), Inches(1), Inches(5), Inches(1))
        box.text_frame.text = text
        deck.save(path)
    return path


def test_windows_encoded_text(isolated):
    path = isolated / "w.txt"
    path.write_bytes("Café costs €5".encode("cp1252"))
    assert load_chunks(path)[0]["text"] == "Café costs €5"


def test_chunks_respect_the_size_limit():
    chunks = split_text("word " * 1000 + "\n" + "x" * 1500, size=200)
    assert chunks and max(map(len, chunks)) <= 200


def test_one_broken_file_does_not_stop_the_rest(isolated):
    (isolated / "broken.pdf").write_bytes(b"not a pdf")
    make_file(isolated, ".txt", "good content")
    chunks, warnings = run_ingestion_agent(isolated)
    assert [c["source"] for c in chunks] == ["sample.txt"]
    assert "broken.pdf" in warnings[0]


@pytest.mark.parametrize("extension", [".txt", ".md", ".csv", ".pdf", ".docx", ".pptx"])
def test_every_format_is_parsed_and_retrieved(isolated, extension):
    make_file(isolated, extension, "The launch code word is pineapple")
    chunks, sources, warnings = coordinator.retrieve_context("launch code word", isolated)
    assert not warnings and sources == [f"sample{extension}"]
    assert any("pineapple" in c for c in chunks)


def test_long_text_overlaps_between_chunks():
    text = "\n".join(f"line number {i} of the report" for i in range(60))
    chunks = split_text(text, size=300, overlap=60)
    assert len(chunks) > 1 and all(len(c) <= 300 for c in chunks)
    assert chunks[0].split("\n")[-1] in chunks[1]


def test_unsupported_extension_is_rejected(tmp_path):
    (tmp_path / "a.exe").write_text("x")
    with pytest.raises(ValueError):
        load_chunks(tmp_path / "a.exe")


def test_sample_csv_is_split_into_many_chunks():
    chunks = load_chunks(ROOT / "examples" / "Cars Datasets 2025.csv")
    assert chunks[0]["kind"] == "overview" and "1218 data rows" in chunks[0]["text"]
    assert len(chunks) > 100
    assert max(len(c["text"]) for c in chunks[1:]) <= config.CHUNK_SIZE


def test_upload_filenames_are_made_safe():
    assert safe_filename("..\\..\\evil.txt") == "evil.txt"
    assert safe_filename("a:b?.csv") == "a_b_.csv"
    assert safe_filename("CON.txt") == "_CON.txt"
