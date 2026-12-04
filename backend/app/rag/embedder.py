
import os
import time
import hashlib
import requests

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from dotenv import load_dotenv

from app.rag.embedding_cache import EmbeddingCache


# ==========================================
# CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]

load_dotenv(PROJECT_ROOT / ".env", override=False)

API_URL = os.getenv("EMBEDDING_API_URL")
API_KEY = os.getenv("EMBEDDING_API_KEY")
MODEL_NAME = os.getenv(
    "EMBEDDING_MODEL_NAME",
    "text-embeddings"
)

EMBEDDING_DIMENSIONS = int(
    os.getenv("EMBEDDING_DIMENSIONS", "746")
)

# Start conservatively. Increase only after checking API limits.
MAX_WORKERS = 1

MAX_RETRIES = 3
REQUEST_TIMEOUT = 60

RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}

cache = EmbeddingCache()


# ==========================================
# CONFIGURATION VALIDATION
# ==========================================

def validate_configuration():
    if not API_URL:
        raise ValueError("EMBEDDING_API_URL is missing in .env")

    if not API_KEY:
        raise ValueError("EMBEDDING_API_KEY is missing in .env")


def get_embedding_dimension():
    return EMBEDDING_DIMENSIONS


# ==========================================
# API REQUEST
# ==========================================

def _request_embedding(text: str) -> list:
    """
    Generate one embedding using the verified
    single-text Coforge API request format.
    """

    validate_configuration()

    payload = {
        "texts": [text],
        "dimensions": EMBEDDING_DIMENSIONS
    }

    headers = {
        "Content-Type": "application/json",
        "X-API-KEY": API_KEY
    }

    for attempt in range(MAX_RETRIES + 1):

        try:
            response = requests.post(
                API_URL,
                headers=headers,
                json=payload,
                timeout=REQUEST_TIMEOUT
            )

            if response.status_code in RETRYABLE_STATUS_CODES:
                if attempt == MAX_RETRIES:
                    response.raise_for_status()

                wait_time = 2 ** attempt

                print(
                    f"Temporary API error "
                    f"{response.status_code}. "
                    f"Retrying in {wait_time}s..."
                )

                time.sleep(wait_time)
                continue

            response.raise_for_status()

            data = response.json()
            embedding = data.get("embeddings")

            # The verified single-text response is a flat list.
            if not isinstance(embedding, list):
                raise ValueError(
                    "Invalid embeddings response from Coforge API"
                )

            if len(embedding) != EMBEDDING_DIMENSIONS:
                raise ValueError(
                    f"Expected {EMBEDDING_DIMENSIONS} dimensions, "
                    f"received {len(embedding)}"
                )

            if not all(
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                for value in embedding
            ):
                raise ValueError(
                    "Embedding contains invalid numerical values"
                )

            return [float(value) for value in embedding]

        except requests.exceptions.RequestException:
            if attempt == MAX_RETRIES:
                raise

            wait_time = 2 ** attempt

            print(
                f"Embedding request failed. "
                f"Retrying in {wait_time}s..."
            )

            time.sleep(wait_time)

    raise RuntimeError("Embedding generation failed")


# ==========================================
# CACHE HELPERS
# ==========================================

def _cache_key(text: str) -> str:
    return cache.create_key(
        text=text,
        model_name=MODEL_NAME,
        dimensions=EMBEDDING_DIMENSIONS,
        api_url=API_URL
    )


def generate_embedding(
    text: str,
    use_cache: bool = True
) -> list:
    """Generate or retrieve one embedding."""

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Input text cannot be empty")

    key = _cache_key(text)

    if use_cache:
        cached = cache.get(key)

        if cached is not None:
            if len(cached) == EMBEDDING_DIMENSIONS:
                return cached

    embedding = _request_embedding(text)

    text_hash = hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()

    cache.set(
        cache_key=key,
        text_hash=text_hash,
        model_name=MODEL_NAME,
        dimensions=EMBEDDING_DIMENSIONS,
        embedding=embedding
    )

    return embedding


# ==========================================
# MULTI-TEXT PROCESSING
# ==========================================

def generate_embeddings(
    texts: list,
    max_workers: int = MAX_WORKERS,
    use_cache: bool = True
) -> list:
    """
    Generate embeddings for multiple texts.

    Each uncached text gets one API request.
    Requests run concurrently, not as a batch.
    Returned embeddings preserve input order.
    """

    if not texts:
        return []

    if max_workers < 1:
        raise ValueError("max_workers must be at least 1")

    if max_workers > MAX_WORKERS:
        raise ValueError(
            f"Maximum allowed concurrency is currently {MAX_WORKERS}"
        )

    if not all(
        isinstance(text, str) and text.strip()
        for text in texts
    ):
        raise ValueError(
            "All input texts must be non-empty strings"
        )

    validate_configuration()

    results = [None] * len(texts)

    # Find cached and uncached texts.
    missing = {}

    for index, text in enumerate(texts):

        key = _cache_key(text)

        if use_cache:
            cached = cache.get(key)

            if (
                cached is not None
                and len(cached) == EMBEDDING_DIMENSIONS
            ):
                results[index] = cached
                continue

        # Deduplicate identical text within this request.
        if key not in missing:
            missing[key] = {
                "text": text,
                "indices": []
            }

        missing[key]["indices"].append(index)

    if not missing:
        print("All embeddings retrieved from cache.")
        return results

    print(f"Total texts: {len(texts)}")
    print(f"Cache hits: {len(texts) - sum(len(v['indices']) for v in missing.values())}")
    print(f"New API requests required: {len(missing)}")
    print(f"Maximum concurrent requests: {max_workers}")

    # Execute only missing embeddings.
    with ThreadPoolExecutor(max_workers=max_workers) as executor:

        futures = {
            key: executor.submit(
                _request_embedding,
                item["text"]
            )
            for key, item in missing.items()
        }

        # Store successful results in original positions.
        for key, future in futures.items():

            embedding = future.result()
            item = missing[key]

            text = item["text"]

            text_hash = hashlib.sha256(
                text.encode("utf-8")
            ).hexdigest()

            cache.set(
                cache_key=key,
                text_hash=text_hash,
                model_name=MODEL_NAME,
                dimensions=EMBEDDING_DIMENSIONS,
                embedding=embedding
            )

            for index in item["indices"]:
                results[index] = embedding

    if any(result is None for result in results):
        raise RuntimeError("Some embeddings were not generated")

    return results
