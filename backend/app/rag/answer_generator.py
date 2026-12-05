import os
import requests

from pathlib import Path
from dotenv import load_dotenv

from app.rag.hybrid_search import search_hybrid


# ==========================================
# ENVIRONMENT CONFIGURATION
# ==========================================

ROOT_DIR = Path(__file__).resolve().parents[3]

load_dotenv(ROOT_DIR / ".env", override=True)

API_URL = os.getenv("API_URL")
API_KEY = os.getenv("API_KEY")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-5-mini")

TOP_K = 5
MAX_CONTEXT_CHARS = 2500
MAX_OUTPUT_TOKENS = 3000
REQUEST_TIMEOUT = 120


# ==========================================
# CONTEXT CONSTRUCTION
# ==========================================

def build_context(results):

    seen_chunks = set()
    context_parts = []
    sources = []

    total_chars = 0

    for result in results:

        chunk_id = result.get("chunk_id")
        text = result.get("text", "").strip()

        if not text:
            continue

        if chunk_id and chunk_id in seen_chunks:
            continue

        if chunk_id:
            seen_chunks.add(chunk_id)

        source_info = {
            "source": (
                result.get("source")
                or result.get("file_name", "Unknown")
            ),
            "chunk_id": chunk_id,
            "city": result.get("city"),
            "document_type": result.get("document_type")
        }

        chunk_text = (
            f"Source: {source_info['source']}\n"
            f"Chunk ID: {chunk_id}\n"
            f"Content:\n{text}"
        )

        remaining_chars = MAX_CONTEXT_CHARS - total_chars

        if remaining_chars <= 0:
            break

        if len(chunk_text) > remaining_chars:
            chunk_text = chunk_text[:remaining_chars]

        context_parts.append(chunk_text)
        sources.append(source_info)

        total_chars += len(chunk_text)

    context = "\n\n".join(context_parts)

    return context, sources


# ==========================================
# COFORGE GPT-5 MINI CONFIGURATION
# ==========================================

def call_coforge_llm(query, context):

    if not API_URL or not API_KEY:
        raise RuntimeError(
            "Coforge LLM API configuration is missing in .env"
        )

    prompt = f"""
You are TravelMate, an intelligent travel planning assistant.

Answer the user's travel question using the provided
knowledge base context.

IMPORTANT RULES:

1. Use the provided context as your primary source.
2. Do not invent attractions, facts, prices or travel information.
3. If the context does not contain enough information,
   clearly tell the user.
4. Give clear, helpful and well-structured answers.
5. Use headings and bullet points where appropriate.
6. Stay relevant to the Delhi and Jaipur knowledge base.

KNOWLEDGE BASE CONTEXT:

{context if context else "No relevant information was retrieved."}

USER QUESTION:

{query}

Provide a helpful and informative answer.
"""

    headers = {
        "Content-Type": "application/json",
        "X-API-KEY": API_KEY
    }

    payload = {
    "model": MODEL_NAME,
    "messages": [
        {
            "role": "user",
            "content": prompt
        }
    ],
    "max_tokens": MAX_OUTPUT_TOKENS
}

    try:

        response = requests.post(
            API_URL,
            headers=headers,
            json=payload,
            timeout=REQUEST_TIMEOUT
        )

        print("COFORGE STATUS:", response.status_code)

        if not response.ok:
            print(
                "COFORGE ERROR DETAILS:",
                response.text[:2000]
            )

        response.raise_for_status()

        data = response.json()
        print("COFORGE FINISH REASON:", data.get("choices", [{}])[0].get("finish_reason"))
        print("COFORGE USAGE:", data.get("usage"))
        print("COFORGE MESSAGE:", data.get("choices", [{}])[0].get("message"))
        print("PROMPT LENGTH:", len(prompt))
        print("CONTEXT LENGTH:", len(context))

        choices = data.get("choices", [])

        if not choices:
            raise RuntimeError(
                "Coforge API returned no choices."
            )

        message = choices[0].get("message", {})

        answer = message.get("content")

        finish_reason = choices[0].get("finish_reason")

        if isinstance(answer, list):
            answer = "\n".join(
                item.get("text", "")
                for item in answer
                if isinstance(item, dict)
            )

        if not isinstance(answer, str) or not answer.strip():

            usage = data.get("usage", {})

            raise RuntimeError(
                "GPT-5 Mini returned an empty answer. "
                f"Finish reason: {finish_reason}. "
                f"Usage: {usage}. "
                "Check the Coforge model response."
            )

        return answer.strip()

    except requests.exceptions.Timeout as error:

        raise RuntimeError(
            "Coforge LLM API request timed out."
        ) from error

    except requests.exceptions.RequestException as error:

        raise RuntimeError(
            f"Coforge LLM API request failed: {error}"
        ) from error

    except (ValueError, KeyError, IndexError, TypeError) as error:

        raise RuntimeError(
            f"Unexpected Coforge API response: {error}"
        ) from error


# ==========================================
# MAIN RAG ANSWER GENERATOR
# ==========================================

def generate_answer(query):

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty")

    print("\nGenerating TravelMate answer...")

    # STEP 1: Hybrid retrieval + reranking

    results = search_hybrid(
        query=query,
        top_k=TOP_K
    )

    print("Retrieved results:", len(results))

    # STEP 2: Context construction

    context, sources = build_context(results)

    print("Context characters:", len(context))
    print("Sources collected:", len(sources))

    # STEP 3: GPT-5 Mini answer generation

    answer = call_coforge_llm(
        query=query,
        context=context
    )

    # STEP 4: Return answer and citations

    return {
        "query": query,
        "answer": answer,
        "context": context,
        "sources": sources
    }


# ==========================================
# BACKWARD COMPATIBILITY
# ==========================================

def prepare_context(query):

    return generate_answer(query)