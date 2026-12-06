import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI


PROJECT_ROOT = Path(__file__).resolve().parents[4]
load_dotenv(PROJECT_ROOT / ".env", override=False)

API_URL = os.getenv("API_URL")
API_KEY = os.getenv("API_KEY")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-5-mini")


def get_llm():
    if not API_URL:
        raise ValueError("API_URL missing in .env")

    if not API_KEY:
        raise ValueError("API_KEY missing in .env")

    return ChatOpenAI(
        model=MODEL_NAME,
        openai_api_key=API_KEY,
        openai_api_base=API_URL.rsplit("/chat/completions", 1)[0],
        default_headers={
            "X-API-KEY": API_KEY
        },
        temperature=0.3,
        max_tokens=1000,
        timeout=120
    )
