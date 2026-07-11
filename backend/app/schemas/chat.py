import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.conversation import MessageRole


class ChatRequest(BaseModel):
    conversation_id: uuid.UUID | None = None
    message: str
    equipment_id: uuid.UUID | None = None
    # Optional base64 image (HMI screenshot / schematic) for vision analysis
    image_base64: str | None = None
    image_media_type: str | None = None  # e.g. "image/png"
    # One of "ladder_logic" | "schematic" | "hmi_screenshot" — selects a
    # specialized system-prompt add-on for vision requests (see
    # ANALYSIS_TYPE_PROMPTS in ai_service.py). Optional; plain chat omits it.
    analysis_type: str | None = None


class MessageOut(BaseModel):
    id: uuid.UUID
    role: MessageRole
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatResponse(BaseModel):
    conversation_id: uuid.UUID
    message: MessageOut


class ConversationOut(BaseModel):
    id: uuid.UUID
    title: str
    equipment_id: uuid.UUID | None
    updated_at: datetime

    model_config = {"from_attributes": True}
