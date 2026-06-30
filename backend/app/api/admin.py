import uuid
from typing import List, Dict
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete

from app.core.database import get_db
from app.api.auth import get_current_user, RoleRequired, check_modify_access
from app.core.security import get_password_hash
from app.models.user import User, AuditLog, AISettings
from app.models.document import Document
from app.schemas.auth import UserResponse
from app.schemas.admin import (
    UserCreateAdmin,
    UserUpdateAdmin,
    AISettingsBase,
    AISettingsResponse,
    AuditLogResponse,
    AnalyticsResponse
)
from app.services.audit import AuditService

router = APIRouter(prefix="/admin", tags=["admin"])

# Helper: Middleware check to allow admin or editor with restrictions
async def get_admin_or_editor(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role not in {"admin", "editor"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access Denied: Administrative or Editor privileges required."
        )
    return current_user


# --- USER MANAGEMENT ---

@router.get("/users", response_model=List[UserResponse])
async def list_users(
    current_user: User = Depends(get_admin_or_editor),
    db: AsyncSession = Depends(get_db)
):
    """Lists users. Admin sees all; editor sees only their own department (excluding admins)."""
    stmt = select(User)
    if current_user.role == "editor":
        stmt = stmt.where(User.department == current_user.department, User.role != "admin")
    
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreateAdmin,
    current_user: User = Depends(get_admin_or_editor),
    db: AsyncSession = Depends(get_db)
):
    """Creates a new user. Editors can only create users in their own department (no admin roles)."""
    if current_user.role == "editor":
        if payload.department != current_user.department:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Editors can only create users in their own department."
            )
        if payload.role == "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Editors cannot create Admin accounts."
            )

    # Check unique constraints
    check_stmt = select(User).where(
        (User.email == payload.email) | (User.username == payload.username)
    )
    check_res = await db.execute(check_stmt)
    if check_res.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email or username already exists."
        )

    new_user = User(
        email=payload.email,
        username=payload.username,
        hashed_password=get_password_hash(payload.password),
        role=payload.role,
        department=payload.department
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        username=current_user.username,
        action="CREATE_USER",
        detail=f"Created user account: {payload.email} with role {payload.role} and department {payload.department}"
    )

    return new_user


@router.put("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: uuid.UUID,
    payload: UserUpdateAdmin,
    current_user: User = Depends(get_admin_or_editor),
    db: AsyncSession = Depends(get_db)
):
    """Updates a user account. Editors are restricted to users in their own department (no self promotion to admin)."""
    stmt = select(User).where(User.id == user_id)
    res = await db.execute(stmt)
    target_user = res.scalar_one_or_none()
    
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found.")

    if current_user.role == "editor":
        if target_user.department != current_user.department:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Editors can only modify users in their own department."
            )
        if payload.role == "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Editors cannot assign the Admin role."
            )
        if payload.department and payload.department != current_user.department:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Editors cannot change the department to another one."
            )

    if payload.email:
        target_user.email = payload.email
    if payload.username:
        target_user.username = payload.username
    if payload.password:
        target_user.hashed_password = get_password_hash(payload.password)
    if payload.role:
        target_user.role = payload.role
    if payload.department:
        target_user.department = payload.department

    await db.commit()
    await db.refresh(target_user)

    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        username=current_user.username,
        action="UPDATE_USER",
        detail=f"Updated user account details for {target_user.email}"
    )

    return target_user


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: uuid.UUID,
    current_user: User = Depends(get_admin_or_editor),
    db: AsyncSession = Depends(get_db)
):
    """Deletes a user account. Editors are restricted to their department users (no self-deletion)."""
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Self-deletion is prohibited."
        )

    stmt = select(User).where(User.id == user_id)
    res = await db.execute(stmt)
    target_user = res.scalar_one_or_none()
    
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found.")

    if current_user.role == "editor" and target_user.department != current_user.department:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Editors can only delete users in their own department."
        )

    await db.delete(target_user)
    await db.commit()

    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        username=current_user.username,
        action="DELETE_USER",
        detail=f"Deleted user account: {target_user.email}"
    )

    return None


# --- AUDIT LOGS (Admin only) ---

@router.get("/audit-logs", response_model=List[AuditLogResponse])
async def list_audit_logs(
    current_user: User = Depends(RoleRequired(["admin"])),
    db: AsyncSession = Depends(get_db)
):
    """Lists audit logs. Limited to administrators."""
    stmt = select(AuditLog).order_by(AuditLog.timestamp.desc()).limit(1000)
    res = await db.execute(stmt)
    return list(res.scalars().all())


# --- AI CONFIGURATION SETTINGS (Admin only) ---

@router.get("/settings", response_model=AISettingsResponse)
async def get_settings(
    current_user: User = Depends(RoleRequired(["admin"])),
    db: AsyncSession = Depends(get_db)
):
    """Gets current AI configuration settings."""
    stmt = select(AISettings).order_by(AISettings.id.asc()).limit(1)
    res = await db.execute(stmt)
    settings = res.scalar_one_or_none()
    if not settings:
        # Create default row if none exists
        settings = AISettings(provider="groq", model="llama-3.3-70b-versatile")
        db.add(settings)
        await db.commit()
        await db.refresh(settings)
    return settings


@router.post("/settings", response_model=AISettingsResponse)
async def save_settings(
    payload: AISettingsBase,
    current_user: User = Depends(RoleRequired(["admin"])),
    db: AsyncSession = Depends(get_db)
):
    """Updates AI configuration settings."""
    stmt = select(AISettings).order_by(AISettings.id.asc()).limit(1)
    res = await db.execute(stmt)
    settings = res.scalar_one_or_none()
    
    if not settings:
        settings = AISettings()
        db.add(settings)
    
    settings.provider = payload.provider
    settings.api_key = payload.api_key
    settings.model = payload.model
    await db.commit()
    await db.refresh(settings)

    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        username=current_user.username,
        action="SAVE_AI_SETTINGS",
        detail=f"Updated AI Config provider to: {payload.provider} (Model: {payload.model})"
    )

    return settings


# --- DASHBOARD ANALYTICS (Admin only) ---

@router.get("/analytics", response_model=AnalyticsResponse)
async def get_analytics(
    current_user: User = Depends(RoleRequired(["admin"])),
    db: AsyncSession = Depends(get_db)
):
    """Generates counts, sizes, and file type distributions for the Admin Dashboard."""
    # Active documents
    doc_stmt = select(Document).where(Document.parent_document_id == None)
    doc_res = await db.execute(doc_stmt)
    documents = doc_res.scalars().all()

    # Total users count
    user_count_stmt = select(func.count(User.id))
    user_count_res = await db.execute(user_count_stmt)
    total_users = user_count_res.scalar() or 0

    # Total queries and logins from Audit Log
    queries_count_stmt = select(func.count(AuditLog.id)).where(AuditLog.action == "RAG_QUERY")
    queries_count_res = await db.execute(queries_count_stmt)
    total_queries = queries_count_res.scalar() or 0

    logins_count_stmt = select(func.count(AuditLog.id)).where(AuditLog.action == "USER_LOGIN")
    logins_count_res = await db.execute(logins_count_stmt)
    total_logins = logins_count_res.scalar() or 0

    # Process documents for sizes and distributions
    size_by_dept = {}
    doc_count_by_dept = {}
    file_type_distribution = {}

    for doc in documents:
        dept = doc.department or "Global"
        size_by_dept[dept] = size_by_dept.get(dept, 0) + (doc.file_size or 0)
        doc_count_by_dept[dept] = doc_count_by_dept.get(dept, 0) + 1

        ext = f".{doc.file_type.lower()}" if doc.file_type else ".unknown"
        file_type_distribution[ext] = file_type_distribution.get(ext, 0) + 1

    return {
        "totalDocuments": len(documents),
        "totalUsers": total_users,
        "totalQueries": total_queries,
        "totalLogins": total_logins,
        "sizeByDept": size_by_dept,
        "docCountByDept": doc_count_by_dept,
        "fileTypeDistribution": file_type_distribution
    }
