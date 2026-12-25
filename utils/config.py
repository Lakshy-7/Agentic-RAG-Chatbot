"""Central settings. Every value can be overridden in the .env file."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Paths are resolved from the project root, so the app works from any folder.
BASE_DIR = Path(__file__).resolve().parents[1]
# "utf-8-sig" also accepts a .env saved by Notepad with a byte order mark.
load_dotenv(BASE_DIR / ".env", encoding="utf-8-sig")


def _path(name: str, default: str) -> Path:
    path = Path(os.getenv(name) or default).expanduser()
    return path if path.is_absolute() else BASE_DIR / path


def _int(name: str, default: int, minimum: int, maximum: int) -> int:
    try:
        value = int(os.getenv(name, ""))
    except ValueError:
        return default
    return max(minimum, min(value, maximum))


UPLOAD_DIR = _path("UPLOAD_DIR", "data/uploads")
CHROMA_DIR = _path("CHROMA_DIR", "data/chroma_db")
TOP_K = _int("TOP_K", 5, 1, 20)
# The embedding model reads about 256 tokens, so chunks are kept small.
CHUNK_SIZE = _int("CHUNK_SIZE", 700, 200, 2000)
CHUNK_OVERLAP = _int("CHUNK_OVERLAP", 100, 0, CHUNK_SIZE // 2)


DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
# Models that new API keys cannot use. An older .env may still name one.
UNAVAILABLE_MODELS = {"gemini-2.5-flash"}


def resolve_model(value) -> str:
    """Return the model to use, replacing empty or unavailable names."""
    name = (value or "").strip().removeprefix("models/")
    if not name or name in UNAVAILABLE_MODELS:
        return DEFAULT_GEMINI_MODEL
    return name


def api_key() -> str:
    """Return the Gemini key, or an empty string if it has not been set."""
    key = (os.getenv("GEMINI_API_KEY") or "").strip()
    return "" if key.startswith(("your_", "replace_with")) else key


GEMINI_MODEL = resolve_model(os.getenv("GEMINI_MODEL"))
