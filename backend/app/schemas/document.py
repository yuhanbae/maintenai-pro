import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.document import DocumentType, IndexStatus


class DocumentOut(BaseModel):
    id: uuid.UUID
    filename: str
    doc_type: DocumentType
    equipment_id: uuid.UUID | None
    size_bytes: int
    index_status: IndexStatus
    chunk_count: int
    created_at: datetime

    model_config = {"from_attributes": True}
