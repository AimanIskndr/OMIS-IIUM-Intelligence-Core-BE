from datetime import datetime, timezone
from typing import Any, Dict

from app.utils.id_gen import generate_conversation_id


def new_conversation_doc(user_id: str, title: str = "New Chat") -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    return {
        "_id": generate_conversation_id(),
        "user_id": user_id,
        "title": title,
        "message_count": 0,
        "created_at": now,
        "updated_at": now,
    }
