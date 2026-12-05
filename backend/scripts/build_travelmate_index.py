from app.rag.vector_store import build_vector_store

print("=" * 50)
print("TRAVELMATE FAISS INDEX BUILDER")
print("=" * 50)

try:
    print("\nStarting FAISS index creation...")
    print("Please wait. Do not close the terminal.")

    index = build_vector_store()

    print("\n" + "=" * 50)
    print("SUCCESS!")
    print("FAISS index created successfully.")
    print("Total indexed vectors:", index.ntotal)
    print("Vector dimensions:", index.d)
    print("=" * 50)

except Exception as error:
    print("\nINDEX BUILD FAILED!")
    print("Error:", repr(error))
    raise