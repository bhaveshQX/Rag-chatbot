import uuid
from datetime import datetime
from typing import List, Optional
from sqlalchemy import String, Integer, ForeignKey, DateTime, func, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pgvector.sqlalchemy import Vector

from app.core.database import Base
from app.core.config import settings

class Document(Base):
    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str] = mapped_column(String(50), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="processing")  # processing, completed, failed
    version: Mapped[int] = mapped_column(Integer, default=1)
    parent_document_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("documents.id", ondelete="SET NULL"), nullable=True
    )
    metadata_info: Mapped[dict] = mapped_column(JSON, default=dict, name="metadata")
    department: Mapped[str] = mapped_column(String(100), default="Global")
    parent_folder_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("folders.id", ondelete="SET NULL"), nullable=True
    )
    uploaded_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    parent_document: Mapped[Optional["Document"]] = relationship(
        "Document", remote_side=[id], back_populates="versions"
    )
    versions: Mapped[List["Document"]] = relationship(
        "Document", back_populates="parent_document"
    )
    folder: Mapped[Optional["Folder"]] = relationship(
        "Folder", back_populates="documents"
    )
    uploader: Mapped[Optional["User"]] = relationship(
        "User", back_populates="documents", foreign_keys=[uploaded_by]
    )
    sections: Mapped[List["Section"]] = relationship(
        "Section", back_populates="document", cascade="all, delete-orphan", passive_deletes=True
    )
    chunks: Mapped[List["Chunk"]] = relationship(
        "Chunk", back_populates="document", cascade="all, delete-orphan", passive_deletes=True
    )


class Section(Base):
    __tablename__ = "sections"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    document_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    parent_section_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("sections.id", ondelete="CASCADE"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    level: Mapped[int] = mapped_column(Integer, default=1)  # h1=1, h2=2, etc.
    position: Mapped[int] = mapped_column(Integer, default=0)
    metadata_info: Mapped[dict] = mapped_column(JSON, default=dict, name="metadata")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    document: Mapped["Document"] = relationship("Document", back_populates="sections")
    parent_section: Mapped[Optional["Section"]] = relationship(
        "Section", remote_side=[id], back_populates="subsections"
    )
    subsections: Mapped[List["Section"]] = relationship(
        "Section", back_populates="parent_section"
    )
    chunks: Mapped[List["Chunk"]] = relationship(
        "Chunk", back_populates="section", cascade="all, delete-orphan", passive_deletes=True
    )


class Chunk(Base):
    __tablename__ = "chunks"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    document_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    section_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("sections.id", ondelete="CASCADE"), nullable=True
    )
    content: Mapped[str] = mapped_column(nullable=False)
    embedding: Mapped[Vector] = mapped_column(Vector(settings.embedding_dimension), nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)  # Chunk index in document
    metadata_info: Mapped[dict] = mapped_column(JSON, default=dict, name="metadata")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    document: Mapped["Document"] = relationship("Document", back_populates="chunks")
    section: Mapped[Optional["Section"]] = relationship("Section", back_populates="chunks")
    citations: Mapped[List["MessageReference"]] = relationship(
        "MessageReference", back_populates="chunk", cascade="all, delete-orphan"
    )
