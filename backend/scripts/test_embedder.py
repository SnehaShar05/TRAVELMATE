from app.rag.embedder import (
    generate_embedding,
    get_embedding_dimension
)

text = "India Gate is a famous monument in New Delhi."

print("Testing Coforge embedding API...")

embedding = generate_embedding(text)

print("Embedding generated successfully!")
print("Expected dimension:", get_embedding_dimension())
print("Actual dimension:", len(embedding))
print("First 5 values:", embedding[:5])

assert len(embedding) == get_embedding_dimension(), (
    "Embedding dimension mismatch!"
)

print("TEST PASSED")