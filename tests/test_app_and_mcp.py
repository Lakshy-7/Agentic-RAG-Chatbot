import asyncio
import os
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]

def test_streamlit_ui_chat_and_clear(isolated):
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    app.run()
    assert not app.exception and "Upload one or more" in app.info[0].value
    (isolated / "sample.txt").write_text("hello", encoding="utf-8")
    app.run()
    app.chat_input[0].set_value("hello?").run()
    assert not app.exception
    assert "API key is missing" in app.chat_message[1].markdown[0].value
    app.sidebar.button[0].click().run()
    assert not app.exception and app.sidebar.success
    assert not list(isolated.iterdir())


def test_real_mcp_client_can_use_the_server(tmp_path):
    from mcp import Client, StdioServerParameters

    folder = tmp_path / "mcp_docs"
    folder.mkdir()
    (folder / "note.txt").write_text("hello from mcp", encoding="utf-8")
    env = {**os.environ, "UPLOAD_DIR": str(folder), "CHROMA_DIR": str(tmp_path / "mcp_db")}

    async def run():
        params = StdioServerParameters(
            command=sys.executable, args=[str(ROOT / "mcp_server.py")], env=env)
        async with Client(params) as client:
            tools = await client.list_tools()
            listed = await client.call_tool("list_documents", {})
            refused = await client.call_tool("clear_documents", {})
            return {t.name for t in tools.tools}, str(listed.content), str(refused.content)

    names, listed, refused = asyncio.run(run())
    assert names == {"list_documents", "search_documents", "ask_documents", "clear_documents"}
    assert "note.txt" in listed
    assert "Nothing was deleted" in refused and (folder / "note.txt").exists()
