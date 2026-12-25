"""RetrievalAgent: stores chunks in ChromaDB and finds the relevant ones.

Search is hybrid: meaning (MiniLM vectors) plus exact words, so that names and
model numbers such as "SF90" are found too.
"""

import hashlib
import math
import re
from pathlib import Path

import chromadb
from chromadb.config import Settings
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

from utils import config
from utils.mcp import create_mcp_message, validate_mcp_message

# Collections made by earlier versions of this project; removed on "Clear".
LEGACY_COLLECTIONS = ("document_qa_collection", "document_qa_collection_onnx")
_STOPWORDS = frozenset(
    "a an and are as at be by can do does for from how in is it me much many of on or "
    "tell that the their there this to was what when where which who why with you".split()
)

_client = None
_embedding_fn = None


def get_client():
    global _client
    if _client is None:
        config.CHROMA_DIR.mkdir(parents=True, exist_ok=True)
        _client = chromadb.PersistentClient(
            path=str(config.CHROMA_DIR),
            settings=Settings(anonymized_telemetry=False),
        )
    return _client


def get_embedding_function():
    """all-MiniLM-L6-v2 on ONNX Runtime; downloaded once on first use."""
    global _embedding_fn
    if _embedding_fn is None:
        _embedding_fn = ONNXMiniLM_L6_V2(preferred_providers=["CPUExecutionProvider"])
    return _embedding_fn


def collection_name(document_path) -> str:
    """Each document folder gets its own collection, so they never mix."""
    digest = hashlib.sha256(str(Path(document_path).resolve()).encode()).hexdigest()
    return f"documents_{digest[:16]}"


def get_collection(document_path):
    return get_client().get_or_create_collection(
        name=collection_name(document_path),
        embedding_function=get_embedding_function(),
        metadata={"hnsw:space": "cosine"},
    )


def sync_chunks(document_path, chunks: list[dict]) -> int:
    """Make the collection match `chunks`: add new ones and drop stale ones."""
    collection = get_collection(document_path)
    stored = set(collection.get(include=[])["ids"])
    wanted = {chunk["id"]: chunk for chunk in chunks}

    stale = list(stored - wanted.keys())
    new = [chunk for chunk_id, chunk in wanted.items() if chunk_id not in stored]
    batch = get_client().get_max_batch_size()
    for start in range(0, len(stale), batch):
        collection.delete(ids=stale[start:start + batch])
    for start in range(0, len(new), batch):
        part = new[start:start + batch]
        collection.add(
            ids=[c["id"] for c in part],
            documents=[c["text"] for c in part],
            metadatas=[{"source": c["source"], "kind": c["kind"]} for c in part],
        )
    return len(new)


def _words(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower()))


def keyword_search(query: str, rows: list[tuple], limit: int) -> list[tuple]:
    """Rank (text, metadata) rows by the query words they contain; rare words count more."""
    terms = _words(query) - _STOPWORDS
    found = [terms & _words(text) for text, _ in rows]
    weight = {
        term: math.log((len(rows) + 1) / (1 + sum(term in words for words in found)))
        for term in terms
    }
    scored = [(sum(weight[t] for t in words), i) for i, words in enumerate(found)]
    best = sorted((s for s in scored if s[0] > 0), key=lambda s: (-s[0], s[1]))[:limit]
    return [rows[i] for _, i in best]


def run_retrieval_agent(document_path, query: str, n_results: int = config.TOP_K) -> list[dict]:
    """Return up to `n_results` passages (plus table overviews) as {"text", "source"}."""
    collection = get_collection(document_path)
    total = collection.count()
    if not total or not query.strip():
        return []
    everything = collection.get(include=["documents", "metadatas"])
    rows = list(zip(everything["documents"], everything["metadatas"]))
    hits = collection.query(
        query_texts=[query], n_results=min(n_results, total), include=["documents", "metadatas"]
    )
    semantic = list(zip(hits["documents"][0], hits["metadatas"][0]))
    keyword = keyword_search(query, rows, n_results)

    # Alternate between the two rankings so both kinds of match are represented.
    merged = {}
    for index in range(n_results):
        for ranking in (keyword, semantic):
            if index < len(ranking) and len(merged) < n_results:
                merged.setdefault(ranking[index][0], ranking[index][1])
    # Table overviews are always included so "describe the file" works.
    overviews = [(t, m) for t, m in rows if m["kind"] == "overview"][:3]
    results = dict(overviews)
    results.update(merged)
    return [{"text": text, "source": meta["source"]} for text, meta in results.items()]


def reset_database(document_path) -> None:
    """Delete this folder's collection, even right after an app restart."""
    client = get_client()
    existing = {c.name for c in client.list_collections()}
    for name in (collection_name(document_path), *LEGACY_COLLECTIONS):
        if name in existing:
            client.delete_collection(name)


def handle_message(mcp_message: dict) -> dict:
    validate_mcp_message(mcp_message)
    msg_type = mcp_message["type"]
    payload = mcp_message["payload"]
    if msg_type == "RESET_DATABASE":
        reset_database(payload["document_path"])
        reply, data = "DATABASE_RESET_SUCCESS", {"status": "SUCCESS"}
    elif msg_type == "ADD_CHUNKS":
        added = sync_chunks(payload["document_path"], payload["chunks"])
        reply, data = "CHUNKS_ADDED", {"count": added}
    elif msg_type == "RETRIEVE":
        matches = run_retrieval_agent(
            payload["document_path"], payload["question"], payload.get("n_results", config.TOP_K)
        )
        reply, data = "CONTEXT_RESPONSE", {
            "top_chunks": [f"[Source: {m['source']}]\n{m['text']}" for m in matches],
            "sources": sorted({m["source"] for m in matches}),
            "query": payload["question"],
        }
    else:
        raise ValueError(f"Unsupported message type: {msg_type}")
    return create_mcp_message(
        "RetrievalAgent", mcp_message["sender"], reply, data, mcp_message["trace_id"]
    )
