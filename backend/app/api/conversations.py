import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.chat import (
    ConversationResponse,
    ConversationDetailsResponse,
    ConversationCreate,
    MessageCreate,
    MessageResponse
)
from app.repositories.chat import ChatRepository
from app.services.rag import RAGService

router = APIRouter(prefix="/conversations", tags=["conversations"])

@router.post("/", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    payload: ConversationCreate,
    db: AsyncSession = Depends(get_db)
):
    """Creates a new conversation session."""
    return await ChatRepository.create_conversation(db, title=payload.title or "New Conversation")


@router.get("/", response_model=List[ConversationResponse])
async def list_conversations(db: AsyncSession = Depends(get_db)):
    """Returns a list of all conversations, ordered by latest activity."""
    return await ChatRepository.list_conversations(db)


@router.get("/{conversation_id}", response_model=ConversationDetailsResponse)
async def get_conversation_details(conversation_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Fetches a conversation along with its full message history and references."""
    convo = await ChatRepository.get_conversation(db, conversation_id)
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return convo


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(conversation_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Deletes a conversation history and cascading messages."""
    deleted = await ChatRepository.delete_conversation(db, conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return None


@router.post("/{conversation_id}/messages", response_model=MessageResponse)
async def send_message(
    conversation_id: uuid.UUID,
    payload: MessageCreate,
    db: AsyncSession = Depends(get_db)
):
    """Sends a user query and returns assistant answer using vector retrieval context."""
    # Verify conversation exists
    convo = await ChatRepository.get_conversation(db, conversation_id)
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found")
        
    try:
        # Perform RAG QA
        assistant_message = await RAGService.answer_question(
            db=db,
            conversation_id=conversation_id,
            query=payload.content
        )
        return assistant_message
    except Exception as e:
        import traceback
        print(f"RAG QA synthesis failed: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Answer generation error: {str(e)}")
