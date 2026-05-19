from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.utils.id_gen import generate_message_id


def new_message_doc(
    conversation_id: str,
    user_id: str,
    role: str,
    content: str,
    sources: Optional[List[Dict[str, Any]]] = None,
    suggestions: Optional[List[Dict[str, Any]]] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    return {
        "_id": generate_message_id(),
        "conversation_id": conversation_id,
        "user_id": user_id,
        "role": role,
        "content": content,
        "sources": sources,
        "suggestions": suggestions,
        "metadata": metadata,
        "created_at": datetime.now(timezone.utc),
    }
