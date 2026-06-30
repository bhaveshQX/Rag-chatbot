import uuid
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import AuditLog

class AuditService:
    @staticmethod
    async def log_action(
        db: AsyncSession,
        user_id: Optional[uuid.UUID],
        username: str,
        action: str,
        detail: Optional[str] = None
    ) -> AuditLog:
        """Logs a user activity to the audit_logs table."""
        log = AuditLog(
            user_id=user_id,
            username=username,
            action=action,
            detail=detail
        )
        db.add(log)
        await db.commit()
        await db.refresh(log)
        return log
