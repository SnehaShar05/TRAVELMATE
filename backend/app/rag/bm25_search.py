
import json
import re
from pathlib import Path

from rank_bm25 import BM25Okapi


# ==========================================
# PROJECT PATHS
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]

CHUNKS_PATH = (
    PROJECT_ROOT
    / "knowledge_base"
    / "chunks"
    / "travel_chunks.json"
)


# ==========================================
# TOKENIZATION
# ==========================================

def tokenize(text: str) -> list[str]:
    """
    Convert text into lowercase tokens.

    Hyphens are preserved so identifiers such as
    DEL-ATT-001 remain searchable.
    """

    return re.findall(
        r"[\w]+(?:-[\w]+)*",
        text.lower()
    )


# ==========================================
# BM25 STORE
# ==========================================

_bm25_index = None
_bm25_metadata = None


def load_bm25_store():
    """
    Load travel chunks and build BM25 index.
    Build only once per running process.
    """

    global _bm25_index, _bm25_metadata

    if _bm25_index is not None:
        return _bm25_index, _bm25_metadata

    if not CHUNKS_PATH.exists():
        raise FileNotFoundError(
            f"Chunks file not found: {CHUNKS_PATH}"
        )

    with open(
        CHUNKS_PATH,
        "r",
        encoding="utf-8"
    ) as file:
        data = json.load(file)

    if isinstance(data, dict):
        chunks = data.get("chunks")
    elif isinstance(data, list):
        chunks = data
    else:
        raise ValueError("Invalid chunks JSON format")

    if not isinstance(chunks, list) or not chunks:
        raise ValueError("No travel chunks found")

    tokenized_documents = []
    metadata = []

    for index, chunk in enumerate(chunks):

        if not isinstance(chunk, dict):
            continue

        text = (
            chunk.get("text")
            or chunk.get("content")
            or chunk.get("chunk_text")
        )

        if not isinstance(text, str) or not text.strip():
            continue

        text = text.strip()

        tokens = tokenize(text)

        if not tokens:
            continue

        tokenized_documents.append(tokens)

        # Preserve existing nested metadata.
        extra_metadata = chunk.get("metadata", {})

        if not isinstance(extra_metadata, dict):
            extra_metadata = {}

        # Extract identifiers.
        chunk_id = (
            chunk.get("chunk_id")
            or chunk.get("id")
            or extra_metadata.get("chunk_id")
            or f"chunk_{index}"
        )

        document_id = (
            chunk.get("document_id")
            or extra_metadata.get("document_id")
            or "unknown"
        )

        file_name = (
            chunk.get("file_name")
            or chunk.get("source")
            or extra_metadata.get("file_name")
            or extra_metadata.get("source")
            or "unknown"
        )

        chunk_index = chunk.get(
            "chunk_index",
            extra_metadata.get("chunk_index", index)
        )

        # Extract city and document type.
        city = (
            chunk.get("city")
            or extra_metadata.get("city")
        )

        document_type = (
            chunk.get("document_type")
            or extra_metadata.get("document_type")
            or "general"
        )

        # Preserve and normalize metadata.
        normalized_metadata = {
            **extra_metadata,
            "document_id": document_id,
            "file_name": file_name,
            "chunk_index": chunk_index,
            "city": city,
            "document_type": document_type
        }

        metadata.append({
            "chunk_id": str(chunk_id),
            "document_id": str(document_id),
            "file_name": str(file_name),
            "chunk_index": chunk_index,
            "source": str(file_name),
            "text": text,
            "city": city,
            "document_type": document_type,
            "metadata": normalized_metadata
        })

    if not tokenized_documents:
        raise ValueError("No valid tokenized chunks found")

    _bm25_index = BM25Okapi(tokenized_documents)
    _bm25_metadata = metadata

    print(
        f"BM25 index built: {len(metadata)} chunks"
    )

    return _bm25_index, _bm25_metadata


# ==========================================
# BM25 KEYWORD SEARCH
# ==========================================

def search_bm25(
    query: str,
    top_k: int = 5
):
    """
    Retrieve chunks using BM25 keyword relevance.
    """

    if not query or not query.strip():
        raise ValueError("Query cannot be empty")

    if top_k < 1:
        raise ValueError("top_k must be at least 1")

    index, metadata = load_bm25_store()

    query_tokens = tokenize(query)

    if not query_tokens:
        return []

    scores = index.get_scores(query_tokens)

    ranked_positions = sorted(
        range(len(scores)),
        key=lambda position: scores[position],
        reverse=True
    )

    results = []

    for position in ranked_positions:

        score = float(scores[position])

        # Ignore chunks with no matching terms.
        if score <= 0:
            continue

        result = metadata[position].copy()

        result["bm25_score"] = score

        results.append(result)

        if len(results) >= top_k:
            break

    return results
