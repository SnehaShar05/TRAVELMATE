
from app.rag.hybrid_search import search_hybrid
from app.rag.context_builder import build_context


def main():

    query = "Which historical monuments should I visit in Delhi?"

    print("\n" + "=" * 60)
    print("TRAVELMATE CONTEXT BUILDER TEST")
    print("=" * 60)

    # Step 1: Retrieve reranked results.
    print("\nSTEP 1: Running hybrid search...")

    results = search_hybrid(
        query=query,
        top_k=5
    )

    print("Retrieved chunks:", len(results))

    # Step 2: Build context.
    print("\nSTEP 2: Building context...")

    output = build_context(
        results=results,
        max_chunks=5,
        max_context_chars=12000
    )

    # Step 3: Display context.
    print("\nSTEP 3: Generated context")
    print("-" * 60)
    print(output["context"])

    # Step 4: Display sources.
    print("\nSTEP 4: Source references")
    print("-" * 60)

    for source in output["sources"]:
        print(source)

    # Step 5: Summary.
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    print("Retrieved chunks:", len(results))
    print("Context sections:", len(output["sources"]))
    print("Context characters:", len(output["context"]))

    print("\nContext builder test completed.")


if __name__ == "__main__":
    main()
