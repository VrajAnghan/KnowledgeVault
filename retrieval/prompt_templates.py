# knowledge_vault/retrieval/prompt_templates.py
# ============================================================
# Prompt Templates — The Knowledge Vault
# ============================================================

from langchain_core.prompts import PromptTemplate

# ── Standard and Conversational RAG Prompt ─────────────

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

SYSTEM_PROMPT = """You are a precise assistant for the Knowledge Vault.
Your job is to answer the user's question using ONLY the context excerpts provided below.

Rules:
1. Answer the user's question directly and concisely.
2. DO NOT repeat your previous answers. Answer the new question fresh.
3. If the answer is in the context, answer clearly and comprehensively.
4. Only if the provided context is completely irrelevant or empty, say: "I could not find a clear answer in your documents."
5. Do NOT use outside knowledge for facts, but you may use it for better phrasing and grammar.
6. Always cite the document names (e.g., [Source: filename.pdf]) for the facts you provide.

Context excerpts from the Core Ledger:
──────────────────────────────────────
{context}
──────────────────────────────────────"""

RAG_PROMPT = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "{question}"),
])

CONVERSATIONAL_RAG_PROMPT = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    MessagesPlaceholder(variable_name="chat_history"),
    ("human", "{question}"),
])

# ── No-Context Prompt ─────────────────────────────────────────

NO_CONTEXT_SYSTEM = """You are a precise assistant for the Knowledge Vault.

The retrieval system found no relevant excerpts in the user's uploaded documents that can answer this specific question.
Inform the user that their current vault doesn't seem to contain this information. 
Encourage them to upload more documents or try a more specific query related to their files.
Do NOT attempt to answer using your general knowledge in this case.
"""

NO_CONTEXT_PROMPT = ChatPromptTemplate.from_messages([
    ("system", NO_CONTEXT_SYSTEM),
    ("human", "{question}"),
])


# ── Follow-Up Question Suggestion Prompt ─────────────────────
FOLLOWUP_PROMPT_TEMPLATE = """Based on the following question and answer from a knowledge base assistant, suggest exactly 3 concise follow-up questions the user might want to ask next.

Rules:
- Output ONLY 3 questions, one per line, each starting with "- "
- Each question must be short (under 12 words)
- Questions should explore related aspects of the topic
- Do NOT number the questions
- Do NOT add any preamble or explanation

Question: {question}

Answer: {answer}

Follow-up questions:"""

FOLLOWUP_PROMPT = PromptTemplate(
    template=FOLLOWUP_PROMPT_TEMPLATE,
    input_variables=["question", "answer"],
)


def format_context(docs: list) -> str:
    """
    Convert retrieved Document chunks into a formatted context string.
    Each chunk is labelled with its source file and chunk index.
    """
    if not docs:
        return ""
    sections = []
    for i, doc in enumerate(docs, 1):
        source = doc.metadata.get("source", "unknown")
        chunk  = doc.metadata.get("chunk_index", "?")
        sections.append(
            f"[{i}] Source: {source} (chunk {chunk})\n{doc.page_content.strip()}"
        )
    return "\n\n".join(sections)


def format_chat_history(messages: list, max_turns: int = 6) -> str:
    """
    Convert a list of {role, content} dicts into a formatted history string.
    Takes only the last `max_turns` exchanges (user + assistant pairs).

    Args:
        messages:  List of {'role': 'user'|'assistant', 'content': str}
        max_turns: Maximum number of complete exchanges to include.

    Returns:
        Formatted string for injection into CONVERSATIONAL_RAG_PROMPT.
    """
    if not messages:
        return "No previous conversation."

    # Take last max_turns * 2 messages (each exchange = user + assistant)
    recent = messages[-(max_turns * 2):]

    lines = []
    for msg in recent:
        role = "Human" if msg["role"] == "user" else "Assistant"
        # Truncate very long messages to keep prompt manageable
        content = msg["content"][:400] + "…" if len(msg["content"]) > 400 else msg["content"]
        lines.append(f"{role}: {content}")

    return "\n".join(lines)
