
from app.rag.llm import generate_completion



def build_travel_prompt(query: str, context: str) -> str:
    return f"""
You are TRAVELMATE, an AI travel assistant.

Use the information in the context below to answer the user's question.

If the answer is not available in the context, say so.
Do not invent information.
Cite relevant sources using their source IDs.

CONTEXT:
{context}

QUESTION:
{query}

"""



def generate_answer(query: str, context_data: dict) -> dict:
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty.")

    context = context_data.get("context", "")
    sources = context_data.get("sources", [])

    if not isinstance(context, str) or not context.strip():
        return {
            "answer": "I could not find relevant information in my travel knowledge base.",
            "sources": [],
            "source_ids": []
        }

    prompt = build_travel_prompt(query, context)

    answer = generate_completion(
        prompt=prompt,
        temperature=0.3,
        top_p=0.9,
        max_tokens=1000
    )

    return {
        "answer": answer,
        "sources": sources,
        "source_ids": [
            source["source_id"]
            for source in sources
            if source.get("source_id")
        ]
    }
