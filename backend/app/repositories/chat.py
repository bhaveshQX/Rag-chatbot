import uuid
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from sqlalchemy.orm import joinedload

from app.models.chat import Conversation, Message, MessageReference
from app.models.document import Chunk

class ChatRepository:
    @staticmethod
    async def create_conversation(
        db: AsyncSession,
        owner_id: Optional[uuid.UUID] = None,
        title: str = "New Conversation"
    ) -> Conversation:
        convo = Conversation(title=title, owner_id=owner_id)
        db.add(convo)
        await db.commit()
        await db.refresh(convo)
        return convo

    @staticmethod
    async def get_conversation(
        db: AsyncSession,
        convo_id: uuid.UUID,
        owner_id: Optional[uuid.UUID] = None
    ) -> Optional[Conversation]:
        stmt = (
            select(Conversation)
            .options(
                joinedload(Conversation.messages)
                .joinedload(Message.citations)
                .joinedload(MessageReference.chunk)
                .joinedload(Chunk.document),
                joinedload(Conversation.messages)
                .joinedload(Message.citations)
                .joinedload(MessageReference.chunk)
                .joinedload(Chunk.section)
            )
            .filter(Conversation.id == convo_id)
        )
        if owner_id is not None:
            stmt = stmt.filter(Conversation.owner_id == owner_id)
        result = await db.execute(stmt)
        convo = result.unique().scalar_one_or_none()
        
        if convo:
            # Sort messages manually to make sure they are in chronological order
            convo.messages.sort(key=lambda m: m.created_at)
        return convo

    @staticmethod
    async def list_conversations(db: AsyncSession, owner_id: uuid.UUID) -> List[Conversation]:
        stmt = (
            select(Conversation)
            .where(Conversation.owner_id == owner_id)
            .order_by(Conversation.updated_at.desc())
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def delete_conversation(
        db: AsyncSession,
        convo_id: uuid.UUID,
        owner_id: Optional[uuid.UUID] = None
    ) -> bool:
        stmt = delete(Conversation).where(Conversation.id == convo_id)
        if owner_id is not None:
            stmt = stmt.where(Conversation.owner_id == owner_id)
        result = await db.execute(stmt)
        await db.commit()
        return result.rowcount > 0

    @staticmethod
    async def add_message(db: AsyncSession, convo_id: uuid.UUID, role: str, content: str) -> Message:
        msg = Message(
            conversation_id=convo_id,
            role=role,
            content=content
        )
        db.add(msg)
        await db.commit()
        await db.refresh(msg)
        return msg
