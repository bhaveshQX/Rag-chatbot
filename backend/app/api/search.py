from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Dict, Any

from app.core.database import get_db
from app.services.rag import RAGService

router = APIRouter(prefix="/search", tags=["search"])

@router.get("/")
async def semantic_search(
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(5, ge=1, le=20, description="Max chunks to retrieve"),
    db: AsyncSession = Depends(get_db)
) -> List[Dict[str, Any]]:
    """Performs a raw vector search across all chunks, returning similarity scores and context details."""
    try:
        results = await RAGService.retrieve_relevant_chunks(db, q, limit=limit)
        
        response_data = []
        for chunk, score in results:
            response_data.append({
                "chunk_id": chunk.id,
                "document_id": chunk.document_id,
                "document_name": chunk.document.filename,
                "section_id": chunk.section_id,
                "section_title": chunk.section.title if chunk.section else "General Content",
                "section_level": chunk.section.level if chunk.section else 1,
                "content": chunk.content,
                "similarity_score": score,
                "position": chunk.position,
                "metadata_info": chunk.metadata_info
            })
            
        return response_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Semantic search error: {str(e)}")
