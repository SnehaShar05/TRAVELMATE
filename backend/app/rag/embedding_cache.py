
import sqlite3
import hashlib
import json
from pathlib import Path
from typing import Optional


PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATABASE_DIR = PROJECT_ROOT / "storage" / "database"
DATABASE_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_PATH = DATABASE_DIR / "embedding_cache.sqlite3"


class EmbeddingCache:

    def __init__(self, db_path=DATABASE_PATH):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._create_table()

    def _get_connection(self):
        return sqlite3.connect(self.db_path, timeout=30)

    def _create_table(self):
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS embeddings (
                    cache_key TEXT PRIMARY KEY,
                    text_hash TEXT NOT NULL,
                    embedding TEXT NOT NULL
                )
            """)
            conn.commit()

    @staticmethod
    def create_key(text, model_name, dimensions, api_url):
        content = f"{api_url}|{model_name}|{dimensions}|{text}"
        return hashlib.sha256(content.encode("utf-8")).hexdigest()

    def get(self, cache_key) -> Optional[list]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT embedding FROM embeddings WHERE cache_key = ?",
                (cache_key,)
            ).fetchone()

        if row is None:
            return None

        return json.loads(row[0])

    def set(self,cache_key,embedding,text=None,text_hash=None,model_name=None,
    dimensions=None,
    api_url=None,
    **kwargs):
     if text_hash is None:
        if text is None:
            raise ValueError("Either text or text_hash is required")

        text_hash = hashlib.sha256(
            text.encode("utf-8")
        ).hexdigest()

     with self._get_connection() as conn:
        conn.execute("""
            INSERT OR REPLACE INTO embeddings
            (cache_key, text_hash, embedding)
            VALUES (?, ?, ?)
        """, (
            cache_key,
            text_hash,
            json.dumps(embedding)
        ))
        conn.commit()

    def count(self):
        with self._get_connection() as conn:
            result = conn.execute(
                "SELECT COUNT(*) FROM embeddings"
            ).fetchone()

        return result[0]
