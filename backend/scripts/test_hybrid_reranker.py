
from app.rag.hybrid_search import search_hybrid


queries = [
    "Which historical monuments should I visit in Delhi?",
    "What are the best cultural experiences in Jaipur?",
    "What are the best places to visit in Jaipur?",
    "Tell me about road and transportation conditions in Delhi."
]


for query in queries:

    print("\n\n")
    print("#" * 65)
    print("QUERY:", query)
    print("#" * 65)

    results = search_hybrid(
        query=query,
        top_k=5,
        candidate_k=10
    )

    for rank, result in enumerate(results, start=1):

        print("\nRank:", rank)
        print("Chunk ID:", result["chunk_id"])
        print("City:", result.get("city"))
        print("Document type:", result.get("document_type"))
        print("RRF score:", round(result["rrf_score"], 5))
        print("Rerank score:", round(result["rerank_score"], 5))
        print("Multiplier:", result["rerank_multiplier"])
        print("Intent:", result["query_intent"])
        print("Text:", result["text"][:350])
        print("-" * 55)
