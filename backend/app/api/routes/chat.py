"""
AI Copilot chat routes. Persists conversation + message history and calls
the AI service (Claude) with conversation memory and, once Phase 2 lands,
RAG context pulled from the org's indexed documents.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.conversation import Conversation, Message, MessageRole
from app.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse, ConversationOut, MessageOut
from app.services.ai_service import get_ai_provider, retrieve_context

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])


@router.get("/conversations", response_model=list[ConversationOut])
async def list_conversations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Conversation)
        .where(Conversation.org_id == current_user.org_id, Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
    )
    return result.scalars().all()


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageOut])
async def get_messages(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conv = await _get_owned_conversation(conversation_id, current_user, db)
    result = await db.execute(
        select(Message).where(Message.conversation_id == conv.id).order_by(Message.created_at.asc())
    )
    return result.scalars().all()


@router.post("", response_model=ChatResponse)
async def send_message(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if payload.conversation_id:
        conversation = await _get_owned_conversation(str(payload.conversation_id), current_user, db)
    else:
        conversation = Conversation(
            org_id=current_user.org_id,
            user_id=current_user.id,
            equipment_id=payload.equipment_id,
            title=payload.message[:80],
        )
        db.add(conversation)
        await db.flush()

    # Persist the user's turn
    user_msg = Message(conversation_id=conversation.id, role=MessageRole.USER, content=payload.message)
    db.add(user_msg)
    await db.flush()

    # Rebuild conversation memory for the model
    history_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation.id, Message.id != user_msg.id)
        .order_by(Message.created_at.asc())
    )
    history = [
        {"role": "user" if m.role == MessageRole.USER else "assistant", "content": m.content}
        for m in history_result.scalars().all()
    ]

    context_chunks = await retrieve_context(
        org_id=str(current_user.org_id),
        query=payload.message,
        equipment_id=str(payload.equipment_id) if payload.equipment_id else None,
    )

    provider = get_ai_provider()
    try:
        reply_text = await provider.chat(
            message=payload.message,
            history=history,
            context_chunks=context_chunks,
            image_base64=payload.image_base64,
            image_media_type=payload.image_media_type,
            analysis_type=payload.analysis_type,
        )
    except Exception as exc:  # AI provider errors shouldn't 500 opaquely
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"AI provider error: {exc}") from exc

    assistant_msg = Message(conversation_id=conversation.id, role=MessageRole.ASSISTANT, content=reply_text)
    db.add(assistant_msg)
    await db.commit()
    await db.refresh(assistant_msg)

    return ChatResponse(conversation_id=conversation.id, message=assistant_msg)


async def _get_owned_conversation(conversation_id: str, current_user: User, db: AsyncSession) -> Conversation:
    result = await db.execute(select(Conversation).where(Conversation.id == conversation_id))
    conv = result.scalar_one_or_none()
    if not conv or conv.org_id != current_user.org_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found")
    return conv
