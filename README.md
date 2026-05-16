The Knowledge Vault

An advanced, fully local, AI-powered Retrieval-Augmented Generation (RAG) application. Designed to be your private knowledge base, the Vault allows you to ingest documents and web pages, ask contextual questions, compare documents side-by-side, generate smart summaries, and visualize knowledge graphs—all without your data ever leaving your machine.

Features

*   **Fully Local & Private:** Powered by Ollama (`llama3.2:1b`) and local Sentence-Transformers (`all-MiniLM-L6-v2`).
*   **Multi-Format Ingestion:** Supports PDF, DOCX, TXT, MD, HTML, and direct URL ingestion.
*   **Intelligent Q&A:** Context-aware chat interface with conversation history and follow-up suggestions.
*   **Smart Summarization:** Generate executive summaries, bullet points, or key highlights for any document.
*   **Multi-Document Comparison:** Compare themes, similarities, and differences between two documents side-by-side.
*   **Knowledge Graph:** Automatically extract entities and relationships and visualize them interactively.
*   **Analytics Dashboard:** Track query performance, popular topics, and context hit rates.
*   **Tag Management:** Assign custom tags to documents and filter chat retrieval by category.
*   **Modern UI:** 3-panel layout, dark/light mode, voice I/O support, and PDF export.


Step-by-Step Working of RAG

1.  **Ingestion & Chunking:** When a document is uploaded, it is parsed by a LangChain loader (e.g., PyPDFLoader). The raw text is then split into smaller overlapping chunks (e.g., 512 characters, 64 character overlap) to preserve context while fitting within LLM context windows.
2.  **Embedding:** Each text chunk is passed through the `sentence-transformers/all-MiniLM-L6-v2` model. This converts the semantic meaning of the text into a high-dimensional vector (embedding).
3.  **Vector Storage:** The embeddings, along with their original text chunks and metadata (source file, chunk index), are stored persistently in **ChromaDB**.
4.  **Retrieval:** When a user asks a question, the query itself is embedded using the exact same embedding model. ChromaDB performs a "cosine similarity search" to find the Top-K document chunks whose vectors are closest to the query's vector.
5.  **Generation:** The retrieved chunks are formatted into a prompt ("context") along with the user's original question. This prompt is sent to the local **Ollama LLM**, which synthesizes a coherent, context-aware answer based *only* on the provided chunks, citing its sources.

---

Limitations and Future Scope

Limitations
1.  **Hardware Dependency:** Local inference (especially the LLM) is highly dependent on the user's RAM and GPU. On 4GB machines, generation speed can be slow (~2-5 tokens/sec).
2.  **Multimodal Data:** Currently, the system only parses text from PDFs. It does not "see" images, charts, or complex table structures within the documents.
3.  **Graph Extraction Latency:** Building the Knowledge Graph requires the LLM to process multiple chunks and output JSON, which is computationally expensive and slow on smaller local models.

Future Scope
1.  **Agentic Capabilities:** Upgrading from standard RAG to an Agentic workflow (e.g., using LangGraph) where the system can iteratively query the database, use web search tools, or execute code based on the document contents.
2.  **Vision Models:** Integrating OCR or Vision-Language Models (like LLaVA) to extract context from diagrams and charts in uploaded PDFs.
3.  **Hybrid Search:** Combining dense vector search (semantic) with sparse keyword search (BM25) to improve retrieval accuracy for specific nouns or part numbers.
4.  **Multi-User Authentication:** Adding user logins and isolated vector namespaces so multiple users can safely use the same deployed instance without seeing each other's vaults.
