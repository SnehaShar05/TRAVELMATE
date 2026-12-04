
from app.rag.bm25_search import search_bm25
from app.rag.hybrid_search import search_hybrid


def print_results(title, results):

    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)

    if not results:
        print("No results found.")
        return

    for rank, result in enumerate(results, start=1):

        print(f"\nRank: {rank}")
        print("-" * 50)

        print("Chunk ID:", result.get("chunk_id"))
        print("Source:", result.get("file_name"))
        print("Document ID:", result.get("document_id"))
        print("Chunk Index:", result.get("chunk_index"))

        bm25_score = result.get("bm25_score")
        faiss_score = result.get("faiss_score")
        rrf_score = result.get("rrf_score")

        if bm25_score is not None:
            print("BM25 Score:", round(bm25_score, 4))

        if faiss_score is not None:
            print("FAISS Score:", round(faiss_score, 4))

        if rrf_score is not None:
            print("RRF Score:", round(rrf_score, 6))
            print("Retrieved By:", result.get("retrieval_methods"))

        print("\nText:")
        print(result.get("text", "")[:300])


def run_test(query):

    print("\n\n" + "#" * 70)
    print("QUERY:", query)
    print("#" * 70)

    # ------------------------------------------
    # STEP 1: BM25 KEYWORD SEARCH
    # ------------------------------------------

    print("\nRunning BM25 keyword search...")

    bm25_results = search_bm25(
        query=query,
        top_k=5
    )

    # ------------------------------------------
    # STEP 2: HYBRID SEARCH (FAISS + BM25 + RRF)
    # ------------------------------------------

    hybrid_results = search_hybrid(
        query=query,
        top_k=5,
        candidate_k=10,
        rrf_k=60
    )

    # ------------------------------------------
    # STEP 3: DISPLAY RESULTS
    # ------------------------------------------

    print_results(
        "BM25 SEARCH RESULTS",
        bm25_results
    )

    print_results(
        "HYBRID SEARCH RESULTS (FAISS + BM25 + RRF)",
        hybrid_results
    )


if __name__ == "__main__":

    print("=" * 70)
    print("TRAVELMATE HYBRID SEARCH TEST")
    print("=" * 70)

    # Test 1: Natural language query
    run_test(
        "Which historical monuments should I visit in Delhi?"
    )

    # Test 2: Exact attraction identifier
    run_test(
        "DEL-ATT-001"
    )

    print("\n\n" + "=" * 70)
    print("HYBRID SEARCH TESTING COMPLETED")
    print("=" * 70)
