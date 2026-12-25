"""Command line interface.

    python main.py "Your question"              ask about data/uploads
    python main.py "Your question" --folder examples
    python main.py --check                  check the setup
"""

import argparse
import sys

from agents.coordinator_agent import coordinate_chat
from utils import config


def check_setup() -> int:
    from agents.retrieval_agent import get_embedding_function

    print("Loading the embedding model (the first run downloads about 80 MB)...")
    try:
        get_embedding_function()(["setup check"])
    except Exception as error:
        print(f"FAILED: embedding model: {type(error).__name__}: {error}")
        return 1
    print("OK: embedding model")
    print("OK: GEMINI_API_KEY is set" if config.api_key()
          else "MISSING: GEMINI_API_KEY (add it to .env)")
    print(f"Gemini model: {config.GEMINI_MODEL}")
    return 0


def main() -> int:
    # Older Windows consoles cannot print every character.
    sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description="Ask questions about documents.")
    parser.add_argument("question", nargs="*", help="question to ask")
    parser.add_argument("--folder", "--docs", default=str(config.UPLOAD_DIR),
                        help="file or folder to read")
    parser.add_argument("--check", action="store_true", help="check the setup")
    args = parser.parse_args()
    if args.check:
        return check_setup()
    print("\nFINAL ANSWER:\n", coordinate_chat(" ".join(args.question) or "Describe the documents", args.folder))
    return 0


if __name__ == "__main__":
    sys.exit(main())
