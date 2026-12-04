
from app.rag.reranker import (
    detect_query_intent,
    rerank_results
)


queries = [
    "Which historical monuments should I visit in Delhi?",
    "What are the best cultural experiences in Jaipur?",
    "What are the best places to visit in Jaipur?",
    "Tell me about road and transportation conditions in Delhi.",
]


print("=" * 55)
print("TRAVELMATE RERANKER TEST")
print("=" * 55)

for query in queries:

    intent = detect_query_intent(query)

    print("\nQuery:", query)
    print("Detected intent:", intent)


# Sample result test
sample_results = [
    {
        "chunk_id": "road_chunk",
        "document_type": "travel_directory",
        "text": "Road conditions: Traffic is heavily congested.",
        "rrf_score": 0.035,
    },
    {
        "chunk_id": "fort_chunk",
        "document_type": "travel_directory",
        "text": (
            "Attraction: Red Fort\n"
            "Category: Historical monument - Mughal fort-palace"
        ),
        "rrf_score": 0.030,
    },
    {
        "chunk_id": "culture_chunk",
        "document_type": "city_overview",
        "text": "Culture and traditions: Local festivals and traditions.",
        "rrf_score": 0.025,
    },
]

print("\n" + "=" * 55)
print("SAMPLE RERANKING TEST")
print("=" * 55)

query = "Which historical monuments should I visit?"

results = rerank_results(query, sample_results)

for rank, result in enumerate(results, start=1):
    print(
        rank,
        result["chunk_id"],
        "| Original:",
        round(result["rrf_score"], 5),
        "| New:",
        round(result["rerank_score"], 5),
        "| Multiplier:",
        result["rerank_multiplier"]
    )
