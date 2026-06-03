# Import all models here so they register with DeclarativeBase (Base.metadata)
from app.core.database import Base
from app.models.document import Document, Section, Chunk
from app.models.chat import Conversation, Message, MessageReference

__all__ = ["Base", "Document", "Section", "Chunk", "Conversation", "Message", "MessageReference"]
