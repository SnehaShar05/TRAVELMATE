from langchain_core.output_parsers import StrOutputParser

from app.rag.langchain_pipeline.document_loader import load_documents
from app.rag.langchain_pipeline.document_splitter import split_documents
from app.rag.langchain_pipeline.retriever import HybridRetriever
from app.rag.langchain_pipeline.reranker import rerank_documents
from app.rag.langchain_pipeline.prompt_template import travel_prompt
from app.rag.langchain_pipeline.llm import get_llm


# Initialize pipeline only once
_retriever = None
_chain = None


def initialize_pipeline():
    global _retriever, _chain

    if _retriever is not None and _chain is not None:
        return

    print("Loading travel documents...")

    documents = load_documents()
    chunks = split_documents(documents)

    print(f"Loaded {len(documents)} documents")
    print(f"Created {len(chunks)} chunks")

    _retriever = HybridRetriever(chunks)

    _chain = travel_prompt | get_llm() | StrOutputParser()

    print("TravelMate LangChain pipeline initialized!")


def generate_answer(query: str):
    if not query or not query.strip():
        raise ValueError("Query cannot be empty")

    initialize_pipeline()

    retrieved_docs = _retriever.retrieve(query, top_k=10)

    ranked_docs = rerank_documents(
        query,
        retrieved_docs,
        top_k=5
    )

    context = "\n\n".join(
        doc.page_content for doc in ranked_docs
    )

    answer = _chain.invoke({
        "context": context,
        "question": query
    })

    sources = [
        {
            "source": doc.metadata.get("source", "Unknown"),
            "city": doc.metadata.get("city", "Unknown")
        }
        for doc in ranked_docs
    ]

    return {
        "query": query,
        "answer": answer,
        "sources": sources
    }