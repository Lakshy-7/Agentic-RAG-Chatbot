"""Streamlit interface. Run with:  streamlit run app.py"""

import streamlit as st

from agents.coordinator_agent import clear_all_data, coordinate_chat
from utils import config
from utils.file_loader import SUPPORTED_EXTENSIONS, list_documents, safe_filename


def save_uploads(files) -> None:
    """Save new uploads, and delete files the user removed from the uploader."""
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    current = set()
    for file in files or []:
        name = safe_filename(file.name)
        # Two different files with the same name in one upload are both kept.
        number = 2
        stem, dot, ext = safe_filename(file.name).rpartition(".")
        while name in current:
            name = f"{stem} ({number}){dot}{ext}"
            number += 1
        current.add(name)
        target = config.UPLOAD_DIR / name
        data = file.getvalue()
        if not target.exists() or target.read_bytes() != data:
            target.write_bytes(data)
    for name in st.session_state.saved_names - current:
        (config.UPLOAD_DIR / name).unlink(missing_ok=True)
    st.session_state.saved_names = current


def clear_data_callback() -> None:
    st.session_state.notice = clear_all_data(config.UPLOAD_DIR)
    st.session_state.chat_history = []
    st.session_state.saved_names = set()
    st.session_state.uploader_key += 1  # a new key resets the upload widget


st.set_page_config(page_title="Agentic RAG Chatbot", page_icon="📚", layout="wide")
st.title("📚 Agentic RAG Chatbot")
st.markdown("Upload documents and ask questions based on their content.")

st.session_state.setdefault("uploader_key", 0)
st.session_state.setdefault("chat_history", [])
st.session_state.setdefault("saved_names", set())

if not config.api_key():
    st.warning("GEMINI_API_KEY is not set. Add it to the .env file and restart to get answers.")

st.sidebar.header("📁 Upload Files")
uploaded_files = st.sidebar.file_uploader(
    "Upload one or more documents:",
    type=[ext.lstrip(".") for ext in SUPPORTED_EXTENSIONS],
    accept_multiple_files=True,
    key=f"uploader_{st.session_state.uploader_key}",
)
st.sidebar.button("🗑️ Clear All Data", on_click=clear_data_callback)
if notice := st.session_state.pop("notice", None):
    (st.sidebar.success if notice.startswith("✅") else st.sidebar.error)(notice)

try:
    save_uploads(uploaded_files)
except OSError as error:
    st.sidebar.error(f"Could not save the upload: {error.strerror}")

documents = list_documents(config.UPLOAD_DIR)
if documents:
    with st.sidebar.expander(f"Documents in use: {len(documents)}", expanded=True):
        for path in documents:
            st.text(f"• {path.name}")

for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if documents:
    if question := st.chat_input("Ask your question about the documents..."):
        st.session_state.chat_history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Reading documents and answering (new files take longer)..."):
                answer = coordinate_chat(question, config.UPLOAD_DIR)
            st.markdown(answer)
        st.session_state.chat_history.append({"role": "assistant", "content": answer})
else:
    st.info("Upload one or more documents to begin chatting.")
