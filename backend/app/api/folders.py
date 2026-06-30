import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.core.database import get_db
from app.api.auth import get_current_user, RoleRequired, check_modify_access
from app.models.user import User, Folder
from app.models.document import Document
from app.schemas.folder import FolderCreate, FolderResponse
from app.services.audit import AuditService

router = APIRouter(prefix="/folders", tags=["folders"])

# Enforce login for all endpoints in this router
@router.get("/", response_model=List[FolderResponse])
async def list_folders(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Lists all folders. Non-admins are restricted to folders of their own department."""
    stmt = select(Folder)
    if current_user.role != "admin":
        stmt = stmt.where(Folder.department == current_user.department)
    
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.post("/", response_model=FolderResponse, status_code=status.HTTP_201_CREATED)
async def create_folder(
    payload: FolderCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Creates a new folder. Users can only create folders in their own department (unless Admin)."""
    if not check_modify_access(current_user, payload.department):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access Denied: You do not have permission to modify the {payload.department} repository."
        )

    # If parent_folder_id is provided, verify it exists and is in the same department
    if payload.parent_folder_id:
        parent_stmt = select(Folder).where(Folder.id == payload.parent_folder_id)
        parent_result = await db.execute(parent_stmt)
        parent = parent_result.scalar_one_or_none()
        if not parent:
            raise HTTPException(status_code=404, detail="Parent folder not found.")
        if parent.department != payload.department:
            raise HTTPException(status_code=400, detail="Parent folder must belong to the same department.")

    new_folder = Folder(
        name=payload.name,
        parent_folder_id=payload.parent_folder_id,
        department=payload.department,
        owner_id=current_user.id
    )
    db.add(new_folder)
    await db.commit()
    await db.refresh(new_folder)

    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        username=current_user.username,
        action="CREATE_FOLDER",
        detail=f"Created folder [{payload.name}] in department [{payload.department}]"
    )

    return new_folder


@router.put("/{folder_id}", response_model=FolderResponse)
async def rename_folder(
    folder_id: uuid.UUID,
    name: str,  # simple query param or body
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Renames an existing folder."""
    stmt = select(Folder).where(Folder.id == folder_id)
    result = await db.execute(stmt)
    folder = result.scalar_one_or_none()
    
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found.")
    
    if not check_modify_access(current_user, folder.department):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access Denied: You do not have permission to modify the {folder.department} repository."
        )

    old_name = folder.name
    folder.name = name
    await db.commit()
    await db.refresh(folder)

    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        username=current_user.username,
        action="RENAME_FOLDER",
        detail=f"Renamed folder from [{old_name}] to [{name}] in department [{folder.department}]"
    )

    return folder


@router.delete("/{folder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_folder(
    folder_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Deletes a folder and all nested folders and documents recursively."""
    stmt = select(Folder).where(Folder.id == folder_id)
    result = await db.execute(stmt)
    folder = result.scalar_one_or_none()
    
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found.")
    
    if not check_modify_access(current_user, folder.department):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access Denied: You do not have permission to modify the {folder.department} repository."
        )

    # Recursive collection of child folder IDs
    folder_ids_to_delete = [folder_id]
    
    async def collect_children(parent_id: uuid.UUID):
        child_stmt = select(Folder).where(Folder.parent_folder_id == parent_id)
        child_result = await db.execute(child_stmt)
        children = child_result.scalars().all()
        for child in children:
            folder_ids_to_delete.append(child.id)
            await collect_children(child.id)

    await collect_children(folder_id)

    # In PostgreSQL, cascaded deletions from foreign keys on folders/documents are handled,
    # but let's delete them cleanly.
    # 1. Delete documents belonging to these folders (cascades chunks and sections)
    doc_delete_stmt = delete(Document).where(Document.parent_folder_id.in_(folder_ids_to_delete))
    await db.execute(doc_delete_stmt)

    # 2. Delete folders themselves (parent-child self FK delete will handle children, but we delete all explicitly to be safe)
    folder_delete_stmt = delete(Folder).where(Folder.id.in_(folder_ids_to_delete))
    await db.execute(folder_delete_stmt)
    
    await db.commit()

    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        username=current_user.username,
        action="DELETE_FOLDER",
        detail=f"Deleted folder [{folder.name}] and all nested contents in department [{folder.department}]"
    )

    return None
