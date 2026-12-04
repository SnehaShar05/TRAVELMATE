
from app.rag.vector_store import (
    build_vector_store,
    search_similar_chunks
)

from app.rag.embedding_cache import EmbeddingCache


def main():

    print("=" * 50)
    print("TRAVELMATE VECTOR STORE TEST")
    print("=" * 50)

    # Step 1: Build index
    print("\nSTEP 1: Building FAISS vector store")

    index = build_vector_store()

    print("Indexed vectors:", index.ntotal)

    # Step 2: Search
    print("\nSTEP 2: Testing semantic search")

    query = "Which historical monuments should I visit in Delhi?"

    print("Query:", query)

    results = search_similar_chunks(
        query=query,
        top_k=5
    )

    print("\nRetrieved results:")

    for number, result in enumerate(results, start=1):

        print("\n" + "-" * 45)
        print(f"Result {number}")
        print("Chunk ID:", result["chunk_id"])
        print("Source:", result["source"])
        print("Similarity score:", round(result["score"], 4))
        print("Text:", result["text"][:500])

    # Step 3: Cache information
    cache = EmbeddingCache()

    print("\n" + "=" * 50)
    print("TEST COMPLETED")
    print("FAISS vectors:", index.ntotal)
    print("Cached embeddings:", cache.count())
    print("=" * 50)


if __name__ == "__main__":
    main()
