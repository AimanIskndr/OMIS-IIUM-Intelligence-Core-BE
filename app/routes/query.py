import json
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.auth.firebase import CurrentUser
from app.config import Settings
from app.dependencies import get_app_settings, get_authenticated_user, get_db
from app.models.api_schemas import SendMessageRequest
from app.services import conversation_service, message_service
from app.services.agent_proxy import stream_agent_query

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/conversations", tags=["query"])


@router.post("/{conversation_id}/query")
async def send_query(
    conversation_id: str,
    body: SendMessageRequest,
    user: CurrentUser = Depends(get_authenticated_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
):
    conv = await conversation_service.get_conversation(db, conversation_id, user.user_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    if len(body.message) > settings.max_message_length:
        raise HTTPException(status_code=400, detail="Message too long")

    await message_service.save_user_message(db, conversation_id, user.user_id, body.message)
    await conversation_service.increment_message_count(db, conversation_id, user.user_id)
    await conversation_service.set_title_if_first_message(
        db, conversation_id, user.user_id, body.message
    )

    recent = await message_service.get_recent_messages(
        db, conversation_id, user.user_id, settings.conversation_history_window
    )
    agent_messages = [{"role": m["role"], "content": m["content"]} for m in recent]

    async def event_generator():
        async for event in stream_agent_query(
            messages=agent_messages,
            base_url=settings.agent_base_url,
            endpoint=settings.agent_query_endpoint,
            timeout=settings.agent_query_timeout,
        ):
            event_name = event["event"]
            data = event["data"]

            if event_name == "result":
                try:
                    assistant_msg = await message_service.save_assistant_message(
                        db,
                        conversation_id,
                        user.user_id,
                        content=data.get("response") or "",
                        sources=data.get("sources"),
                        suggestions=data.get("suggestions"),
                        metadata={"intent": data.get("intent")},
                    )
                    await conversation_service.increment_message_count(
                        db, conversation_id, user.user_id
                    )

                    enriched = {
                        "type": "result",
                        "message_id": assistant_msg["_id"],
                        "response": data.get("response"),
                        "sources": data.get("sources"),
                        "suggestions": data.get("suggestions"),
                    }
                    yield f"event: result\ndata: {json.dumps(enriched, default=str)}\n\n"
                except Exception:
                    logger.exception("Failed to save assistant message")
                    error_payload = {"type": "error", "message": "Failed to save response"}
                    yield f"event: error\ndata: {json.dumps(error_payload)}\n\n"

            elif event_name == "done":
                yield f"event: done\ndata: {json.dumps({'type': 'done'})}\n\n"

            elif event_name == "error":
                yield f"event: error\ndata: {json.dumps(data, default=str)}\n\n"

            else:
                yield f"event: {event_name}\ndata: {json.dumps(data, default=str)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
