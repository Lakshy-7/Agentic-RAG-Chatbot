# Sample knowledge note

The Agentic RAG Chatbot processes documents, splits extracted text into overlapping chunks,
creates semantic embeddings, stores those embeddings in ChromaDB, retrieves relevant passages,
and asks Gemini to produce an answer grounded in those passages.

The ingestion, retrieval, response, and coordinator agents exchange structured messages with a
sender, receiver, message type, trace identifier, and payload.
