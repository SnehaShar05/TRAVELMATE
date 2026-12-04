
import json
import os
from pathlib import Path

import faiss
import numpy as np

from app.rag.embedder import (
    generate_embedding,
    generate_embeddings,
    get_embedding_dimension
)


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

VECTOR_DIR = PROJECT_ROOT / "storage" / "vector_store"

INDEX_PATH = VECTOR_DIR / "travel_index.faiss"
METADATA_PATH = VECTOR_DIR / "travel_metadata.json"

VECTOR_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# LOAD CHUNKS
# ==========================================

def load_chunks():

    if not CHUNKS_PATH.exists():
        raise FileNotFoundError(
            f"Chunks file not found: {CHUNKS_PATH}"
        )

    with open(CHUNKS_PATH, "r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, dict):
        chunks = data.get("chunks")

        if not isinstance(chunks, list):
            raise ValueError(
                "Expected a list under the 'chunks' key"
            )

    elif isinstance(data, list):
        chunks = data

    else:
        raise ValueError("Invalid chunks JSON format")

    if not chunks:
        raise ValueError("No chunks found")

    return chunks


# ==========================================
# EXTRACT CHUNK TEXT
# ==========================================

def extract_chunk_text(chunk):

    if isinstance(chunk, str):
        text = chunk

    elif isinstance(chunk, dict):
        text = (
            chunk.get("text")
            or chunk.get("content")
            or chunk.get("chunk_text")
        )

    else:
        text = None

    if not isinstance(text, str) or not text.strip():
        raise ValueError(
            f"Invalid chunk text: {str(chunk)[:150]}"
        )

    return text.strip()


# ==========================================
# EXTRACT CHUNK METADATA
# ==========================================

def extract_metadata(chunk, index, text):

    if not isinstance(chunk, dict):
        chunk = {}

    # Preserve nested metadata if available.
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

    # IMPORTANT:
    # Our actual chunk JSON uses "file_name",
    # not "source".
    file_name = (
        chunk.get("file_name")
        or chunk.get("source")
        or extra_metadata.get("file_name")
        or extra_metadata.get("source")
        or str(document_id)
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

    # Preserve all existing metadata.
    normalized_metadata = {
        **extra_metadata,
        "document_id": document_id,
        "file_name": file_name,
        "chunk_index": chunk_index,
        "city": city,
        "document_type": document_type
    }

    return {
        "chunk_id": str(chunk_id),
        "document_id": str(document_id),
        "file_name": str(file_name),
        "chunk_index": chunk_index,
        "text": text,
        "source": str(file_name),
        "city": city,
        "document_type": document_type,
        "metadata": normalized_metadata
    }


# ==========================================
# BUILD FAISS INDEX
# ==========================================

def build_vector_store():

    print("\nLoading travel chunks...")

    chunks = load_chunks()

    texts = [
        extract_chunk_text(chunk)
        for chunk in chunks
    ]

    metadata = [
        extract_metadata(chunk, index, text)
        for index, (chunk, text)
        in enumerate(zip(chunks, texts))
    ]

    print("Total chunks:", len(texts))

    print("\nGenerating embeddings...")

    embeddings = generate_embeddings(texts)

    vectors = np.asarray(
        embeddings,
        dtype=np.float32
    )

    expected_dimension = get_embedding_dimension()

    if vectors.shape != (
        len(texts),
        expected_dimension
    ):
        raise ValueError(
            f"Invalid vector shape: {vectors.shape}"
        )

    if not np.isfinite(vectors).all():
        raise ValueError(
            "Embeddings contain NaN or infinite values"
        )

    # Normalize vectors for cosine similarity
    # using inner product.
    faiss.normalize_L2(vectors)

    print("\nCreating FAISS index...")

    index = faiss.IndexFlatIP(expected_dimension)

    index.add(vectors)

    # ======================================
    # SAVE FAISS INDEX
    # ======================================

    temporary_index_path = INDEX_PATH.with_name(
        INDEX_PATH.name + ".tmp"
    )

    faiss.write_index(
        index,
        str(temporary_index_path)
    )

    os.replace(
        temporary_index_path,
        INDEX_PATH
    )

    # ======================================
    # SAVE METADATA
    # ======================================

    temporary_metadata_path = METADATA_PATH.with_name(
        METADATA_PATH.name + ".tmp"
    )

    with open(
        temporary_metadata_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            metadata,
            file,
            ensure_ascii=False,
            indent=2
        )

    os.replace(
        temporary_metadata_path,
        METADATA_PATH
    )

    print("\nVector store built successfully!")

    print("Vectors indexed:", index.ntotal)

    print("Vector dimensions:", expected_dimension)

    print("FAISS index:", INDEX_PATH)

    print("Metadata:", METADATA_PATH)

    print("Metadata records:", len(metadata))

    return index


# ==========================================
# LOAD EXISTING INDEX
# ==========================================

def load_vector_store():

    if not INDEX_PATH.exists():
        raise FileNotFoundError(
            "FAISS index not found. Build it first."
        )

    if not METADATA_PATH.exists():
        raise FileNotFoundError(
            "Vector metadata not found."
        )

    index = faiss.read_index(
        str(INDEX_PATH)
    )

    with open(
        METADATA_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        metadata = json.load(file)

    if index.ntotal != len(metadata):
        raise ValueError(
            "FAISS index and metadata count do not match"
        )

    if index.d != get_embedding_dimension():
        raise ValueError(
            "FAISS index dimension does not match "
            "embedder configuration"
        )

    return index, metadata


# ==========================================
# SEMANTIC SIMILARITY SEARCH
# ==========================================

def search_similar_chunks(
    query: str,
    top_k: int = 5
):

    if not query or not query.strip():
        raise ValueError(
            "Query cannot be empty"
        )

    if top_k < 1:
        raise ValueError(
            "top_k must be at least 1"
        )

    index, metadata = load_vector_store()

    query_embedding = generate_embedding(query)

    query_vector = np.asarray(
        [query_embedding],
        dtype=np.float32
    )

    if query_vector.shape != (
        1,
        get_embedding_dimension()
    ):
        raise ValueError(
            "Query embedding has an invalid dimension"
        )

    faiss.normalize_L2(query_vector)

    result_count = min(
        top_k,
        index.ntotal
    )

    scores, indices = index.search(
        query_vector,
        result_count
    )

    results = []

    for score, position in zip(
        scores[0],
        indices[0]
    ):

        if position < 0:
            continue

        result = metadata[int(position)].copy()

        result["score"] = float(score)

        results.append(result)

    return results
