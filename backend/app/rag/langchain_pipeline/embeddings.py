from langchain_core.embeddings import Embeddings

from app.rag.embedder import (
    generate_embedding,
    generate_embeddings
)


class CoforgeEmbeddings(Embeddings):

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple documents."""
        return generate_embeddings(texts)

    def embed_query(self, text: str) -> list[float]:
        """Generate embedding for a user query."""
        return generate_embedding(text)