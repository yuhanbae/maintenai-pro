"""
Qdrant wrapper for the document RAG pipeline. One collection holds chunks
from every organization; org/equipment/document scoping is enforced via
Qdrant payload filters (never trust an org_id from the caller — always pass
the authenticated user's org_id in).

Two clients are exposed on purpose:
- `get_sync_client()` for the Celery indexing task (Celery tasks are sync).
- `get_async_client()` for the FastAPI request path (retrieval at chat time).
"""
import uuid

from qdrant_client import AsyncQdrantClient, QdrantClient, models

from app.core.config import settings
from app.services.embedding_service import EMBEDDING_DIM

COLLECTION_NAME = "document_chunks"


def get_sync_client() -> QdrantClient:
    return QdrantClient(url=settings.QDRANT_URL)


def get_async_client() -> AsyncQdrantClient:
    return AsyncQdrantClient(url=settings.QDRANT_URL)


def ensure_collection() -> None:
    """Idempotently creates the collection with payload indexes. Safe to call on every worker start."""
    client = get_sync_client()
    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(size=EMBEDDING_DIM, distance=models.Distance.COSINE),
        )
        client.create_payload_index(COLLECTION_NAME, "org_id", field_schema="keyword")
        client.create_payload_index(COLLECTION_NAME, "document_id", field_schema="keyword")
        client.create_payload_index(COLLECTION_NAME, "equipment_id", field_schema="keyword")


def upsert_chunks(
    document_id: str,
    org_id: str,
    equipment_id: str | None,
    filename: str,
    chunks: list[str],
    embeddings: list[list[float]],
) -> int:
    ensure_collection()
    client = get_sync_client()
    points = [
        models.PointStruct(
            id=str(uuid.uuid4()),
            vector=embedding,
            payload={
                "org_id": org_id,
                "document_id": document_id,
                "equipment_id": equipment_id,
                "filename": filename,
                "chunk_index": i,
                "text": chunk,
            },
        )
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings))
    ]
    if points:
        client.upsert(collection_name=COLLECTION_NAME, points=points)
    return len(points)


def delete_document_chunks(document_id: str) -> None:
    client = get_sync_client()
    if client.collection_exists(COLLECTION_NAME):
        client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[models.FieldCondition(key="document_id", match=models.MatchValue(value=document_id))]
                )
            ),
        )


async def search(
    org_id: str,
    query_embedding: list[float],
    equipment_id: str | None = None,
    limit: int = 5,
) -> list[dict]:
    client = get_async_client()
    if not await client.collection_exists(COLLECTION_NAME):
        return []

    must = [models.FieldCondition(key="org_id", match=models.MatchValue(value=org_id))]
    if equipment_id:
        must.append(models.FieldCondition(key="equipment_id", match=models.MatchValue(value=equipment_id)))

    results = await client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_embedding,
        query_filter=models.Filter(must=must),
        limit=limit,
    )
    return [
        {"text": p.payload["text"], "filename": p.payload["filename"], "score": p.score}
        for p in results.points
    ]
