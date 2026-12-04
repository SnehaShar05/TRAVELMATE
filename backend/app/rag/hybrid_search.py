
import re

from app.rag.vector_store import search_similar_chunks
from app.rag.bm25_search import (
    search_bm25,
    load_bm25_store
)
from app.rag.reranker import (
    rerank_results,
    detect_query_intent
)


# ==========================================
# CITY DETECTION
# ==========================================

def get_available_cities() -> list[str]:
    """
    Get unique city names dynamically from BM25 metadata.
    """

    _, metadata = load_bm25_store()

    cities = {
        item.get("city", "").strip()
        for item in metadata
        if isinstance(item.get("city"), str)
        and item.get("city").strip()
    }

    return sorted(cities, key=len, reverse=True)


def detect_cities(query: str) -> list[str]:
    """
    Detect all available cities mentioned in a query.
    """

    available_cities = get_available_cities()
    detected_cities = []

    for city in available_cities:

        pattern = (
            r"(?<!\w)"
            + re.escape(city)
            + r"(?!\w)"
        )

        if re.search(pattern, query, flags=re.IGNORECASE):
            detected_cities.append(city)

    return detected_cities


# ==========================================
# CITY FILTERING
# ==========================================

def filter_results_by_city(
    results: list[dict],
    cities: list[str]
) -> list[dict]:
    """
    Keep results belonging to any detected city.
    """

    if not cities:
        return results

    selected_cities = {
        city.casefold()
        for city in cities
    }

    filtered_results = []

    for result in results:

        city = result.get("city")

        if not city:
            extra_metadata = result.get("metadata", {})

            if isinstance(extra_metadata, dict):
                city = extra_metadata.get("city")

        if (
            isinstance(city, str)
            and city.strip().casefold() in selected_cities
        ):
            filtered_results.append(result)

    return filtered_results


# ==========================================
# RECIPROCAL RANK FUSION
# ==========================================

def reciprocal_rank_fusion(
    result_lists: list[tuple[str, list[dict]]],
    rrf_k: int = 60
):
    """
    Combine multiple ranked result lists.

    RRF score:
        sum(1 / (rrf_k + rank))
    """

    if rrf_k <= 0:
        raise ValueError("rrf_k must be positive")

    fused_results = {}

    for method, results in result_lists:

        for rank, result in enumerate(results, start=1):

            chunk_id = result["chunk_id"]

            if chunk_id not in fused_results:

                fused_results[chunk_id] = {
                    **result,
                    "rrf_score": 0.0,
                    "faiss_rank": None,
                    "bm25_rank": None,
                    "faiss_score": None,
                    "bm25_score": None,
                    "retrieval_methods": []
                }

            fused = fused_results[chunk_id]

            fused["rrf_score"] += (
                1.0 / (rrf_k + rank)
            )

            if method == "faiss":
                fused["faiss_rank"] = rank
                fused["faiss_score"] = result.get("score")

            elif method == "bm25":
                fused["bm25_rank"] = rank
                fused["bm25_score"] = result.get("bm25_score")

            if method not in fused["retrieval_methods"]:
                fused["retrieval_methods"].append(method)

    ranked_results = sorted(
        fused_results.values(),
        key=lambda item: item["rrf_score"],
        reverse=True
    )

    return ranked_results


# ==========================================
# HYBRID SEARCH
# ==========================================

def search_hybrid(
    query: str,
    top_k: int = 5,
    candidate_k: int = 10,
    rrf_k: int = 60
):
    """
    Perform FAISS + BM25 hybrid retrieval,
    followed by query-aware reranking.
    """

    if not query or not query.strip():
        raise ValueError("Query cannot be empty")

    if top_k < 1 or candidate_k < 1:
        raise ValueError(
            "top_k and candidate_k must be positive"
        )

    print("\n========================================")
    print("TRAVELMATE HYBRID SEARCH")
    print("========================================")

    # --------------------------------------
    # STEP 1: Detect cities and intent
    # --------------------------------------

    detected_cities = detect_cities(query)
    query_intent = detect_query_intent(query)

    print("Detected intent:", query_intent)

    _, bm25_metadata = load_bm25_store()
    total_chunks = len(bm25_metadata)

    if detected_cities:

        print("Detected cities:", detected_cities)

        retrieval_limit = total_chunks

    else:

        print("No city detected. Searching globally.")

        retrieval_limit = candidate_k

    # --------------------------------------
    # STEP 2: FAISS retrieval
    # --------------------------------------

    print("\nRunning FAISS semantic search...")

    faiss_results = search_similar_chunks(
        query=query,
        top_k=retrieval_limit
    )

    print("FAISS candidates:", len(faiss_results))

    # --------------------------------------
    # STEP 3: BM25 retrieval
    # --------------------------------------

    print("\nRunning BM25 keyword search...")

    bm25_results = search_bm25(
        query=query,
        top_k=retrieval_limit
    )

    print("BM25 candidates:", len(bm25_results))

    # --------------------------------------
    # STEP 4: City filtering
    # --------------------------------------

    if detected_cities:

        faiss_results = filter_results_by_city(
            faiss_results,
            detected_cities
        )

        bm25_results = filter_results_by_city(
            bm25_results,
            detected_cities
        )

        print("\nAfter city filtering:")
        print("FAISS:", len(faiss_results))
        print("BM25:", len(bm25_results))

        faiss_results = faiss_results[:candidate_k]
        bm25_results = bm25_results[:candidate_k]

    # --------------------------------------
    # STEP 5: Reciprocal Rank Fusion
    # --------------------------------------

    print("\nCombining results using RRF...")

    fused_results = reciprocal_rank_fusion(
        [
            ("faiss", faiss_results),
            ("bm25", bm25_results)
        ],
        rrf_k=rrf_k
    )

    print("RRF results:", len(fused_results))

    # --------------------------------------
    # STEP 6: Query-aware reranking
    # --------------------------------------

    print("\nReranking results based on query intent...")

    reranked_results = rerank_results(
        query=query,
        results=fused_results
    )

    # --------------------------------------
    # STEP 7: Select final top-k results
    # --------------------------------------

    final_results = reranked_results[:top_k]

    print("\nFinal results:", len(final_results))

    print("\nTop results:")

    for rank, result in enumerate(final_results, start=1):

        print(
            f"{rank}. {result['chunk_id']} "
            f"| RRF: {result['rrf_score']:.5f} "
            f"| Rerank: {result['rerank_score']:.5f}"
        )

    print("========================================")

    return final_results
