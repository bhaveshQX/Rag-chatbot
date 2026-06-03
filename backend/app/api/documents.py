import uuid
from typing import List
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, BackgroundTasks, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db, AsyncSessionLocal
from app.schemas.document import DocumentResponse, DocumentDetailsResponse
from app.repositories.document import DocumentRepository
from app.services.document_processing import DocumentProcessingService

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
    db: AsyncSession = Depends(get_db)
):
    """Uploads a document for processing. Parses, chunks, and indexes it asynchronously."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename cannot be empty")
        
    validate_file_extension(file.filename)
    
    # Read file content into memory
    content = await file.read()
    file_size = len(content)
    
    # Create DB placeholder
    doc = await DocumentRepository.create(
        db=db,
        filename=file.filename,
        file_type=file.filename.split(".")[-1].lower(),
        file_size=file_size
    )
    
    # Queue background task using AsyncSessionLocal session factory
    background_tasks.add_task(
        DocumentProcessingService.process_document_task,
        AsyncSessionLocal,
        doc.id,
        content,
        file.filename
    )
    
    return doc


@router.get("/", response_model=List[DocumentResponse])
async def list_documents(db: AsyncSession = Depends(get_db)):
    """Returns a list of all uploaded documents."""
    return await DocumentRepository.list_all(db)


@router.get("/{document_id}", response_model=DocumentDetailsResponse)
async def get_document_details(document_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Returns sections and chunk metadata outlines for a specific document."""
    doc = await DocumentRepository.get(db, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(document_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Deletes a document and all related sections and chunks."""
    deleted = await DocumentRepository.delete(db, document_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found")
    return None
