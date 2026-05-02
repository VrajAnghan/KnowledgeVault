# knowledge_vault/retrieval/query_engine.py
# RAG Query Engine — The Knowledge Vault (extended)

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Iterator, List

from langchain_community.chat_models import ChatOllama
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import (
    LLM_OLLAMA_MODEL,
    LLM_OLLAMA_URL,
    LLM_MAX_TOKENS,
    LLM_TEMPERATURE,
    RETRIEVER_TOP_K,
)
from ingestion.embedder import VaultEmbedder
from ingestion.vector_store import VaultVectorStore
from retrieval.prompt_templates import (
    RAG_PROMPT,
    CONVERSATIONAL_RAG_PROMPT,
    NO_CONTEXT_PROMPT,
    FOLLOWUP_PROMPT,
    format_context,
    format_chat_history,
)

_MAX_HISTORY_TURNS = 6


class QueryEngine:
    """
    Core RAG engine for The Knowledge Vault.

    Supports:
      - Single-turn and multi-turn conversational queries
      - Streaming token output
      - Follow-up question suggestions
      - Smart summarization
      - Multi-document comparison
      - Knowledge graph building
      - Analytics logging
    """

    def __init__(self):
        logger.info("Initialising Query Engine...")

        embedder = VaultEmbedder()
        self.vector_store = VaultVectorStore(embedder.get_embedding_function())
        self.retriever = self.vector_store.get_retriever(top_k=RETRIEVER_TOP_K)

        logger.info(f"Connecting to Ollama — model: '{LLM_OLLAMA_MODEL}' at {LLM_OLLAMA_URL}")
        self.llm = ChatOllama(
            model=LLM_OLLAMA_MODEL,
            base_url=LLM_OLLAMA_URL,
            temperature=LLM_TEMPERATURE,
            num_predict=LLM_MAX_TOKENS,
            keep_alive="10m",
        )

        self._chain = (
            {
                "context":  self.retriever | RunnableLambda(format_context),
                "question": RunnablePassthrough(),
            }
            | RAG_PROMPT
            | self.llm
            | StrOutputParser()
        )

        # Lazy-init sub-engines (avoid heavy imports at startup)
        self._summarizer = None
        self._comparator = None
        self._graph_builder = None
        self._analytics = None

        logger.info("Query Engine ready")

    # ── Analytics ──────────────────────────────────────────────

    def _get_analytics(self):
        if self._analytics is None:
            from retrieval.analytics import AnalyticsTracker
            self._analytics = AnalyticsTracker()
        return self._analytics

    # ── Core Query (non-streaming) ─────────────────────────────

    def query(self, question: str, chat_history: List[dict] | None = None,
              tag_filter: List[str] | None = None) -> dict:
        if not question.strip():
            return {"answer": "Please enter a question.", "sources": [],
                    "duration": 0.0, "context_found": False}

        start = time.perf_counter()
        logger.info(f"Query: '{question[:80]}'")

        docs = self.retriever.invoke(question)

        # Apply tag-based source filter
        if tag_filter:
            docs = [d for d in docs if d.metadata.get("source") in tag_filter]

        context_found = len(docs) > 0
        logger.info(f"Retrieved {len(docs)} chunk(s) from Core Ledger")

        if context_found:
            context = format_context(docs)
            if chat_history:
                recent = chat_history[-(_MAX_HISTORY_TURNS * 2):]
                history_msgs = []
                for msg in recent:
                    if msg["role"] == "user":
                        history_msgs.append(HumanMessage(content=msg["content"]))
                    else:
                        history_msgs.append(AIMessage(content=msg["content"]))
                        
                prompt_value = CONVERSATIONAL_RAG_PROMPT.invoke({
                    "chat_history": history_msgs, "context": context, "question": question})
            else:
                prompt_value = RAG_PROMPT.invoke({"context": context, "question": question})
            answer = (self.llm | StrOutputParser()).invoke(prompt_value)
        else:
            logger.warning("No relevant context found for query")
            fallback_chain = NO_CONTEXT_PROMPT | self.llm | StrOutputParser()
            answer = fallback_chain.invoke({"question": question})

        duration = round(time.perf_counter() - start, 2)
        logger.info(f"Answer generated in {duration}s")

        sources = [
            {"source": doc.metadata.get("source", "unknown"),
             "chunk_index": doc.metadata.get("chunk_index", "?"),
             "preview": doc.page_content[:160].strip() + "..."}
            for doc in docs
        ]

        # Log analytics (non-blocking)
        try:
            self._get_analytics().record_query(
                question=question, duration_s=duration,
                source_count=len(docs), context_found=context_found, tab="chat")
        except Exception:
            pass

        return {"answer": answer.strip(), "sources": sources,
                "duration": duration, "context_found": context_found}

    # ── Streaming Query ────────────────────────────────────────

    def stream_query(self, question: str, chat_history: List[dict] | None = None,
                     tag_filter: List[str] | None = None) -> Iterator[str]:
        if not question.strip():
            yield "Please enter a question."
            return

        docs = self.retriever.invoke(question)

        if tag_filter:
            docs = [d for d in docs if d.metadata.get("source") in tag_filter]

        if docs:
            context = format_context(docs)
            if chat_history:
                recent = chat_history[-(_MAX_HISTORY_TURNS * 2):]
                history_msgs = []
                for msg in recent:
                    if msg["role"] == "user":
                        history_msgs.append(HumanMessage(content=msg["content"]))
                    else:
                        history_msgs.append(AIMessage(content=msg["content"]))
                        
                prompt_value = CONVERSATIONAL_RAG_PROMPT.invoke({
                    "chat_history": history_msgs, "context": context, "question": question})
            else:
                prompt_value = RAG_PROMPT.invoke({"context": context, "question": question})
        else:
            prompt_value = NO_CONTEXT_PROMPT.invoke({"question": question})

        for chunk in (self.llm | StrOutputParser()).stream(prompt_value):
            yield chunk

    # ── Follow-Up Suggestions ──────────────────────────────────

    def suggest_followups(self, question: str, answer: str) -> List[str]:
        if not question.strip() or not answer.strip():
            return []
        try:
            prompt_value = FOLLOWUP_PROMPT.format(
                question=question, answer=answer[:600])
            raw = (self.llm | StrOutputParser()).invoke(prompt_value)
            questions = []
            for line in raw.strip().splitlines():
                line = line.strip()
                if line.startswith("- "):
                    q = line[2:].strip()
                    if q and len(q) > 4:
                        questions.append(q)
                elif line and not line.startswith("#") and len(questions) < 3:
                    questions.append(line)
            return questions[:3]
        except Exception as exc:
            logger.warning(f"Follow-up suggestion failed: {exc}")
            return []

    # ── Summarization ──────────────────────────────────────────

    def summarize(self, source_name: str, mode: str = "short") -> dict:
        if self._summarizer is None:
            from retrieval.summarizer import DocumentSummarizer
            self._summarizer = DocumentSummarizer(self.llm, self.retriever)
        result = self._summarizer.summarize(source_name, mode=mode)
        try:
            self._get_analytics().record_query(
                question=f"[SUMMARIZE:{mode}] {source_name}",
                duration_s=result.get("duration_s", 0),
                source_count=result.get("chunks_used", 0),
                context_found=True, tab="summarize")
        except Exception:
            pass
        return result

    # ── Comparison ─────────────────────────────────────────────

    def compare_documents(self, source_a: str, source_b: str,
                          query: str = "general overview") -> dict:
        if self._comparator is None:
            from retrieval.comparator import DocumentComparator
            self._comparator = DocumentComparator(self.llm, self.vector_store)
        result = self._comparator.compare(source_a, source_b, query)
        try:
            self._get_analytics().record_query(
                question=f"[COMPARE] {source_a} vs {source_b}: {query}",
                duration_s=result.get("duration_s", 0),
                source_count=result.get("chunks_a", 0) + result.get("chunks_b", 0),
                context_found=True, tab="compare")
        except Exception:
            pass
        return result

    # ── Knowledge Graph ────────────────────────────────────────

    def build_knowledge_graph(self, source_name: str | None = None) -> dict:
        if self._graph_builder is None:
            from retrieval.graph_builder import KnowledgeGraphBuilder
            self._graph_builder = KnowledgeGraphBuilder(self.llm, self.vector_store)
        return self._graph_builder.build_graph(source_name)

    # ── Document List ──────────────────────────────────────────

    def get_documents_list(self) -> List[dict]:
        """Return list of unique source documents with chunk counts."""
        return self.vector_store.get_sources_with_stats()

    def delete_document(self, source_name: str) -> bool:
        """Delete a document by source name from vector store and filesystem."""
        from config import CORE_LEDGER_DIR
        try:
            # Delete from vector store
            deleted_chunks = self.vector_store.delete_by_source(source_name)
            logger.info(f"Deleted {deleted_chunks} chunks for '{source_name}' from vector store.")
            
            # Delete from file system
            file_path = CORE_LEDGER_DIR / source_name
            if file_path.exists():
                file_path.unlink()
                logger.info(f"Deleted file '{source_name}' from Core Ledger.")
            
            return True
        except Exception as exc:
            logger.error(f"Failed to delete document '{source_name}': {exc}")
            return False

    # ── Vault Stats ────────────────────────────────────────────

    def get_vault_stats(self) -> dict:
        return self.vector_store.collection_stats()

    def get_analytics_summary(self) -> dict:
        return self._get_analytics().get_summary()

    def get_recent_queries(self, n: int = 20) -> list:
        return self._get_analytics().get_recent(n)


# ── CLI Entry Point ───────────────────────────────────────────
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Knowledge Vault — Interactive Query CLI")
    parser.add_argument("--question", "-q", type=str, help="Ask a single question")
    args = parser.parse_args()

    engine = QueryEngine()

    if args.question:
        result = engine.query(args.question)
        print("\n" + "-" * 60)
        print(f"Answer:\n{result['answer']}")
        if result["sources"]:
            print(f"\nSources ({len(result['sources'])})")
            for s in result["sources"]:
                print(f"  - {s['source']} (chunk {s['chunk_index']})")
        print(f"\nTime: {result['duration']}s")
    else:
        stats = engine.get_vault_stats()
        print(f"\nKnowledge Vault — Interactive Mode")
        print(f"Core Ledger: {stats['total_chunks']} chunks indexed")
        print(f"Model: {LLM_OLLAMA_MODEL}")
        print("Type 'quit' to exit.\n")

        history = []
        while True:
            try:
                question = input("You: ").strip()
                if question.lower() in ("quit", "exit", "q"):
                    break
                if not question:
                    continue
                print("\nVault: ", end="", flush=True)
                full_answer = ""
                for token in engine.stream_query(question, chat_history=history):
                    print(token, end="", flush=True)
                    full_answer += token
                print("\n")
                history.append({"role": "user", "content": question})
                history.append({"role": "assistant", "content": full_answer})
            except KeyboardInterrupt:
                break
        print("\nGoodbye.")