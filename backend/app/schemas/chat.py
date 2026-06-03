from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import List, Optional
from app.schemas.document import ChunkResponse

# Message Reference (Citations)
class MessageReferenceResponse(BaseModel):
    id: UUID
    message_id: UUID
    chunk_id: UUID
    relevance_score: float
    created_at: datetime
    chunk: Optional[ChunkResponse] = None

    model_config = ConfigDict(from_attributes=True)


# Message
class MessageCreate(BaseModel):
    content: str


class MessageResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    role: str
    content: str
    created_at: datetime
    citations: List[MessageReferenceResponse] = []

    model_config = ConfigDict(from_attributes=True)


# Conversation
class ConversationBase(BaseModel):
    title: str


class ConversationCreate(BaseModel):
    title: Optional[str] = "New Conversation"


class ConversationResponse(BaseModel):
    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConversationDetailsResponse(ConversationResponse):
    messages: List[MessageResponse] = []

    model_config = ConfigDict(from_attributes=True)
