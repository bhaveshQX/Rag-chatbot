import uuid
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from sqlalchemy.orm import selectinload

from app.models.document import Document, Section, Chunk

class DocumentRepository:
    @staticmethod
    async def create(
        db: AsyncSession,
        filename: str,
        file_type: str,
        file_size: int,
        department: str = "Global",
        parent_folder_id: Optional[uuid.UUID] = None,
        uploaded_by: Optional[uuid.UUID] = None,
        version: int = 1,
        parent_id: Optional[uuid.UUID] = None
    ) -> Document:
        doc = Document(
            filename=filename,
            file_type=file_type,
            file_size=file_size,
            status="processing",
            department=department,
            parent_folder_id=parent_folder_id,
            uploaded_by=uploaded_by,
            version=version,
            parent_document_id=parent_id
        )
        db.add(doc)
        await db.commit()
        await db.refresh(doc)
        return doc

    @staticmethod
    async def get(db: AsyncSession, doc_id: uuid.UUID) -> Optional[Document]:
        stmt = (
            select(Document)
            .options(
                selectinload(Document.sections),
                selectinload(Document.chunks)
            )
            .filter(Document.id == doc_id)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def list_all(db: AsyncSession, department: Optional[str] = None) -> List[Document]:
        stmt = select(Document)
        if department:
            stmt = stmt.where(Document.department == department)
        stmt = stmt.order_by(Document.created_at.desc())
        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def update_status(db: AsyncSession, doc_id: uuid.UUID, status: str, metadata_info: Optional[dict] = None) -> Optional[Document]:
        doc = await DocumentRepository.get(db, doc_id)
        if doc:
            doc.status = status
            if metadata_info:
                # Merge existing metadata with new metadata
                current_meta = doc.metadata_info or {}
                doc.metadata_info = {**current_meta, **metadata_info}
            await db.commit()
            await db.refresh(doc)
        return doc

    @staticmethod
    async def save_sections_and_chunks(
        db: AsyncSession,
        sections: List[Section],
        chunks: List[Chunk]
    ) -> None:
        """Saves sections and chunks in batches, maintaining hierarchy keys."""
        # Add sections first so database generates their IDs if they are not pre-set
        for section in sections:
            db.add(section)
        # Flush to DB to ensure section.id exists before chunks reference them
        await db.flush()

        for chunk in chunks:
            db.add(chunk)
        await db.commit()

    @staticmethod
    async def delete(db: AsyncSession, doc_id: uuid.UUID) -> bool:
        stmt = delete(Document).where(Document.id == doc_id)
        result = await db.execute(stmt)
        await db.commit()
        return result.rowcount > 0
