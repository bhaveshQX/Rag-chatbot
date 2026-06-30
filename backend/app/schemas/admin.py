import uuid
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, EmailStr, Field

class UserCreateAdmin(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)
    role: str = Field("user", pattern="^(admin|editor|user)$")
    department: str = Field(..., min_length=1)

class UserUpdateAdmin(BaseModel):
    email: Optional[EmailStr] = None
    username: Optional[str] = None
    password: Optional[str] = None
    role: Optional[str] = None
    department: Optional[str] = None

class AISettingsBase(BaseModel):
    provider: str = Field("groq", pattern="^(groq|openai|anthropic|gemini)$")
    api_key: Optional[str] = None
    model: Optional[str] = None

class AISettingsResponse(AISettingsBase):
    id: int
    updated_at: datetime

    class Config:
        from_attributes = True

class AuditLogResponse(BaseModel):
    id: uuid.UUID
    user_id: Optional[uuid.UUID] = None
    username: str
    action: str
    detail: Optional[str] = None
    timestamp: datetime

    class Config:
        from_attributes = True

class AnalyticsResponse(BaseModel):
    totalDocuments: int
    totalUsers: int
    totalQueries: int
    totalLogins: int
    sizeByDept: Dict[str, int]
    docCountByDept: Dict[str, int]
    fileTypeDistribution: Dict[str, int]
