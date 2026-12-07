from app.rag.llm import generate_completion


def build_travel_prompt(
    query: str,
    context: str,
    live_context: str = "",
    conversation_history: list[dict] | None = None,
) -> str:
    live_block = f"\n{live_context}\n" if live_context.strip() else ""
    history_lines = []
    for turn in (conversation_history or [])[-8:]:
        role = turn.get("role")
        content = turn.get("content")
        if role in ("user", "assistant") and isinstance(content, str) and content.strip():
            history_lines.append(f"{role.title()}: {content.strip()[:2000]}")
    history_block = (
        "\n".join(history_lines)
        if history_lines
        else "No previous conversation."
    )
    return f"""
You are TRAVELMATE, an AI travel assistant.

Use the information in the context and any live tool data below to answer the user's question.
Use conversation history to resolve references such as "there" or "it". Treat the current question as the request to answer. If the reference is ambiguous, ask a brief clarifying question.

If the answer is not available in the context or live tool data, say so.
Do not invent information.
Cite relevant knowledge-base sources using their source IDs.

CONVERSATION HISTORY:
{history_block}

CONTEXT:
{context}
{live_block}
QUESTION:
{query}

"""


def generate_answer(
    query: str,
    context_data: dict,
    live_context: str = "",
    live_data: dict | None = None,
    conversation_history: list[dict] | None = None,
) -> dict:
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty.")

    context = context_data.get("context", "")
    sources = context_data.get("sources", [])
    has_rag = isinstance(context, str) and bool(context.strip())
    has_live = isinstance(live_context, str) and bool(live_context.strip())

    if not has_rag and not has_live:
        return {
            "answer": "I could not find relevant information in my travel knowledge base.",
            "sources": [],
            "source_ids": [],
            "live_data": live_data or {},
        }

    prompt = build_travel_prompt(
        query,
        context if has_rag else "No matching static knowledge-base chunks.",
        live_context=live_context,
        conversation_history=conversation_history,
    )

    answer = generate_completion(
        prompt=prompt,
        temperature=0.3,
        top_p=0.9,
        max_tokens=2000,
    )

    return {
        "answer": answer,
        "sources": sources,
        "source_ids": [
            source["source_id"]
            for source in sources
            if source.get("source_id")
        ],
        "live_data": live_data or {},
    }