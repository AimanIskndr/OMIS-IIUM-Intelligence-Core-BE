import uuid


def generate_conversation_id() -> str:
    return f"conv_{uuid.uuid4()}"


def generate_message_id() -> str:
    return f"msg_{uuid.uuid4()}"
