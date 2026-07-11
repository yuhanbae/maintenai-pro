"""
Document upload/management routes. Upload saves the file to disk and
enqueues a Celery task (`index_document_task`) that extracts text, chunks
it, embeds it, and writes it into Qdrant — the request returns immediately
with `index_status: pending` rather than blocking on that pipeline.
"""
import os
import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models.document import Document, DocumentType
from app.models.user import User
from app.schemas.document import DocumentOut

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])

_EXTENSION_MAP: dict[str, DocumentType] = {
    ".pdf": DocumentType.PDF,
    ".docx": DocumentType.DOCX,
    ".xlsx": DocumentType.XLSX,
    ".csv": DocumentType.CSV,
    ".png": DocumentType.IMAGE,
    ".jpg": DocumentType.IMAGE,
    ".jpeg": DocumentType.IMAGE,
    ".ap16": DocumentType.TIA_PORTAL,  # Siemens TIA Portal archive
    ".zap16": DocumentType.TIA_PORTAL,
    ".xef": DocumentType.ECOSTRUXURE,  # Schneider EcoStruxure export
    ".kpj": DocumentType.KINCO,        # Kinco project export
}


@router.get("", response_model=list[DocumentOut])
async def list_documents(
    equipment_id: str | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Document).where(Document.org_id == current_user.org_id)
    if equipment_id:
        query = query.where(Document.equipment_id == equipment_id)
    result = await db.execute(query.order_by(Document.created_at.desc()))
    return result.scalars().all()


@router.post("", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile,
    equipment_id: str | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ext = os.path.splitext(file.filename or "")[1].lower()
    doc_type = _EXTENSION_MAP.get(ext)
    if doc_type is None:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Unsupported file type '{ext}'. Supported: {', '.join(_EXTENSION_MAP)}",
        )

    contents = await file.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > settings.MAX_UPLOAD_MB:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, f"File exceeds {settings.MAX_UPLOAD_MB}MB limit")

    org_dir = os.path.join(settings.UPLOAD_DIR, str(current_user.org_id))
    os.makedirs(org_dir, exist_ok=True)
    stored_filename = f"{uuid.uuid4()}{ext}"
    storage_path = os.path.join(org_dir, stored_filename)
    with open(storage_path, "wb") as f:
        f.write(contents)

    document = Document(
        org_id=current_user.org_id,
        uploaded_by=current_user.id,
        equipment_id=equipment_id,
        filename=file.filename,
        storage_path=storage_path,
        doc_type=doc_type,
        size_bytes=len(contents),
    )
    db.add(document)
    await db.commit()
    await db.refresh(document)

    # Deferred import avoids pulling Celery/Qdrant/embedding deps into every
    # request handler's import graph — only paid when a document is uploaded.
    from app.workers.tasks.document_tasks import index_document_task

    index_document_task.delay(str(document.id), storage_path)

    return document


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Document).where(Document.id == document_id))
    document = result.scalar_one_or_none()
    if not document or document.org_id != current_user.org_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")

    from app.services.vector_store import delete_document_chunks

    delete_document_chunks(str(document.id))
    if os.path.exists(document.storage_path):
        os.remove(document.storage_path)
    await db.delete(document)
    await db.commit()
