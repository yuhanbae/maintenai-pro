"""
Document = any uploaded file (manual, PLC export, schematic image, etc).
Indexing into Qdrant happens asynchronously via a Celery task (Phase 2);
`index_status` tracks that pipeline.
"""
import enum
import uuid

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin


class DocumentType(str, enum.Enum):
    PDF = "pdf"
    DOCX = "docx"
    XLSX = "xlsx"
    CSV = "csv"
    IMAGE = "image"
    TIA_PORTAL = "tia_portal"
    ECOSTRUXURE = "ecostruxure"
    KINCO = "kinco"
    OTHER = "other"


class IndexStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    INDEXED = "indexed"
    FAILED = "failed"


class Document(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "documents"

    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id"), index=True)
    uploaded_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    equipment_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("equipment.id"), nullable=True)

    filename: Mapped[str] = mapped_column(String(500), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    doc_type: Mapped[DocumentType] = mapped_column()
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    index_status: Mapped[IndexStatus] = mapped_column(default=IndexStatus.PENDING)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
