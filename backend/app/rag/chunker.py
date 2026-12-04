
from langchain_text_splitters import RecursiveCharacterTextSplitter


# ==========================================
# CHUNKING CONFIGURATION
# ==========================================

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150

SEPARATORS = [
    "\n\n",
    "\n",
    ". ",
    "? ",
    "! ",
    "; ",
    ": ",
    " ",
    ""
]


# ==========================================
# RECURSIVE TEXT CHUNKING
# ==========================================

def chunk_text(
    text: str,
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP
) -> list[str]:

    if not isinstance(text, str) or not text.strip():
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "overlap must be smaller than chunk_size"
        )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        separators=SEPARATORS,
        length_function=len,
        keep_separator=True
    )

    return splitter.split_text(text)


# ==========================================
# CREATE DOCUMENT CHUNKS
# ==========================================

def create_document_chunks(
    documents: list[dict]
) -> list[dict]:

    all_chunks = []

    for document in documents:

        content = document.get("content")

        if not isinstance(content, str):
            continue

        chunks = chunk_text(content)

        document_metadata = document.get("metadata", {})

        city = document.get("city")
        document_type = document.get("document_type")

        for index, text in enumerate(chunks):

            chunk_metadata = {
                **document_metadata,
                "city": city,
                "document_type": document_type
            }

            all_chunks.append({

                "chunk_id": (
                    f'{document["document_id"]}_chunk_{index}'
                ),

                "document_id": document["document_id"],
                "file_name": document["file_name"],
                "chunk_index": index,
                "text": text,

                # Metadata inherited from the document
                "city": city,
                "document_type": document_type,
                "metadata": chunk_metadata
            })

    return all_chunks
