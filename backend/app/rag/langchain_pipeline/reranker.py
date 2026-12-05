def rerank_documents(query, documents, top_k=5):
    query_words = set(query.lower().split())

    scored_documents = []

    for doc in documents:
        content = doc.page_content.lower()
        content_words = set(content.split())

        keyword_score = len(query_words & content_words)

        city = doc.metadata.get("city", "").lower()

        city_score = 0
        if city and city in query.lower():
            city_score = 3

        final_score = keyword_score + city_score

        scored_documents.append((final_score, doc))

    scored_documents.sort(
        key=lambda item: item[0],
        reverse=True
    )

    return [
        doc for score, doc in scored_documents[:top_k]
    ]