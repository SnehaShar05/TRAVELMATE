from langchain_community.retrievers import BM25Retriever

from app.rag.langchain_pipeline.vector_store import create_vector_store


class HybridRetriever:

    def __init__(self, documents):
        self.vector_store = create_vector_store(documents)

        self.vector_retriever = self.vector_store.as_retriever(
            search_kwargs={"k": 5}
        )

        self.bm25_retriever = BM25Retriever.from_documents(
            documents,
            k=5
        )

    def retrieve(self, query, top_k=5):
        vector_results = self.vector_retriever.invoke(query)
        bm25_results = self.bm25_retriever.invoke(query)

        scores = {}
        documents = {}

        # Reciprocal Rank Fusion
        for result_list in [vector_results, bm25_results]:
            for rank, doc in enumerate(result_list):
                key = (
                    doc.metadata.get("source", ""),
                    doc.page_content
                )

                scores[key] = scores.get(key, 0) + (
                    1 / (60 + rank + 1)
                )

                documents[key] = doc

        ranked_results = sorted(
            documents.values(),
            key=lambda doc: scores[
                (doc.metadata.get("source", ""), doc.page_content)
            ],
            reverse=True
        )

        return ranked_results[:top_k]