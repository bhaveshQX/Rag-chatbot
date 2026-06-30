import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.user import User
from app.schemas.chat import (
    ConversationResponse,
    ConversationDetailsResponse,
    ConversationCreate,
    MessageCreate,
    MessageResponse
)
from app.repositories.chat import ChatRepository
from app.services.rag import RAGService
from app.services.audit import AuditService
from app.services.exporter import ChatExporter

router = APIRouter(prefix="/conversations", tags=["conversations"])

@router.post("/", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    payload: ConversationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Creates a new conversation session."""
    return await ChatRepository.create_conversation(
        db,
        owner_id=current_user.id,
        title=payload.title or "New Conversation"
    )


@router.get("/", response_model=List[ConversationResponse])
async def list_conversations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Returns the current user's conversations, ordered by latest activity."""
    return await ChatRepository.list_conversations(db, owner_id=current_user.id)


@router.get("/{conversation_id}", response_model=ConversationDetailsResponse)
async def get_conversation_details(
    conversation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Fetches a conversation along with its full message history and references."""
    convo = await ChatRepository.get_conversation(db, conversation_id, owner_id=current_user.id)
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return convo


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Deletes a conversation history and cascading messages."""
    deleted = await ChatRepository.delete_conversation(db, conversation_id, owner_id=current_user.id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return None


@router.post("/{conversation_id}/messages", response_model=MessageResponse)
async def send_message(
    conversation_id: uuid.UUID,
    payload: MessageCreate,
    department: Optional[str] = Query(default="Global", description="Department context for scoped RAG retrieval"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Sends a user query and returns assistant answer using scoped vector retrieval context."""
    # Verify conversation exists
    convo = await ChatRepository.get_conversation(db, conversation_id, owner_id=current_user.id)
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found")

    effective_department = department
        
    try:
        # Perform RAG QA with department scoping
        assistant_message = await RAGService.answer_question(
            db=db,
            conversation_id=conversation_id,
            query=payload.content,
            department=effective_department
        )

        # Audit log
        await AuditService.log_action(
            db=db,
            user_id=current_user.id,
            username=current_user.username,
            action="RAG_QUERY",
            detail=f"Query in [{effective_department}]: {payload.content[:100]}"
        )

        return assistant_message
    except Exception as e:
        import traceback
        print(f"RAG QA synthesis failed: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Answer generation error: {str(e)}")


@router.get("/{conversation_id}/export")
async def export_conversation(
    conversation_id: uuid.UUID,
    format: str = Query(..., description="Export format: docx, pptx, or qualitrix"),
    department: str = Query("Global", description="Department name for branding/scoping context"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Exports chat conversation in DOCX format or HTML-based presentation/branded formats."""
    convo = await ChatRepository.get_conversation(db, conversation_id, owner_id=current_user.id)
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Serialize message history with citations
    chat_history = []
    for m in convo.messages:
        citations_list = []
        for ref in m.citations:
            doc_name = ref.chunk.document.filename if ref.chunk and ref.chunk.document else "Unknown Document"
            chunk_id = str(ref.chunk_id)
            citations_list.append({
                "document_name": doc_name,
                "chunk_id": chunk_id
            })
        chat_history.append({
            "role": m.role,
            "content": m.content,
            "citations": citations_list
        })

    fmt = format.lower()
    if fmt == "docx":
        docx_bytes = ChatExporter.generate_docx(chat_history, department)
        headers = {
            "Content-Disposition": f"attachment; filename=chat_{conversation_id}.docx"
        }
        return Response(
            content=docx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers=headers
        )
    elif fmt == "pptx":
        pptx_html = ChatExporter.generate_pptx(chat_history, department)
        return Response(content=pptx_html, media_type="text/html")
    elif fmt == "qualitrix":
        qualitrix_html = ChatExporter.generate_qualitrix_format(chat_history, department)
        return Response(content=qualitrix_html, media_type="text/html")
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid format. Supported options: docx, pptx, qualitrix"
        )
