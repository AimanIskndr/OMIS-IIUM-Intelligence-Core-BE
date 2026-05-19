from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.conversation import new_conversation_doc


class ConversationLimitReached(Exception):
    pass


async def create_conversation(
    db: AsyncIOMotorDatabase,
    user_id: str,
    title: Optional[str],
    max_per_user: int,
) -> Dict[str, Any]:
    col = db["conversations"]

    count = await col.count_documents({"user_id": user_id})
    if count >= max_per_user:
        raise ConversationLimitReached("Conversation limit reached")

    doc = new_conversation_doc(user_id, title or "New Chat")
    await col.insert_one(doc)
    return doc


async def list_conversations(
    db: AsyncIOMotorDatabase,
    user_id: str,
    page: int,
    limit: int,
) -> Tuple[List[Dict[str, Any]], int]:
    col = db["conversations"]
    query = {"user_id": user_id}

    total = await col.count_documents(query)

    skip = (page - 1) * limit
    cursor = col.find(query).sort("updated_at", -1).skip(skip).limit(limit)
    conversations = await cursor.to_list(length=limit)

    return conversations, total


async def get_conversation(
    db: AsyncIOMotorDatabase,
    conversation_id: str,
    user_id: str,
) -> Optional[Dict[str, Any]]:
    return await db["conversations"].find_one(
        {"_id": conversation_id, "user_id": user_id}
    )


async def update_conversation_title(
    db: AsyncIOMotorDatabase,
    conversation_id: str,
    user_id: str,
    title: str,
) -> Optional[Dict[str, Any]]:
    result = await db["conversations"].find_one_and_update(
        {"_id": conversation_id, "user_id": user_id},
        {"$set": {"title": title, "updated_at": datetime.now(timezone.utc)}},
        return_document=True,
    )
    return result


async def delete_conversation(
    db: AsyncIOMotorDatabase,
    conversation_id: str,
    user_id: str,
) -> bool:
    result = await db["conversations"].delete_one(
        {"_id": conversation_id, "user_id": user_id}
    )
    if result.deleted_count == 0:
        return False

    await db["messages"].delete_many(
        {"conversation_id": conversation_id, "user_id": user_id}
    )
    return True


async def increment_message_count(
    db: AsyncIOMotorDatabase,
    conversation_id: str,
    user_id: str,
) -> None:
    await db["conversations"].update_one(
        {"_id": conversation_id, "user_id": user_id},
        {
            "$inc": {"message_count": 1},
            "$set": {"updated_at": datetime.now(timezone.utc)},
        },
    )


async def set_title_if_first_message(
    db: AsyncIOMotorDatabase,
    conversation_id: str,
    user_id: str,
    title: str,
) -> None:
    await db["conversations"].update_one(
        {"_id": conversation_id, "user_id": user_id, "message_count": 1},
        {"$set": {"title": title[:50]}},
    )
