import uuid
from typing import List, Dict, Any, Tuple, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.models.document import Chunk, Document
from app.models.chat import Message, MessageReference
from app.services.embedding import get_embedding_service
from app.services.llm import get_llm_service, get_llm_service_by_config

class RAGService:
    @staticmethod
    async def retrieve_relevant_chunks(
        db: AsyncSession,
        query: str,
        department: Optional[str] = "Global",
        limit: int = 5
    ) -> List[Tuple[Chunk, float]]:
        """Embeds the query and performs a similarity search in pgvector."""
        embed_service = get_embedding_service()
        query_embedding = await embed_service.embed_query(query)
        
        # Calculate cosine distance using pgvector operator
        distance_expr = Chunk.embedding.cosine_distance(query_embedding)
        
        # Filter chunks by parent active documents only
        stmt = (
            select(Chunk, distance_expr.label("distance"))
            .join(Document, Chunk.document_id == Document.id)
            .options(joinedload(Chunk.section), joinedload(Chunk.document))
            .where(Document.parent_document_id == None)  # active documents only
        )
        
        if department and department != "Global":
            stmt = stmt.where(Document.department == department)
            
        stmt = stmt.order_by("distance").limit(limit)
        
        result = await db.execute(stmt)
        rows = result.all()
        
        # Convert distance to relevance score: similarity = 1.0 - distance
        return [(row[0], float(1.0 - row[1])) for row in rows]

    @classmethod
    async def answer_question(
        self,
        db: AsyncSession,
        conversation_id: uuid.UUID,
        query: str,
        department: Optional[str] = "Global",
        limit: int = 4
    ) -> Message:
        """Runs the complete RAG loop:
        1. Fetch conversation history.
        2. Retrieve matching chunks.
        3. Build system prompt context.
        4. Synthesize answer via LLM.
        5. Save user message, assistant message, and citations.
        """
        # Fetch conversation history (limit to last 8 messages for context window stability)
        history_stmt = (
            select(Message)
            .filter(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
        )
        history_result = await db.execute(history_stmt)
        messages_db = history_result.scalars().all()
        
        history_list = []
        for msg in messages_db:
            history_list.append({"role": msg.role, "content": msg.content})

        # Save user message
        user_message = Message(
            conversation_id=conversation_id,
            role="user",
            content=query
        )
        db.add(user_message)
        await db.flush()

        # Retrieve relevant chunks
        retrieved_items = await self.retrieve_relevant_chunks(db, query, department=department, limit=limit)
        
        # Construct the context block
        context_parts = []
        for idx, (chunk, score) in enumerate(retrieved_items):
            doc_name = chunk.document.filename
            sec_title = chunk.section.title if chunk.section else "General Content"
            
            context_parts.append(
                f"[Source ID: {chunk.id}]\n"
                f"Document: {doc_name}\n"
                f"Section: {sec_title}\n"
                f"Similarity Score: {score:.4f}\n"
                f"Content: {chunk.content}\n"
                f"---"
            )
            
        context_block = "\n\n".join(context_parts)

        # Build System Prompt
        system_prompt = (
            "You are a professional assistant operating under strict enterprise RAG guidelines.\n"
            "Your task is to answer the user's question accurately using only the provided document context. "
            "Follow these rules strictly:\n"
            "1. Answer based ONLY on the provided document contexts below. If the context does not contain the answer, "
            "explicitly state: \"No information found in the selected department documents.\"\n"
            "2. Do NOT extrapolate or use prior knowledge not found in the documents.\n"
            "3. Support every claim you make with a citation referencing its [Source ID: <uuid>]. "
            "Provide the source UUIDs inline at the end of the sentence or paragraph, e.g., 'The company reported a 10% growth [Source ID: d3b07384-d113-41c6-a51c-0c1f1074a3f4].'\n"
            "4. Keep the citations EXACTLY as [Source ID: <uuid>] and do not modify the formatting.\n\n"
            f"DOCUMENT CONTEXT:\n{context_block or 'No context available. No documents match the query.'}"
        )

        user_prompt = f"Question: {query}"

        # Fetch dynamic settings from database for LLM config
        from app.models.user import AISettings
        settings_stmt = select(AISettings).order_by(AISettings.id.asc()).limit(1)
        settings_res = await db.execute(settings_stmt)
        ai_settings = settings_res.scalar_one_or_none()

        if ai_settings:
            llm_service = get_llm_service_by_config(
                provider=ai_settings.provider,
                api_key=ai_settings.api_key,
                model=ai_settings.model
            )
        else:
            llm_service = get_llm_service()

        # Generate answer
        answer_text = await llm_service.generate_response(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            history=history_list[-8:] if history_list else None
        )

        # Save assistant response
        assistant_message = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=answer_text
        )
        db.add(assistant_message)
        await db.flush()

        # Save citations mapping
        for chunk, score in retrieved_items:
            citation = MessageReference(
                message_id=assistant_message.id,
                chunk_id=chunk.id,
                relevance_score=score
            )
            db.add(citation)
            
        await db.commit()
        
        # Reload assistant message with citations and chunk relations
        stmt = (
            select(Message)
            .options(
                joinedload(Message.citations)
                .joinedload(MessageReference.chunk)
                .joinedload(Chunk.section),
                joinedload(Message.citations)
                .joinedload(MessageReference.chunk)
                .joinedload(Chunk.document)
            )
            .filter(Message.id == assistant_message.id)
        )
        res = await db.execute(stmt)
        return res.unique().scalar_one()
