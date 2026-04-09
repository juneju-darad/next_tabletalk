from langchain_community.vectorstores import PGVector
from nebius_embeddings import NebiusEmbeddings
from langchain.docstore.document import Document
import os

def get_vectorstore_retriever():
    CONNECTION_STRING = f"postgresql+psycopg2://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@{os.getenv('POSTGRES_HOST')}/{os.getenv('POSTGRES_DB')}"
    
    vectorstore = PGVector(
        connection_string=CONNECTION_STRING,
        collection_name="warehouse_metadata_vectors",
        embedding_function=NebiusEmbeddings()
    )
    return vectorstore.as_retriever()