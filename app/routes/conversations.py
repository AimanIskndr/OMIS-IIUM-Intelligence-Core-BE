from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.auth.firebase import CurrentUser
from app.config import Settings
from app.dependencies import get_app_settings, get_authenticated_user, get_db
from app.models.api_schemas import (
    ConversationDetailResponse,
    ConversationListResponse,
    ConversationSummary,
    CreateConversationRequest,
    MessageResponse,
    UpdateConversationRequest,
)
from app.services import conversation_service, message_service
from app.services.conversation_service import ConversationLimitReached

router = APIRouter(prefix="/conversations", tags=["conversations"])


def _to_summary(doc: dict) -> ConversationSummary:
    return ConversationSummary(
        id=doc["_id"],
        title=doc["title"],
        message_count=doc["message_count"],
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


def _to_message_response(doc: dict) -> MessageResponse:
    return MessageResponse(
        id=doc["_id"],
        role=doc["role"],
        content=doc["content"],
        sources=doc.get("sources"),
        suggestions=doc.get("suggestions"),
        metadata=doc.get("metadata"),
        created_at=doc["created_at"],
    )


@router.post("", response_model=ConversationSummary, status_code=201)
async def create_conversation(
    body: CreateConversationRequest,
    user: CurrentUser = Depends(get_authenticated_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
):
    try:
        doc = await conversation_service.create_conversation(
            db, user.user_id, body.title, settings.max_conversations_per_user
        )
    except ConversationLimitReached:
        raise HTTPException(status_code=409, detail="Conversation limit reached")

    return _to_summary(doc)


@router.get("", response_model=ConversationListResponse)
async def list_conversations(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=50),
    user: CurrentUser = Depends(get_authenticated_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    conversations, total = await conversation_service.list_conversations(
        db, user.user_id, page, limit
    )
    return ConversationListResponse(
        conversations=[_to_summary(c) for c in conversations],
        total=total,
        page=page,
        limit=limit,
    )


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation(
    conversation_id: str,
    user: CurrentUser = Depends(get_authenticated_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    conv = await conversation_service.get_conversation(db, conversation_id, user.user_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    messages = await message_service.list_messages(db, conversation_id, user.user_id)

    return ConversationDetailResponse(
        id=conv["_id"],
        title=conv["title"],
        messages=[_to_message_response(m) for m in messages],
        created_at=conv["created_at"],
        updated_at=conv["updated_at"],
    )


@router.patch("/{conversation_id}", response_model=ConversationSummary)
async def update_conversation(
    conversation_id: str,
    body: UpdateConversationRequest,
    user: CurrentUser = Depends(get_authenticated_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    doc = await conversation_service.update_conversation_title(
        db, conversation_id, user.user_id, body.title
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return _to_summary(doc)


@router.delete("/{conversation_id}", status_code=204)
async def delete_conversation(
    conversation_id: str,
    user: CurrentUser = Depends(get_authenticated_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    deleted = await conversation_service.delete_conversation(
        db, conversation_id, user.user_id
    )
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
