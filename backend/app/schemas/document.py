from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import List, Optional, Dict, Any

# Section Schemas
class SectionBase(BaseModel):
    title: str
    level: int
    position: int
    metadata_info: Dict[str, Any]

class SectionResponse(SectionBase):
    id: UUID
    document_id: UUID
    parent_section_id: Optional[UUID] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Document Schemas
class DocumentBase(BaseModel):
    filename: str
    file_type: str
    file_size: int

class DocumentResponse(DocumentBase):
    id: UUID
    status: str
    version: int
    parent_document_id: Optional[UUID] = None
    department: str
    parent_folder_id: Optional[UUID] = None
    uploaded_by: Optional[UUID] = None
    metadata_info: Dict[str, Any]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Chunk Schemas
class ChunkResponse(BaseModel):
    id: UUID
    document_id: UUID
    section_id: Optional[UUID] = None
    content: str
    token_count: int
    position: int
    metadata_info: Dict[str, Any]
    created_at: datetime
    document: Optional[DocumentResponse] = None
    section: Optional[SectionResponse] = None
    
    # Exclude raw embedding vectors from API responses to minimize bandwidth
    model_config = ConfigDict(from_attributes=True)


# Detail responses representing structured outlines
class DocumentDetailsResponse(DocumentResponse):
    sections: List[SectionResponse] = []
    chunks: List[ChunkResponse] = []

    model_config = ConfigDict(from_attributes=True)

