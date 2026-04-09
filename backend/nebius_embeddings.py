import os
from typing import List
from langchain_core.embeddings import Embeddings
from openai import OpenAI

class NebiusEmbeddings(Embeddings):
    def __init__(self, model: str = None, api_key: str = None, base_url: str = None):
        self.model = model or os.getenv("EMBEDDING_MODEL")
        self.api_key = api_key or os.getenv("NEBIUS_API_KEY")
        self.base_url = base_url or os.getenv("NEBIUS_BASE_URL", "https://api.studio.nebius.com/v1/")

        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
        )

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        # Nebius currently only supports single input — workaround: loop
        embeddings = []
        for text in texts:
            response = self.client.embeddings.create(
                model=self.model,
                input=text
            )
            embeddings.append(response.data[0].embedding)
        return embeddings

    def embed_query(self, text: str) -> List[float]:
        response = self.client.embeddings.create(
            model=self.model,
            input=text
        )
        return response.data[0].embedding