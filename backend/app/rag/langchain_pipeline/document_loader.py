from pathlib import Path

from langchain_community.document_loaders import Docx2txtLoader


ROOT_DIR = Path(__file__).resolve().parents[4]

DOCUMENTS_DIR = ROOT_DIR / "knowledge_base" / "raw_documents"


def load_documents():
    documents = []

    for file_path in DOCUMENTS_DIR.rglob("*.docx"):
        loader = Docx2txtLoader(str(file_path))
        loaded_docs = loader.load()

        for doc in loaded_docs:
            doc.metadata["source"] = file_path.name
            doc.metadata["city"] = (
                "Delhi" if "delhi" in file_path.name.lower()
                else "Jaipur" if "jaipur" in file_path.name.lower()
                else "Unknown"
            )

        documents.extend(loaded_docs)

    return documents