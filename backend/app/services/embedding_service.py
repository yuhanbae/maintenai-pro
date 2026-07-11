"""
Embedding provider abstraction. Claude doesn't expose an embeddings endpoint,
so document/query embeddings go through Voyage AI (Anthropic's recommended
embedding partner) behind the same kind of swappable interface used for
`AIProvider` — a local/sentence-transformers provider can be dropped in later
for fully on-prem deployments without touching the indexing or retrieval code.
"""
from abc import ABC, abstractmethod

import voyageai

from app.core.config import settings

EMBEDDING_DIM = 1024  # voyage-3 output dimension


class EmbeddingProvider(ABC):
    @abstractmethod
    async def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    @abstractmethod
    async def embed_query(self, text: str) -> list[float]: ...


class VoyageEmbeddingProvider(EmbeddingProvider):
    def __init__(self) -> None:
        self._client = voyageai.AsyncClient(api_key=settings.VOYAGE_API_KEY)

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        result = await self._client.embed(texts, model="voyage-3", input_type="document")
        return result.embeddings

    async def embed_query(self, text: str) -> list[float]:
        result = await self._client.embed([text], model="voyage-3", input_type="query")
        return result.embeddings[0]


def get_embedding_provider() -> EmbeddingProvider:
    return VoyageEmbeddingProvider()
