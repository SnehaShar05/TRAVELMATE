from app.rag.answer_generator import build_travel_prompt
from app.rag.hybrid_search import search_hybrid
from app.rag.context_builder import build_context
from app.rag.llm import generate_completion


def main():

    query = "What are the famous historical monuments in Delhi?"

    # ==========================================
    # STEP 1: HYBRID RETRIEVAL
    # ==========================================

    print("\nSTEP 1: Retrieving relevant information...\n")

    results = search_hybrid(
        query=query,
        top_k=5
    )

    # ==========================================
    # STEP 2: BUILD CONTEXT
    # ==========================================

    context_data = build_context(
        results=results,
        max_chunks=5,
        max_context_chars=12000
    )

    context = context_data["context"]
    sources = context_data["sources"]

    print("\n" + "=" * 50)
    print("RETRIEVAL SUMMARY")
    print("=" * 50)

    print("Retrieved chunks:", len(sources))
    print("Context characters:", len(context))

    # ==========================================
    # STEP 3: BUILD TRAVELMATE PROMPT
    # ==========================================

    prompt = build_travel_prompt(
    query=query,
    context=context
)


    # ==========================================
    # STEP 4: GENERATE ANSWER
    # ==========================================

    print("\nSTEP 2: Sending full RAG prompt to Coforge...")

    try:

        answer = generate_completion(
            prompt=prompt,
            temperature=0.3,
            top_p=0.9,
            max_tokens=1000
        )

        print("\n" + "=" * 50)
        print("TRAVELMATE GENERATED ANSWER")
        print("=" * 50)

        print(answer)

        # ==========================================
        # STEP 5: DISPLAY SOURCE INFORMATION
        # ==========================================

        print("\n" + "=" * 50)
        print("RETRIEVED SOURCES")
        print("=" * 50)

        for source in sources:
            print(
                f"{source['source_id']} | "
                f"{source['file_name']} | "
                f"City: {source['city']}"
            )

        print("\nRAG answer generation test completed.")

    except Exception as error:

        print("\n" + "=" * 50)
        print("RAG ANSWER GENERATION FAILED")
        print("=" * 50)

        print("Error:", str(error))


if __name__ == "__main__":
    main()
