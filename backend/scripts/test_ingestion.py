
import json

from pathlib import Path

from app.rag.document_loader import load_documents
from app.rag.chunker import create_document_chunks


def main():

    print("\nLoading documents...\n")

    documents = load_documents()

    print(f"\nTotal documents loaded: {len(documents)}")

    if not documents:
        print("No documents found. Check your folder location.")
        return

    print("\nCreating chunks...\n")

    chunks = create_document_chunks(documents)

    print(f"Total chunks generated: {len(chunks)}")

    output_dir = (
        Path(__file__).resolve().parents[2]
        / "knowledge_base" / "chunks"
    )

    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "travel_chunks.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(chunks, file, indent=4, ensure_ascii=False)

    print(f"\nChunks saved to: {output_file}")

    if chunks:
        print("\nSample chunk:")
        print(chunks[0]["text"][:500])


if __name__ == "__main__":
    main()
