"""Debug helper: print what is stored in the vector database."""

import sys

from agents.retrieval_agent import get_client


def main(limit: int = 5) -> None:
    sys.stdout.reconfigure(errors="replace")
    collections = get_client().list_collections()
    if not collections:
        print("The database is empty. Ask a question in the app first.")
    for collection in collections:
        print(f"Collection {collection.name}: {collection.count()} chunks")
        data = collection.get(limit=limit, include=["documents", "embeddings", "metadatas"])
        for text, meta, vector in zip(data["documents"], data["metadatas"], data["embeddings"]):
            print(f"\nDocument: {text[:200]}\nMetadata: {meta}")
            print(f"Embedding (first 10 values): {vector[:10]}")


if __name__ == "__main__":
    main()
