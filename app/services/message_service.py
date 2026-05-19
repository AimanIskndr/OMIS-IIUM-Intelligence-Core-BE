from typing import Any, Dict, List, Optional

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.message import new_message_doc


async def save_user_message(
    db: AsyncIOMotorDatabase,
    conversation_id: str,
    user_id: str,
    content: str,
) -> Dict[str, Any]:
    doc = new_message_doc(
        conversation_id=conversation_id,
        user_id=user_id,
        role="user",
        content=content,
    )
    await db["messages"].insert_one(doc)
    return doc


async def save_assistant_message(
    db: AsyncIOMotorDatabase,
    conversation_id: str,
    user_id: str,
    content: str,
    sources: Optional[List[Dict[str, Any]]] = None,
    suggestions: Optional[List[Dict[str, Any]]] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    doc = new_message_doc(
        conversation_id=conversation_id,
        user_id=user_id,
        role="assistant",
        content=content,
        sources=sources,
        suggestions=suggestions,
        metadata=metadata,
    )
    await db["messages"].insert_one(doc)
    return doc


async def list_messages(
    db: AsyncIOMotorDatabase,
    conversation_id: str,
    user_id: str,
) -> List[Dict[str, Any]]:
    cursor = db["messages"].find(
        {"conversation_id": conversation_id, "user_id": user_id}
    ).sort("created_at", 1)
    return await cursor.to_list(length=None)


async def get_recent_messages(
    db: AsyncIOMotorDatabase,
    conversation_id: str,
    user_id: str,
    limit: int,
) -> List[Dict[str, Any]]:
    cursor = (
        db["messages"]
        .find({"conversation_id": conversation_id, "user_id": user_id})
        .sort("created_at", -1)
        .limit(limit)
    )
    messages = await cursor.to_list(length=limit)
    messages.reverse()
    return messages
