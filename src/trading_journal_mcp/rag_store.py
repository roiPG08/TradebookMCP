import json
import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

from trading_journal_mcp.config import settings


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 80) -> list[str]:

    if overlap >= chunk_size:
        raise ValueError("Overlap must be less than chunk_size")
    start = 0
    chunks = []
    while start < len(text):
        chunk = text[start: start + chunk_size].strip()
        if chunk:
            chunks.append(chunk)
        start += chunk_size - overlap

    return chunks

class RagStore:
    def __init__(self, model_name: str = "BAAI/bge-small-en-v1.5") -> None:
        self.model = SentenceTransformer(model_name)

    def _connect(self, register:bool = True) -> psycopg.Connection:
        conn = psycopg.connect(settings.database_url)
        if register:
            register_vector(conn)
        return conn

    def init_db(self) -> None:
        with self._connect(register=False) as conn:
            with conn.cursor() as cur:
                cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS trading_notes (
                        id BIGSERIAL PRIMARY KEY, 
                        page_id TEXT NOT NULL, 
                        title TEXT NOT NULL, 
                        chunk_index INT NOT NULL, 
                        chunk_text TEXT NOT NULL, 
                        metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
                        embedding vector(384) NOT NULL
                    );
                """)
            conn.commit()

    def index_page(
        self,
        page_id: str,
        title: str,
        content: str,
        metadata: dict | None = None,
    ) -> int:
        chunks = chunk_text(content)
        if not chunks:
            return 0

        embeddings = self.model.encode(chunks)
        meta_json = json.dumps(metadata or {})

        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM trading_notes WHERE page_id = %s;", (page_id,))
                for idx, (chunk, vec) in enumerate(zip(chunks, embeddings)):
                    cur.execute(
                        """
                        INSERT INTO trading_notes (page_id, title, chunk_index, chunk_text, metadata, embedding)
                        VALUES (%s, %s, %s, %s, %s::jsonb, %s);
                        """,
                        (page_id, title, idx, chunk, meta_json, vec),
                    )
            conn.commit()

        return len(chunks)

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        query_vec = self.model.encode(query)

        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT page_id, title, chunk_text, metadata, 1 - (embedding <=> %s) AS similarity
                    FROM trading_notes
                    ORDER BY embedding <=> %s
                    LIMIT %s;
                    """,
                    (query_vec, query_vec, top_k),
                )
                rows = cur.fetchall()

        return [
            {
                "page_id": row[0],
                "title": row[1],
                "chunk_text": row[2],
                "metadata": row[3],
                "similarity": round(float(row[4]), 4),
            }
            for row in rows
        ]

if __name__ == "__main__":
    store = RagStore()
    store.init_db()
    print("Baza zainicjalizowana!")

    store.index_page("test-1", "SOLUSDT Short", "Entered too early out of FOMO during NY open, ignored 1m structure.")
    store.index_page("test-2", "LINKUSDT Long",
                     "Clean retest of demand zone, and patient confirmation on higher timeframe, +2.5R.")

    for hit in store.search("impulsive greedy entry without waiting"):
        print(hit["similarity"], hit["title"], "->", hit["chunk_text"])
