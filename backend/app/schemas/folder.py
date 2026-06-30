import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

class FolderBase(BaseModel):
    name: str
    parent_folder_id: Optional[uuid.UUID] = None
    department: str

class FolderCreate(FolderBase):
    pass

class FolderResponse(BaseModel):
    id: uuid.UUID
    name: str
    parent_folder_id: Optional[uuid.UUID]
    department: str
    owner_id: Optional[uuid.UUID]
    created_at: datetime

    class Config:
        from_attributes = True
