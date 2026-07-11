"""
Document indexing pipeline, run as a Celery task so uploads return
immediately and heavy extraction/embedding work happens off the request
path. The task is synchronous (Celery's default execution model) but
reuses the app's async DB session via `asyncio.run` for consistency with
the rest of the codebase.
"""
import asyncio
import uuid

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.document import Document, IndexStatus
from app.services.document_service import chunk_text, extract_text
from app.services.embedding_service import get_embedding_provider
from app.services.vector_store import upsert_chunks
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.tasks.index_document", bind=True, max_retries=2)
def index_document_task(self, document_id: str, file_path: str) -> dict:
    try:
        return asyncio.run(_index_document(document_id, file_path))
    except Exception as exc:
        asyncio.run(_mark_failed(document_id))
        raise self.retry(exc=exc, countdown=30) from exc


async def _index_document(document_id: str, file_path: str) -> dict:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Document).where(Document.id == uuid.UUID(document_id)))
        document = result.scalar_one_or_none()
        if not document:
            return {"status": "not_found"}

        document.index_status = IndexStatus.PROCESSING
        await db.commit()

        with open(file_path, "rb") as f:
            file_bytes = f.read()

        text = extract_text(file_bytes, document.doc_type)
        chunks = chunk_text(text)

        embedder = get_embedding_provider()
        embeddings = await embedder.embed_documents(chunks)

        chunk_count = upsert_chunks(
            document_id=str(document.id),
            org_id=str(document.org_id),
            equipment_id=str(document.equipment_id) if document.equipment_id else None,
            filename=document.filename,
            chunks=chunks,
            embeddings=embeddings,
        )

        document.index_status = IndexStatus.INDEXED
        document.chunk_count = chunk_count
        await db.commit()

        return {"status": "indexed", "chunks": chunk_count}


async def _mark_failed(document_id: str) -> None:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Document).where(Document.id == uuid.UUID(document_id)))
        document = result.scalar_one_or_none()
        if document:
            document.index_status = IndexStatus.FAILED
            await db.commit()
