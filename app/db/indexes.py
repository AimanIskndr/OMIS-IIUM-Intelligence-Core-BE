from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING


async def ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    conversations = db["conversations"]
    await conversations.create_index(
        [("user_id", ASCENDING), ("updated_at", DESCENDING)],
        name="user_conversations_sorted",
    )

    messages = db["messages"]
    await messages.create_index(
        [
            ("conversation_id", ASCENDING),
            ("user_id", ASCENDING),
            ("created_at", ASCENDING),
        ],
        name="conversation_messages_sorted",
    )
