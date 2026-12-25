"""Official Model Context Protocol (MCP) server for the documents in the app.

An MCP client (VS Code, Claude Desktop, ...) starts this over stdio.
Upload files in the Streamlit app; these tools work on the same folder.
"""

from mcp.server import MCPServer

from agents.coordinator_agent import clear_all_data, coordinate_chat, retrieve_context
from utils import config
from utils.file_loader import list_documents as find_documents

mcp = MCPServer("agentic-rag-chatbot")


@mcp.tool()
def list_documents() -> list[str]:
    """List the documents currently available for questions."""
    return [path.name for path in find_documents(config.UPLOAD_DIR)]


@mcp.tool()
def search_documents(query: str) -> list[str]:
    """Return the document passages most relevant to the query."""
    return retrieve_context(query, config.UPLOAD_DIR)[0]


@mcp.tool()
def ask_documents(question: str) -> str:
    """Answer a question from the documents using Gemini."""
    return coordinate_chat(question, config.UPLOAD_DIR)


@mcp.tool()
def clear_documents(confirm: bool = False) -> str:
    """Permanently delete all uploaded documents and their index. Needs confirm=true."""
    if not confirm:
        return "Nothing was deleted. Call again with confirm=true to delete all documents."
    return clear_all_data(config.UPLOAD_DIR)


if __name__ == "__main__":
    mcp.run()
