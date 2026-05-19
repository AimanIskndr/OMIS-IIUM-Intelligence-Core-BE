from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class CreateConversationRequest(BaseModel):
    title: Optional[str] = None


class UpdateConversationRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)


class SendMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)


class ConversationSummary(BaseModel):
    id: str
    title: str
    message_count: int
    created_at: datetime
    updated_at: datetime


class ConversationListResponse(BaseModel):
    conversations: List[ConversationSummary]
    total: int
    page: int
    limit: int


class SourceResponse(BaseModel):
    type: str
    name: str
    details: str


class SuggestionOptionResponse(BaseModel):
    kb_id: str
    display_question: str
    module: str


class SuggestionGroupResponse(BaseModel):
    module: str
    options: List[SuggestionOptionResponse]


class MessageResponse(BaseModel):
    id: str
    role: str
    content: str
    sources: Optional[List[SourceResponse]] = None
    suggestions: Optional[List[SuggestionGroupResponse]] = None
    metadata: Optional[Dict] = None
    created_at: datetime


class ConversationDetailResponse(BaseModel):
    id: str
    title: str
    messages: List[MessageResponse]
    created_at: datetime
    updated_at: datetime
