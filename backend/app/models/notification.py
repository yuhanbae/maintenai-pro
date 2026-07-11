"""
NotificationPreference = one row per user, controlling which channels they
receive alerts on and the contact details for each. Kept separate from
`User` since it's operational config that changes independently of
identity, and so a future admin bulk-notification-settings UI can touch it
without brushing against auth code.
"""
import uuid

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin


class NotificationPreference(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "notification_preferences"

    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), unique=True, index=True)

    email_enabled: Mapped[bool] = mapped_column(Boolean, default=True)  # uses User.email

    whatsapp_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    whatsapp_number: Mapped[str | None] = mapped_column(String(30), nullable=True)  # E.164, e.g. +6281234567890

    telegram_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    telegram_chat_id: Mapped[str | None] = mapped_column(String(50), nullable=True)

    push_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    push_device_token: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Only alarms at/above this severity trigger a notification.
    min_severity: Mapped[str] = mapped_column(String(20), default="critical")
