import os
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from db_config import get_pg_connection
from nebius_embeddings import NebiusEmbeddings
from langchain_community.vectorstores import PGVector
from langchain.docstore.document import Document
from dotenv import load_dotenv

load_dotenv()

def fetch_table_metadata():
    conn = get_pg_connection()
    cursor = conn.cursor()
    
    query = """
        SELECT table_schema, table_name, column_name, data_type
        FROM information_schema.columns
        WHERE 1=1
        AND table_schema IN ('api_backend')
        AND table_name in ('customers','accounts')
        ORDER BY table_schema, table_name, ordinal_position;
    """
    
    cursor.execute(query)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return rows

def prepare_documents(rows):
    docs = []
    for schema, table, column, dtype in rows:
        text = f"Table: {schema}.{table}, Column: {column}, Type: {dtype}"
        metadata = {
            "table_name": f"{schema}.{table}",
            "column_name": column,
            "description": f"{column} column of type {dtype} in table {schema}.{table}"
        }
        docs.append(Document(page_content=text, metadata=metadata))
    return docs

def embed_and_store():
    rows = fetch_table_metadata()
    docs = prepare_documents(rows)

    CONNECTION_STRING = f"postgresql+psycopg2://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@{os.getenv('POSTGRES_HOST')}/{os.getenv('POSTGRES_DB')}"
    
    vectorstore = PGVector.from_documents(
        documents=docs,
        embedding= NebiusEmbeddings(),
        collection_name="warehouse_metadata_vectors",
        connection_string=CONNECTION_STRING,
    )

    print(f"✅ Inserted {len(docs)} metadata rows into pgvector!")

if __name__ == "__main__":
    embed_and_store()