
import os
import requests

from pathlib import Path
from dotenv import load_dotenv


# ==========================================
# 1. LOAD ENVIRONMENT
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = PROJECT_ROOT / ".env"

load_dotenv(ENV_PATH, override=True)

API_URL = os.getenv("EMBEDDING_API_URL")
API_KEY = os.getenv("EMBEDDING_API_KEY")
DIMENSIONS = int(os.getenv("EMBEDDING_DIMENSIONS", "746"))

if not API_URL or not API_KEY:
    raise ValueError("Embedding API configuration missing")


# ==========================================
# 2. TEST INPUT
# ==========================================

texts = [
    "India Gate is a famous monument in Delhi.",
    "Hawa Mahal is a historical attraction in Jaipur."
]

payload = {
    "texts": texts,
    "dimensions": DIMENSIONS
}

headers = {
    "Content-Type": "application/json",
    "X-API-KEY": API_KEY
}


# ==========================================
# 3. API REQUEST
# ==========================================

print("Sending batch request...")
print("Input count:", len(texts))

response = requests.post(
    API_URL,
    headers=headers,
    json=payload,
    timeout=60
)

response.raise_for_status()

data = response.json()


# ==========================================
# 4. INSPECT RESPONSE STRUCTURE
# ==========================================

embeddings = data.get("embeddings")
usage = data.get("usage", {})

print("\nResponse inspection")
print("-------------------")

print("Response type:", type(data).__name__)
print("Response keys:", list(data.keys()))
print("Embeddings type:", type(embeddings).__name__)

if isinstance(embeddings, list):

    print("Embeddings length:", len(embeddings))

    if embeddings:
        print(
            "First element type:",
            type(embeddings[0]).__name__
        )

        if isinstance(embeddings[0], list):
            print("Nested vector count:", len(embeddings))

            for i, vector in enumerate(embeddings):
                print(
                    f"Vector {i + 1} dimensions:",
                    len(vector)
                )

        elif isinstance(embeddings[0], (int, float)):
            print("Flat vector dimensions:", len(embeddings))

        else:
            print("Unexpected first element:", embeddings[0])

else:
    print("Unexpected embeddings structure:", embeddings)

print("\nUsage information:", usage)

print("\nDiagnostic completed.")
