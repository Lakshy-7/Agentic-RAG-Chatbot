# Agentic RAG Chatbot

Ask questions about your own documents. Files are parsed and indexed on your
computer (ChromaDB with ONNX MiniLM embeddings); Gemini writes the answer from
the most relevant passages.

**Maintainer / re-engineering:** Lakshy Choudhary. Based on an upstream project,
see [UPSTREAM_NOTICES.md](UPSTREAM_NOTICES.md).

## Live Demo

Try the deployed Streamlit application:

**[Open Agentic RAG Chatbot](https://agentic-rag-chatbot-tcq9.onrender.com)**

The app is hosted on Render's free tier. It may take a short while to wake up after inactivity. Uploaded files and the local vector database are not guaranteed to persist across restarts or redeployments.

## Features

- PDF, DOCX, PPTX, CSV, TXT and Markdown upload (several files at once)
- Four agents (coordinator, ingestion, retrieval, LLM response) exchanging traced messages
- Hybrid search (meaning + exact words) with the source files listed under each answer
- Streamlit chat UI, command line, and an official MCP server

## What you need

- Windows 10 or 11, VS Code with the Python extension
- **Python 3.11, 64-bit** ([python.org](https://www.python.org/downloads/windows/))
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)
- Internet on first run (packages, plus a one-time model download of about 80 MB)

## Setup (PowerShell)

Extract the ZIP, then in VS Code choose **File > Open Folder** and pick the folder
that contains `app.py`. Open **Terminal > New Terminal** and run:

```powershell
py -3.11 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
code .env
```

`Set-ExecutionPolicy -Scope Process` only affects the current terminal window.
In `.env`, replace `your_gemini_api_key_here` with your key and save. Then:

```powershell
python main.py --check
python -m streamlit run app.py
```

The app opens at <http://localhost:8501>. Upload a file in the sidebar (try the
ones in `examples`) and ask a question. Press `Ctrl+C` in the terminal to stop.

**Next time:**

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m streamlit run app.py
```

Prefer double-clicking? `setup.bat` installs everything and `run.bat` starts the app.

## Gemini model

The default is `gemini-3.5-flash-lite`, called with `generate_content` from the
Google GenAI SDK. You only need your key in `.env`.

An old `GEMINI_MODEL=gemini-2.5-flash` line is replaced by the default
automatically; your `.env` file is never modified. Any other model name you set
is used as written. `python main.py --check` shows the model in use (it does not
contact Gemini). To test your key and model:

```powershell
python main.py "What is in these notes?" --folder examples\sample_notes.md
```

## Updating an existing copy

Close the app, delete the old `tests` folder, then extract the new ZIP over your
project folder. The ZIP contains no `.env`, so your key stays. Afterwards run
`python -m pip install -r requirements.txt` in your virtual environment.

## Command line

```powershell
python main.py "What is the horsepower of the Ferrari SF90 Stradale?" --folder examples
python main.py "Summarize my documents"
python dbRun.py
```

Without `--folder`, the files uploaded in the app (`data\uploads`) are used.

## MCP server

`mcp_server.py` speaks the official Model Context Protocol over stdio.
Tools: `list_documents`, `search_documents`, `ask_documents`, and
`clear_documents` (deletes everything, only with `confirm=true`).

- **VS Code:** open `.vscode\mcp.json` and click **Start**.
- **Other clients:** command `<project>\.venv\Scripts\python.exe`, argument `<project>\mcp_server.py`.

Do not upload or clear in the app while an MCP client is using the same data.

The messages between the internal agents (`utils/mcp.py`) are a simple format of
this project's own. They are not the MCP protocol; `mcp_server.py` is.

## Settings (`.env`)

| Variable | Default | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | empty | Your key |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | `gemini-3.8-flash` is a larger option |
| `UPLOAD_DIR` | `data/uploads` | Uploaded files |
| `CHROMA_DIR` | `data/chroma_db` | Vector database |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | 700 / 100 | Characters per passage |
| `TOP_K` | 5 | Passages sent to Gemini |

Restart the app after changing `.env`.

## Project layout

```text
app.py            Streamlit UI
main.py           Command line and setup check
mcp_server.py     Official MCP server
dbRun.py          Show what is stored in ChromaDB
agents/           coordinator, ingestion, retrieval, llm_response
utils/            config, parsers, file_loader, agent messages
tests/            Automated tests
examples/         Sample documents
data/             Your uploads and database (not committed)
```

## Tests

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
```

The tests use a stand-in embedding and a stand-in Gemini client, so they need
neither a key nor the model download.

## Troubleshooting

| Problem | Fix |
|---|---|
| `py -3.11` not found | Install Python 3.11 64-bit, reopen VS Code |
| `Activate.ps1 cannot be loaded` | Run the `Set-ExecutionPolicy` line first |
| `DLL load failed` (onnxruntime) | Install the [VC++ x64 redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe). On a managed PC, ask IT if a security policy blocks it |
| `enable_truncation` error | Reinstall with `requirements.txt`; `tokenizers` must be 0.23.3 |
| Gemini error 400 or 401 | Check the key in `.env`, restart |
| Gemini error 404, "no longer available to new users" | Set `GEMINI_MODEL=gemini-3.5-flash-lite` in `.env`, restart |
| Gemini error 429 | Rate limit or quota; wait and retry |
| Port 8501 in use | `python -m streamlit run app.py --server.port 8502` |

## Limits

- Scanned PDFs have no text to read (no OCR).
- Only the best passages reach Gemini, so counts or totals over a large CSV are not reliable.
- A large file is indexed on the first question after upload and can take a minute or more.
- For one user on one computer: all browser tabs share the same documents.

## Privacy

Documents and the index stay in `data/`. The passages needed for an answer are
sent to Google's Gemini API. Never commit `.env`.
