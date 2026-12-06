
from app.rag.hybrid_search import search_hybrid
from app.rag.context_builder import build_context
from app.rag.answer_generator import generate_answer


def main():

    query = "Which historical monuments should I visit in Delhi?"

    print("\n" + "=" * 60)
    print("TRAVELMATE ANSWER GENERATION TEST")
    print("=" * 60)

    # STEP 1: Hybrid retrieval
    print("\nSTEP 1: Running hybrid search...")

    results = search_hybrid(
        query=query,
        top_k=5
    )

    print("Retrieved chunks:", len(results))

    # STEP 2: Build context
    print("\nSTEP 2: Building context...")

    context_data = build_context(
        results=results,
        max_chunks=5,
        max_context_chars=12000
    )

    print("Context sections:", len(context_data["sources"]))
    print("Context characters:", len(context_data["context"]))

    # STEP 3: Generate answer
    print("\nSTEP 3: Calling Coforge LLM...")

    output = generate_answer(
        query=query,
        context_data=context_data
    )

    # STEP 4: Display answer
    print("\n" + "=" * 60)
    print("TRAVELMATE RESPONSE")
    print("=" * 60)

    print("\nANSWER:\n")
    print(output["answer"])

    # STEP 5: Display sources
    print("\n" + "=" * 60)
    print("SOURCE REFERENCES")
    print("=" * 60)

    for source in output["sources"]:
        print(
            f'{source["source_id"]} | '
            f'{source["file_name"]} | '
            f'{source["city"]}'
        )

    print("\nSource IDs:", output["source_ids"])

    print("\n" + "=" * 60)
    print("ANSWER GENERATION TEST COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    main()
