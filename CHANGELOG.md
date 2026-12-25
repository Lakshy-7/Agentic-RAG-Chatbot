# Changes

## Final

- Pinned all direct dependencies, and `tokenizers` to 0.23.3 (1.x breaks ChromaDB embedding).
- Default model is now `gemini-3.5-flash-lite`; an old `gemini-2.5-flash` setting is replaced automatically.
- Gemini errors are explained in the chat.
- Removing or editing a file now removes its old passages from the index.
- Hybrid keyword + vector search; table rows are no longer duplicated by overlap.
- One unreadable file no longer stops the others.
- Upload names are made safe for Windows; `.env` saved by Notepad is accepted.
- `clear_documents` over MCP now requires `confirm=true`; added `search_documents`.
- Tests moved to pytest and extended.

Kept: the four agents, all six formats, source citations, chunk overlap,
legacy collection cleanup on clear, the CLI, `dbRun.py` and the MCP server.
