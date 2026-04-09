import os
from typing import List, Tuple
import psycopg2
from psycopg2.extras import execute_values
from datetime import date
from dotenv import load_dotenv
from nebius_embeddings import NebiusEmbeddings

# === Load environment ===
load_dotenv()

# === Embedding Model ===
embedder = NebiusEmbeddings()

# === DB Config ===
USE_REDSHIFT = False  # Set True later if needed

PG_CONN = {
    "dbname": os.getenv("POSTGRES_DB"),
    "user": os.getenv("POSTGRES_USER"),
    "password": os.getenv("POSTGRES_PASSWORD"),
    "host": os.getenv("POSTGRES_HOST"),
    "port": os.getenv("POSTGRES_PORT", 5432),
}

REDSHIFT_CONN = {
    "dbname": os.getenv("REDSHIFT_DB"),
    "user": os.getenv("REDSHIFT_USER"),
    "password": os.getenv("REDSHIFT_PASSWORD"),
    "host": os.getenv("REDSHIFT_HOST"),
    "port": os.getenv("REDSHIFT_PORT", 5439),
}

# === Connect to DB ===
conn = psycopg2.connect(**(REDSHIFT_CONN if USE_REDSHIFT else PG_CONN))
cursor = conn.cursor()

# === Step 1: Fetch schema metadata ===
cursor.execute("""
    SELECT table_schema, table_name, column_name, data_type
    FROM information_schema.columns
    WHERE table_schema = 'api_backend'
      AND table_name IN ('customers', 'accounts', 'trades')
    ORDER BY table_schema, table_name, ordinal_position;
""")
all_columns: List[Tuple[str, str, str, str]] = cursor.fetchall()

# === Step 2: Fetch already embedded columns ===
cursor.execute("SELECT table_schema, table_name, column_name FROM tabletalk.knowledge_vectors;")
existing = set((r[0], r[1], r[2]) for r in cursor.fetchall())

# === Step 3: Prepare rows for embedding ===
new_chunks = []
for schema, table, column, dtype in all_columns:
    if (schema, table, column) in existing:
        continue  # Skip existing
    desc = f"{column.replace('_', ' ').capitalize()} of type {dtype} in the {table} table under {schema} schema."
    text = f"{schema}.{table}.{column}: {desc}"
    new_chunks.append((schema, table, column, dtype, desc, text))

if not new_chunks:
    print("✅ No new columns found to embed.")
    cursor.close()
    conn.close()
    exit(0)

# === Step 4: Embed descriptions ===
texts = [chunk[5] for chunk in new_chunks]
embeddings = embedder.embed_documents(texts)

# === Step 5: Prepare insert rows ===
records = [
    (schema, table, column, dtype, desc, embedding, date.today())
    for (schema, table, column, dtype, desc, _), embedding in zip(new_chunks, embeddings)
]

# === Step 6: Insert into table ===
insert_sql = """
INSERT INTO tabletalk.knowledge_vectors 
(table_schema, table_name, column_name, data_type, description, embedding, run_date)
VALUES %s
"""
execute_values(cursor, insert_sql, records)
conn.commit()
cursor.close()
conn.close()

print(f"✅ Successfully inserted {len(records)} new rows into tabletalk.knowledge_vectors")