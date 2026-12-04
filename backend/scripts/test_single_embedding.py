
from app.rag.embedder import generate_embedding

print("Testing a single Coforge embedding request...")

try:
    embedding = generate_embedding(
        "India Gate is a famous monument in Delhi.",
        use_cache=False
    )

    print("\nSUCCESS")
    print("Embedding dimensions:", len(embedding))
    print("First five values:", embedding[:5])

except Exception as e:
    print("\nEMBEDDING FAILED")
    print("Error type:", type(e).__name__)
    print("Error:", repr(e))
