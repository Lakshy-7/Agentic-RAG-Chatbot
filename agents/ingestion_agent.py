"""IngestionAgent: parses documents and splits them into chunks."""

import hashlib
from pathlib import Path

from utils.file_loader import list_documents, load_chunks
from utils.mcp import create_mcp_message, validate_mcp_message


def run_ingestion_agent(document_path) -> tuple[list[dict], list[str]]:
    """Return (chunks, warnings). One unreadable file never stops the others."""
    root = Path(document_path)
    chunks, warnings = [], []
    for path in list_documents(root):
        source = path.relative_to(root).as_posix() if root.is_dir() else path.name
        try:
            file_chunks = load_chunks(path)
        except Exception as error:  # parser libraries raise many error types
            warnings.append(f"Could not read {source} ({type(error).__name__}).")
            continue
        if not file_chunks:
            warnings.append(f"No text found in {source} (scanned pages need OCR).")
        for index, chunk in enumerate(file_chunks):
            # The same content always gets the same ID, so re-indexing never duplicates.
            key = f"{source}\0{index}\0{chunk['text']}".encode("utf-8", "replace")
            chunks.append({"id": hashlib.sha256(key).hexdigest(), "source": source, **chunk})
    return chunks, warnings


def handle_message(mcp_message: dict) -> dict:
    validate_mcp_message(mcp_message)
    if mcp_message["type"] != "INGEST":
        raise ValueError(f"Unknown message type: {mcp_message['type']}")
    chunks, warnings = run_ingestion_agent(mcp_message["payload"]["document_path"])
    return create_mcp_message(
        "IngestionAgent", mcp_message["sender"], "INGESTION_COMPLETE",
        {"chunks": chunks, "warnings": warnings}, mcp_message["trace_id"],
    )
