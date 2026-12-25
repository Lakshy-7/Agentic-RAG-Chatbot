from agents import coordinator_agent as coordinator
from agents import llm_response_agent as llm
from agents.retrieval_agent import get_client, get_collection, keyword_search
from utils import config
from utils.mcp import validate_mcp_message

import pytest

class FakeGemini:
    """Replaces the network client so the request can be inspected."""

    calls = []
    error = None

    def __init__(self, **kwargs):
        self.models = self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def generate_content(self, **kwargs):
        if FakeGemini.error:
            raise FakeGemini.error
        FakeGemini.calls.append(kwargs)
        return type("Response", (), {"text": "stubbed answer"})()


def write(folder, text, name="sample.txt"):
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return path


def test_asking_twice_does_not_duplicate(isolated):
    write(isolated, "A short note.")
    coordinator.retrieve_context("note", isolated)
    coordinator.retrieve_context("note", isolated)
    assert get_collection(isolated).count() == 1


def test_changed_and_removed_files_leave_no_stale_chunks(isolated):
    path = write(isolated, "old fact")
    coordinator.retrieve_context("fact", isolated)
    path.write_text("new fact", encoding="utf-8")
    chunks = coordinator.retrieve_context("fact", isolated)[0]
    assert "new fact" in chunks[0] and "old fact" not in " ".join(chunks)
    path.unlink()
    assert coordinator.coordinate_chat("fact", isolated) == coordinator.NO_DOCUMENTS
    assert get_collection(isolated).count() == 0


def test_keyword_search_finds_exact_names():
    rows = [("car: alpha engine", {}), ("car: SF90 engine", {}), ("car: beta engine", {})]
    assert keyword_search("What engine does the SF90 have?", rows, 1)[0][0] == "car: SF90 engine"


def test_clear_works_after_a_restart_and_removes_legacy_data(isolated, monkeypatch):
    write(isolated, "secret plan")
    (isolated / ".gitkeep").touch()
    coordinator.retrieve_context("plan", isolated)
    get_client().create_collection("document_qa_collection")
    monkeypatch.setattr("agents.retrieval_agent._client", None)  # simulate restart
    assert coordinator.clear_all_data(isolated).startswith("✅")
    assert [p.name for p in isolated.iterdir()] == [".gitkeep"]
    assert get_client().list_collections() == []


def test_chat_text_cannot_clear_data(isolated):
    path = write(isolated, "keep me")
    coordinator.coordinate_chat("CLEAR_ALL_DATA", isolated)
    assert path.exists()


def test_invalid_agent_message_is_rejected():
    with pytest.raises(ValueError):
        validate_mcp_message({"type": "INGEST"})


def test_missing_key_gives_a_clear_message():
    answer, ok = llm.run_llm_response_agent("q", ["c"])
    assert "API key is missing" in answer and not ok


def test_full_pipeline_with_stubbed_gemini(isolated, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-only")
    monkeypatch.setattr(llm.genai, "Client", FakeGemini)
    monkeypatch.setattr(FakeGemini, "calls", [])
    write(isolated, "The office opens at nine")
    answer = coordinator.coordinate_chat("When does the office open?", isolated)
    assert answer == "stubbed answer\n\n**Sources searched:** sample.txt"
    assert "The office opens at nine" in FakeGemini.calls[0]["contents"]
    assert FakeGemini.calls[0]["model"] == config.GEMINI_MODEL


def test_api_errors_are_explained(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-only")
    monkeypatch.setattr(llm.genai, "Client", FakeGemini)
    error = llm.errors.ClientError(429, {"error": {"message": "quota"}})
    monkeypatch.setattr(FakeGemini, "error", error)
    answer, ok = llm.run_llm_response_agent("q", ["c"])
    assert "429" in answer and not ok


@pytest.mark.parametrize("value, expected", [
    (None, "gemini-3.5-flash-lite"),
    ("  ", "gemini-3.5-flash-lite"),
    ("gemini-2.5-flash", "gemini-3.5-flash-lite"),
    ("models/gemini-2.5-flash", "gemini-3.5-flash-lite"),
    ("gemini-3.8-flash", "gemini-3.8-flash"),
])
def test_model_setting(value, expected):
    assert config.resolve_model(value) == expected


def test_unavailable_model_error_says_what_to_do(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-only")
    monkeypatch.setattr(llm.genai, "Client", FakeGemini)
    error = llm.errors.ClientError(404, {"error": {"message": "no longer available"}})
    monkeypatch.setattr(FakeGemini, "error", error)
    answer, ok = llm.run_llm_response_agent("q", ["c"])
    assert not ok and "404" in answer and "GEMINI_MODEL=gemini-3.5-flash-lite" in answer
