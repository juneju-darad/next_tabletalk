# routes/vector_search.py

from fastapi import APIRouter
from pydantic import BaseModel
from nebius_embeddings import NebiusEmbeddings
from lib.db import get_connection

router = APIRouter()

# -------------------------------
# 📥 Request model for user prompt
# -------------------------------
class QueryRequest(BaseModel):
    prompt: str

# -------------------------------
# 🧠 Vector search logic
# -------------------------------
def find_similar_columns(prompt: str) -> list[dict]:
    # 1. Embed the prompt
    embedder = NebiusEmbeddings()
    vector = embedder.embed_query(prompt)

    # 2. Connect to PostgreSQL (pgvector)
    conn = get_connection("postgres")
    cur = conn.cursor()

    # 3. Search top 5 similar columns
    cur.execute("""
        SELECT table_schema, table_name, column_name, data_type, description,
               embedding <=> %s::vector AS distance
        FROM tabletalk.knowledge_vectors
        ORDER BY distance
        LIMIT 5;
    """, (vector,))

    rows = cur.fetchall()
    cur.close()
    conn.close()

    # 4. Format results
    return [
        {
            "table_schema": r[0],
            "table_name": r[1],
            "column_name": r[2],
            "data_type": r[3],
            "description": r[4],
            "distance": r[5],
        } for r in rows
    ]

# -------------------------------
# 🌐 FastAPI route
# -------------------------------
@router.post("/vector_search")
def vector_search(payload: QueryRequest):
    prompt = payload.prompt
    matches = find_similar_columns(prompt)
    return {"matches": matches}