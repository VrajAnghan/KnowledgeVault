# 🔒 The Knowledge Vault

An advanced, fully local, AI-powered Retrieval-Augmented Generation (RAG) application. Designed to be your private knowledge base, the Vault allows you to ingest documents and web pages, ask contextual questions, compare documents side-by-side, generate smart summaries, and visualize knowledge graphs—all without your data ever leaving your machine.

---

## 🌟 Features

*   **Fully Local & Private:** Powered by Ollama (`llama3.2:1b`) and local Sentence-Transformers (`all-MiniLM-L6-v2`).
*   **Multi-Format Ingestion:** Supports PDF, DOCX, TXT, MD, HTML, and direct URL ingestion.
*   **Intelligent Q&A:** Context-aware chat interface with conversation history and follow-up suggestions.
*   **Smart Summarization:** Generate executive summaries, bullet points, or key highlights for any document.
*   **Multi-Document Comparison:** Compare themes, similarities, and differences between two documents side-by-side.
*   **Knowledge Graph:** Automatically extract entities and relationships and visualize them interactively.
*   **Analytics Dashboard:** Track query performance, popular topics, and context hit rates.
*   **Tag Management:** Assign custom tags to documents and filter chat retrieval by category.
*   **Modern UI:** 3-panel layout, dark/light mode, voice I/O support, and PDF export.

---

## 🏗️ Architecture Diagram (draw.io / Text)

```xml
<mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="850" pageHeight="1100" background="#ffffff">
  <root>
    <mxCell id="0" />
    <mxCell id="1" parent="0" />
    <mxCell id="UI" value="Streamlit Frontend&#xa;(3-Panel UI)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;" vertex="1" parent="1">
      <mxGeometry x="350" y="50" width="150" height="60" as="geometry" />
    </mxCell>
    <mxCell id="Ingestor" value="Ingestion Pipeline&#xa;(LangChain Loaders, Splitters)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;" vertex="1" parent="1">
      <mxGeometry x="150" y="150" width="180" height="60" as="geometry" />
    </mxCell>
    <mxCell id="Engine" value="Query Engine&#xa;(RAG, Compare, Summarize)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#ffe6cc;strokeColor=#d79b00;" vertex="1" parent="1">
      <mxGeometry x="520" y="150" width="180" height="60" as="geometry" />
    </mxCell>
    <mxCell id="Embedder" value="Sentence Transformers&#xa;(all-MiniLM-L6-v2)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#e1d5e7;strokeColor=#9673a6;" vertex="1" parent="1">
      <mxGeometry x="150" y="250" width="180" height="60" as="geometry" />
    </mxCell>
    <mxCell id="DB" value="ChromaDB&#xa;(Vector Store)" style="shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;backgroundOutline=1;size=15;fillColor=#fff2cc;strokeColor=#d6b656;" vertex="1" parent="1">
      <mxGeometry x="350" y="240" width="150" height="80" as="geometry" />
    </mxCell>
    <mxCell id="LLM" value="Ollama LLM&#xa;(llama3.2)" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;" vertex="1" parent="1">
      <mxGeometry x="520" y="250" width="180" height="60" as="geometry" />
    </mxCell>
    
    <!-- Edges -->
    <mxCell id="e1" edge="1" source="UI" target="Ingestor" parent="1"><mxGeometry relative="1" as="geometry" /></mxCell>
    <mxCell id="e2" edge="1" source="UI" target="Engine" parent="1"><mxGeometry relative="1" as="geometry" /></mxCell>
    <mxCell id="e3" edge="1" source="Ingestor" target="Embedder" parent="1"><mxGeometry relative="1" as="geometry" /></mxCell>
    <mxCell id="e4" edge="1" source="Embedder" target="DB" parent="1"><mxGeometry relative="1" as="geometry" /></mxCell>
    <mxCell id="e5" edge="1" source="Engine" target="DB" parent="1"><mxGeometry relative="1" as="geometry" /></mxCell>
    <mxCell id="e6" edge="1" source="Engine" target="LLM" parent="1"><mxGeometry relative="1" as="geometry" /></mxCell>
  </root>
</mxGraphModel>
```

---

## ⚙️ Step-by-Step Working of RAG

1.  **Ingestion & Chunking:** When a document is uploaded, it is parsed by a LangChain loader (e.g., PyPDFLoader). The raw text is then split into smaller overlapping chunks (e.g., 512 characters, 64 character overlap) to preserve context while fitting within LLM context windows.
2.  **Embedding:** Each text chunk is passed through the `sentence-transformers/all-MiniLM-L6-v2` model. This converts the semantic meaning of the text into a high-dimensional vector (embedding).
3.  **Vector Storage:** The embeddings, along with their original text chunks and metadata (source file, chunk index), are stored persistently in **ChromaDB**.
4.  **Retrieval:** When a user asks a question, the query itself is embedded using the exact same embedding model. ChromaDB performs a "cosine similarity search" to find the Top-K document chunks whose vectors are closest to the query's vector.
5.  **Generation:** The retrieved chunks are formatted into a prompt ("context") along with the user's original question. This prompt is sent to the local **Ollama LLM**, which synthesizes a coherent, context-aware answer based *only* on the provided chunks, citing its sources.

---

## 🎓 Viva Questions & Answers

**Q1: What is RAG and why use it instead of just asking an LLM?**
*A:* Retrieval-Augmented Generation (RAG) is a technique that combines an LLM with a knowledge retrieval system. Instead of relying on the LLM's static training data, RAG searches an external database (like your documents) for relevant information and feeds it to the LLM. This prevents hallucinations and ensures the answer is based on specific, up-to-date, or private data.

**Q2: Why did you choose ChromaDB over Pinecone?**
*A:* ChromaDB is an open-source, embedded vector database that runs entirely locally. Since a core objective of "Knowledge Vault" is privacy and offline capability, ChromaDB allows us to store vectors on the local disk without requiring an internet connection or external API keys like Pinecone does.

**Q3: How does the system handle very large documents?**
*A:* We use a `RecursiveCharacterTextSplitter`. Large documents are broken down into small, overlapping "chunks" (e.g., 512 characters). We only embed and retrieve these specific chunks. This ensures we don't exceed the LLM's context window limit and makes retrieval highly specific to the relevant paragraph rather than the whole book.

**Q4: How does the multi-document comparison work?**
*A:* The `DocumentComparator` module takes the user's focus area (e.g., "pricing"), performs a similarity search specifically filtered by Document A, and then another search filtered by Document B. It passes both sets of retrieved chunks to the LLM with a specialized prompt asking it to structure the output into Similarities, Differences, and Strengths.

**Q5: What is the purpose of Vector Embeddings?**
*A:* Vector embeddings are numerical representations of text where words or sentences with similar meanings are mapped to points close to each other in a high-dimensional space. This allows the system to perform "semantic search"—finding relevant text based on its *meaning*, not just exact keyword matches.

---

## 🚀 Limitations and Future Scope

### Limitations
1.  **Hardware Dependency:** Local inference (especially the LLM) is highly dependent on the user's RAM and GPU. On 4GB machines, generation speed can be slow (~2-5 tokens/sec).
2.  **Multimodal Data:** Currently, the system only parses text from PDFs. It does not "see" images, charts, or complex table structures within the documents.
3.  **Graph Extraction Latency:** Building the Knowledge Graph requires the LLM to process multiple chunks and output JSON, which is computationally expensive and slow on smaller local models.

### Future Scope
1.  **Agentic Capabilities:** Upgrading from standard RAG to an Agentic workflow (e.g., using LangGraph) where the system can iteratively query the database, use web search tools, or execute code based on the document contents.
2.  **Vision Models:** Integrating OCR or Vision-Language Models (like LLaVA) to extract context from diagrams and charts in uploaded PDFs.
3.  **Hybrid Search:** Combining dense vector search (semantic) with sparse keyword search (BM25) to improve retrieval accuracy for specific nouns or part numbers.
4.  **Multi-User Authentication:** Adding user logins and isolated vector namespaces so multiple users can safely use the same deployed instance without seeing each other's vaults.
