import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, BackgroundTasks, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.core.database import get_db, AsyncSessionLocal
from app.api.auth import get_current_user, RoleRequired, check_modify_access
from app.models.user import User, Folder
from app.models.document import Document
from app.schemas.document import DocumentResponse, DocumentDetailsResponse
from app.repositories.document import DocumentRepository
from app.services.document_processing import DocumentProcessingService
from app.services.audit import AuditService

router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt", "md", "markdown"}

def validate_file_extension(filename: str) -> str:
    ext = filename.split(".")[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '.{ext}'. Supported: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    return ext


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    parent_folder_id: Optional[uuid.UUID] = Form(None),
    department: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Uploads a document. Handles role validation, department scoping, and automatic versioning."""
    if current_user.role not in {"admin", "editor"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access Denied: Only Admins or Editors can upload documents."
        )

    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename cannot be empty")
        
    validate_file_extension(file.filename)

    # Determine department
    target_dept = department
    if current_user.role != "admin" or not target_dept:
        target_dept = current_user.department

    if not check_modify_access(current_user, target_dept):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access Denied: You do not have permission to upload to the {target_dept} repository."
        )

    # Verify folder is in same department
    if parent_folder_id:
        f_stmt = select(Folder).where(Folder.id == parent_folder_id)
        f_res = await db.execute(f_stmt)
        folder = f_res.scalar_one_or_none()
        if not folder:
            raise HTTPException(status_code=404, detail="Selected folder not found.")
        if folder.department != target_dept:
            raise HTTPException(status_code=400, detail="Target folder must belong to the same department.")

    content = await file.read()
    file_size = len(content)

    # Versioning check: Does active document with same filename, department, and folder already exist?
    existing_stmt = select(Document).where(
        Document.filename == file.filename,
        Document.department == target_dept,
        Document.parent_folder_id == parent_folder_id,
        Document.parent_document_id == None
    )
    existing_res = await db.execute(existing_stmt)
    existing_doc = existing_res.scalar_one_or_none()

    if existing_doc:
        # 1. Create a historical version of the existing doc
        history_doc = Document(
            filename=existing_doc.filename,
            file_type=existing_doc.file_type,
            file_size=existing_doc.file_size,
            status="completed",
            version=existing_doc.version,
            parent_document_id=existing_doc.id,
            department=existing_doc.department,
            parent_folder_id=existing_doc.parent_folder_id,
            uploaded_by=existing_doc.uploaded_by,
            metadata_info=existing_doc.metadata_info or {}
        )
        db.add(history_doc)
        await db.flush()

        # 2. Update active document for the new version
        existing_doc.version += 1
        existing_doc.file_size = file_size
        existing_doc.status = "processing"
        existing_doc.uploaded_by = current_user.id
        await db.commit()
        await db.refresh(existing_doc)
        
        doc = existing_doc
        action_name = "UPLOAD_NEW_VERSION"
        log_msg = f"Uploaded version v{doc.version} of file [{file.filename}] in [{target_dept}]"
    else:
        # Create fresh document
        doc = await DocumentRepository.create(
            db=db,
            filename=file.filename,
            file_type=file.filename.split(".")[-1].lower(),
            file_size=file_size,
            department=target_dept,
            parent_folder_id=parent_folder_id,
            uploaded_by=current_user.id
        )
        action_name = "UPLOAD_NEW_DOCUMENT"
        log_msg = f"Uploaded new file [{file.filename}] (v1) in [{target_dept}]"

    # Queue background task using AsyncSessionLocal session factory
    background_tasks.add_task(
        DocumentProcessingService.process_document_task,
        AsyncSessionLocal,
        doc.id,
        content,
        file.filename
    )

    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        username=current_user.username,
        action=action_name,
        detail=log_msg
    )
    
    return doc


@router.get("/", response_model=List[DocumentResponse])
async def list_documents(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Returns a list of all active documents. Non-admins see only their department documents."""
    stmt = select(Document).where(Document.parent_document_id == None)
    if current_user.role != "admin":
        stmt = stmt.where(Document.department == current_user.department)
    stmt = stmt.order_by(Document.created_at.desc())
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.get("/{document_id}", response_model=DocumentDetailsResponse)
async def get_document_details(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Returns sections and chunk metadata outlines for a specific document."""
    doc = await DocumentRepository.get(db, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
        
    if current_user.role != "admin" and doc.department != current_user.department:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access Denied: You do not have permission to view this document."
        )
    return doc


@router.get("/{document_id}/versions", response_model=List[DocumentResponse])
async def get_document_versions(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Retrieves version history for a specific document."""
    doc = await DocumentRepository.get(db, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
        
    if current_user.role != "admin" and doc.department != current_user.department:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access Denied: You do not have permission to view this document's versions."
        )

    stmt = select(Document).where(Document.parent_document_id == document_id).order_by(Document.version.desc())
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Deletes a document and all related sections, chunks, and versions."""
    doc = await db.get(Document, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if not check_modify_access(current_user, doc.department):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access Denied: You do not have permission to delete files from {doc.department}."
        )

    # Delete all historical versions first
    versions_stmt = delete(Document).where(Document.parent_document_id == document_id)
    await db.execute(versions_stmt)

    # Delete active document (cascades to chunks, sections, message_references)
    await db.delete(doc)
    await db.commit()

    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        username=current_user.username,
        action="DELETE_DOCUMENT",
        detail=f"Deleted file [{doc.filename}] and all its historical versions from department [{doc.department}]"
    )
    return None
