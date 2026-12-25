"""CoordinatorAgent: runs ingest -> index -> retrieve -> generate."""

import logging
import shutil
import threading
import uuid
from pathlib import Path

from agents.ingestion_agent import handle_message as ingestion_handle_message
from agents.llm_response_agent import handle_message as llm_handle_message
from agents.retrieval_agent import handle_message as retrieval_handle_message
from utils.mcp import create_mcp_message

logger = logging.getLogger(__name__)
# Stops two browser tabs from changing the index at the same moment.
_index_lock = threading.Lock()

NO_DOCUMENTS = "No documents found to process. Please upload documents first."


def empty_directory(directory_path) -> list[str]:
    """Delete everything inside a folder. Return the names that could not be deleted."""
    directory = Path(directory_path)
    failed = []
    if not directory.is_dir():
        return failed
    for item in directory.iterdir():
        if item.name == ".gitkeep":  # keeps the empty folder in Git
            continue
        try:
            if item.is_dir() and not item.is_symlink():
                shutil.rmtree(item)
            else:
                item.unlink()
        except OSError:  # on Windows, a file open in another program
            failed.append(item.name)
    return failed


def _send(handler, receiver, type_, payload, trace_id) -> dict:
    message = create_mcp_message("Coordinator", receiver, type_, payload, trace_id)
    return handler(message)["payload"]


def clear_all_data(document_path) -> str:
    try:
        with _index_lock:
            _send(retrieval_handle_message, "RetrievalAgent", "RESET_DATABASE",
                  {"document_path": str(document_path)}, str(uuid.uuid4()))
            failed = empty_directory(document_path)
    except Exception as error:
        logger.exception("Cleanup failed")
        return f"❌ Error during cleanup: {type(error).__name__}"
    if failed:
        return f"❌ Could not delete (close them and retry): {', '.join(failed)}"
    return "✅ Successfully cleared all data from the database and document folder."


def retrieve_context(question: str, document_path) -> tuple[list[str], list[str], list[str]]:
    """Index the documents and return (relevant chunks, source names, warnings)."""
    trace_id = str(uuid.uuid4())
    path = str(document_path)
    with _index_lock:
        ingested = _send(ingestion_handle_message, "IngestionAgent", "INGEST",
                         {"document_path": path}, trace_id)
        # Sync even when empty, so chunks of removed files are deleted.
        _send(retrieval_handle_message, "RetrievalAgent", "ADD_CHUNKS",
              {"document_path": path, "chunks": ingested["chunks"]}, trace_id)
        if not ingested["chunks"]:
            return [], [], ingested["warnings"]
        found = _send(retrieval_handle_message, "RetrievalAgent", "RETRIEVE",
                      {"document_path": path, "question": question}, trace_id)
    return found["top_chunks"], found["sources"], ingested["warnings"]


def coordinate_chat(question: str, document_path) -> str:
    """Answer a question about the documents at `document_path`."""
    # Clearing is a separate function: typing a command in the chat cannot erase data.
    try:
        chunks, sources, warnings = retrieve_context(question, document_path)
    except Exception as error:
        logger.exception("Indexing or retrieval failed")
        return (f"Could not index the documents ({type(error).__name__}). The first run "
                "needs internet access to download the embedding model. See the terminal.")
    if chunks:
        reply = _send(llm_handle_message, "LLMResponseAgent", "GENERATE_RESPONSE",
                      {"question": question, "top_chunks": chunks}, str(uuid.uuid4()))
        answer = reply["final_response"]
        if reply["ok"]:
            answer += "\n\n**Sources searched:** " + ", ".join(sources)
    else:
        answer = NO_DOCUMENTS
    if warnings:
        answer += "\n\n⚠️ " + " ".join(warnings)
    return answer
