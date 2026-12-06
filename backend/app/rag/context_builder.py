
import re


# ==========================================
# TEXT NORMALIZATION
# ==========================================

def normalize_text(text: str) -> str:
    """
    Normalize text for duplicate detection.
    """
    return re.sub(r"\s+", " ", text.strip().lower())


# ==========================================
# METADATA EXTRACTION
# ==========================================

def get_chunk_metadata(result: dict) -> dict:
    """
    Safely extract metadata from a retrieved chunk.
    Supports both top-level and nested metadata.
    """
    metadata = result.get("metadata", {})

    if not isinstance(metadata, dict):
        metadata = {}

    return {
        "chunk_id": result.get("chunk_id"),
        "document_id": result.get("document_id"),
        "file_name": result.get("file_name")
        or metadata.get("file_name"),
        "source": result.get("source")
        or metadata.get("source")
        or result.get("file_name")
        or metadata.get("file_name"),
        "city": result.get("city")
        or metadata.get("city"),
        "document_type": result.get("document_type")
        or metadata.get("document_type"),
    }


# ==========================================
# DUPLICATE REMOVAL
# ==========================================

def remove_duplicate_chunks(results: list[dict]) -> list[dict]:
    """
    Remove duplicate chunks using chunk_id.
    If chunk_id is unavailable, use normalized text.
    """
    unique_results = []
    seen = set()

    for result in results:
        text = result.get("text", "")

        if not isinstance(text, str) or not text.strip():
            continue

        chunk_id = result.get("chunk_id")

        if chunk_id:
            key = ("chunk_id", chunk_id)
        else:
            key = ("text", normalize_text(text))

        if key in seen:
            continue

        seen.add(key)
        unique_results.append(result)

    return unique_results


# ==========================================
# CONTEXT CONSTRUCTION
# ==========================================

def build_context(
    results: list[dict],
    max_chunks: int = 5,
    max_context_chars: int = 12000
) -> dict:
    """
    Build LLM-ready context and structured source references.

    Returns:
        {
            "context": "...",
            "sources": [...]
        }
    """

    if not isinstance(results, list):
        raise TypeError("results must be a list")

    if max_chunks <= 0:
        raise ValueError("max_chunks must be positive")

    if max_context_chars <= 0:
        raise ValueError("max_context_chars must be positive")

    # Step 1: Remove duplicate chunks.
    unique_results = remove_duplicate_chunks(results)

    # Step 2: Select top-ranked chunks.
    selected_results = unique_results[:max_chunks]

    context_sections = []
    sources = []
    current_length = 0

    # Step 3: Construct context and citations.
    for result in selected_results:

        text = result["text"].strip()
        metadata = get_chunk_metadata(result)

        source_id = f"TM-S{len(sources) + 1}"

        source_label = metadata["source"] or "Unknown source"

        # Build the context section.
        section = (
            f"[{source_id}]\n"
            f"Source: {source_label}\n"
            f"City: {metadata['city'] or 'Not specified'}\n"
            f"Content:\n{text}"
        )

        separator_length = 2 if context_sections else 0
        remaining_chars = (
            max_context_chars - current_length - separator_length
        )

        if remaining_chars <= 0:
            break

        # Do not exceed the context character limit.
        if len(section) > remaining_chars:

            header = (
                f"[{source_id}]\n"
                f"Source: {source_label}\n"
                f"City: {metadata['city'] or 'Not specified'}\n"
                f"Content:\n"
            )

            remaining_text_chars = remaining_chars - len(header)

            # Skip if even the section header cannot fit.
            if remaining_text_chars <= 0:
                break

            section = header + text[:remaining_text_chars]

        context_sections.append(section)
        current_length += len(section) + separator_length

        # Keep source information separately.
        sources.append({
            "source_id": source_id,
            "chunk_id": metadata["chunk_id"],
            "document_id": metadata["document_id"],
            "file_name": metadata["file_name"],
            "source": metadata["source"],
            "city": metadata["city"],
            "document_type": metadata["document_type"],
        })

        # Stop if the context limit has been reached.
        if current_length >= max_context_chars:
            break

    context = "\n\n".join(context_sections)

    return {
        "context": context,
        "sources": sources
    }
