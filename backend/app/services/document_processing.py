import uuid
import traceback
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Section, Chunk
from app.repositories.document import DocumentRepository
from app.services.parsing import DocumentParserService
from app.services.chunking import HierarchicalChunkingService
from app.services.embedding import get_embedding_service

class DocumentProcessingService:
    @staticmethod
    async def process_document_task(
        db_session_factory,  # session maker to open a new session in background thread
        document_id: uuid.UUID,
        file_content: bytes,
        filename: str
    ) -> None:
        """Background worker that parses, chunks, embeds, and saves document contents."""
        async with db_session_factory() as db:
            try:
                # 1. Parse document into sections
                parsed_sections = DocumentParserService.parse_document(filename, file_content)

                # Clear existing chunks and sections for this document (if any exist)
                from sqlalchemy import delete
                await db.execute(delete(Chunk).where(Chunk.document_id == document_id))
                await db.execute(delete(Section).where(Section.document_id == document_id))
                await db.flush()
                
                # 2. Chunk document (keeps track of sections)
                chunk_results = HierarchicalChunkingService.chunk_document(parsed_sections)
                
                if not chunk_results:
                    raise ValueError("Document yielded no chunks after splitting.")
                
                # 3. Embed text chunks
                embed_service = get_embedding_service()
                
                # Compute heading-aware text for embedding
                embedded_texts = []
                for cr in chunk_results:
                    if cr.section_idx is not None and cr.section_idx < len(parsed_sections):
                        hierarchy_path = HierarchicalChunkingService.get_section_hierarchy_path(
                            parsed_sections, cr.section_idx
                        )
                        hierarchy_str = " > ".join(hierarchy_path)
                        embedded_text = f"Section: {hierarchy_str}\n{cr.content}"
                    else:
                        embedded_text = cr.content
                    embedded_texts.append(embedded_text)
                
                embeddings = await embed_service.embed_documents(embedded_texts)
                
                # 4. Map parsed items to SQLAlchemy models
                # Resolve section hierarchy using a level-mapping dictionary
                db_sections = []
                section_map = {}  # index in parsed_sections -> DB Section model
                level_stack = {}  # level -> DB Section model
                
                for idx, ps in enumerate(parsed_sections):
                    # Determine parent section
                    parent_sec = None
                    # Search for a higher level section in the stack (level - 1, level - 2, etc.)
                    for lvl in range(ps.level - 1, 0, -1):
                        if lvl in level_stack:
                            parent_sec = level_stack[lvl]
                            break
                            
                    # Clear deeper levels in stack to prevent leaks across subtrees
                    for lvl in list(level_stack.keys()):
                        if lvl > ps.level:
                            del level_stack[lvl]
                            
                    db_sec = Section(
                        id=uuid.uuid4(),
                        document_id=document_id,
                        title=ps.title,
                        level=ps.level,
                        position=ps.position,
                        metadata_info=ps.metadata,
                        parent_section_id=parent_sec.id if parent_sec else None
                    )
                    db_sections.append(db_sec)
                    section_map[idx] = db_sec
                    level_stack[ps.level] = db_sec
                    
                # Map chunks
                db_chunks = []
                for idx, cr in enumerate(chunk_results):
                    associated_section = section_map.get(cr.section_idx)
                    
                    db_chunk = Chunk(
                        id=uuid.uuid4(),
                        document_id=document_id,
                        section_id=associated_section.id if associated_section else None,
                        content=cr.content,
                        embedding=embeddings[idx],
                        token_count=cr.token_count,
                        position=cr.position,
                        metadata_info=cr.metadata
                    )
                    db_chunks.append(db_chunk)
                    
                # 5. Bulk insert sections and chunks
                await DocumentRepository.save_sections_and_chunks(db, db_sections, db_chunks)
                
                # 6. Update document status to completed
                meta = {
                    "total_sections": len(db_sections),
                    "total_chunks": len(db_chunks),
                    "embedding_dimension": len(embeddings[0])
                }
                await DocumentRepository.update_status(db, document_id, "completed", meta)
                
            except Exception as e:
                # Set status to failed and store traceback
                error_trace = traceback.format_exc()
                meta = {
                    "error": str(e),
                    "traceback": error_trace
                }
                await DocumentRepository.update_status(db, document_id, "failed", meta)
                print(f"FAILED to process document {document_id}: {e}\n{error_trace}")
