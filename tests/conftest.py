import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from chromadb.api.types import EmbeddingFunction

from agents import retrieval_agent
from utils import config


class WordHashEmbedding(EmbeddingFunction):
    """Small offline stand-in for MiniLM. Used by tests only, never by the app."""

    def __init__(self):
        pass

    def __call__(self, input):
        vectors = []
        for text in input:
            vector = [0.01] * 64
            for word in text.lower().split():
                vector[sum(map(ord, word.strip(".,:;?"))) % 64] += 1.0
            vectors.append(vector)
        return vectors


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """Each test gets its own database and folders, and no API key."""
    monkeypatch.setattr(config, "CHROMA_DIR", tmp_path / "db")
    monkeypatch.setattr(config, "UPLOAD_DIR", tmp_path / "docs")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setattr(retrieval_agent, "_client", None)
    monkeypatch.setattr(retrieval_agent, "_embedding_fn", WordHashEmbedding())
    (tmp_path / "docs").mkdir()
    return tmp_path / "docs"
