from langchain_community.vectorstores import FAISS

from app.rag.langchain_pipeline.embeddings import CoforgeEmbeddings


def create_vector_store(documents):
    embeddings = CoforgeEmbeddings()

    vector_store = FAISS.from_documents(
        documents=documents,
        embedding=embeddings
    )

    return vector_store


def save_vector_store(vector_store, path):
    vector_store.save_local(path)


def load_vector_store(path):
    embeddings = CoforgeEmbeddings()

    return FAISS.load_local(
        path,
        embeddings,
        allow_dangerous_deserialization=True
    )