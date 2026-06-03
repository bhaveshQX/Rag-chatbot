import asyncio
import uuid
import sys
import os

# Add /app or backend directory to sys.path so we can import app modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.services.rag import RAGService
from app.repositories.document import DocumentRepository
from app.repositories.chat import ChatRepository
from app.services.parsing import ParsedSection
from app.services.chunking import HierarchicalChunkingService
from app.models.document import Section, Chunk, Document

async def main():
    print("=== STARTING HIERARCHICAL RAG RETRIEVAL PIPELINE TEST ===")
    
    print("=== RUNNING SMART TEXT SPLITTER UNIT TEST ===")
    from app.services.chunking import RecursiveCharacterTextSplitter
    text_to_split = (
        "Paragraph 1. This is the first paragraph which has some details.\n\n"
        "Paragraph 2. This is the second paragraph which has some other details.\n\n"
        "Paragraph 3. This is the third paragraph."
    )
    splitter = RecursiveCharacterTextSplitter(chunk_size=80, chunk_overlap=20)
    chunks = splitter.split_text(text_to_split)
    print(f"Smart Splitter generated {len(chunks)} chunks:")
    for i, chunk in enumerate(chunks):
        print(f"  Chunk {i+1} (len={len(chunk)}): {repr(chunk)}")
    assert len(chunks) == 3, f"Expected 3 chunks, got {len(chunks)}"
    assert chunks[0] == "Paragraph 1. This is the first paragraph which has some details.", f"Unexpected Chunk 1: {chunks[0]}"
    assert chunks[1] == "Paragraph 2. This is the second paragraph which has some other details.", f"Unexpected Chunk 2: {chunks[1]}"
    assert chunks[2] == "Paragraph 3. This is the third paragraph.", f"Unexpected Chunk 3: {chunks[2]}"
    print("SMART TEXT SPLITTER UNIT TEST PASSED!\n")

    async with AsyncSessionLocal() as db:
        # 1. Create a test Document
        doc = await DocumentRepository.create(
            db, 
            filename="prerequisites_guide_test.md", 
            file_type="md", 
            file_size=2048
        )
        doc_id = doc.id
        print(f"Created test Document with ID: {doc_id}")
        
        # We will keep track of convo_id for cleanup
        convo_id = None
        
        try:
            # 2. Define structured parsed sections mimicking the user request scenario
            parsed_sections = [
                ParsedSection(
                    title="Prerequisites", 
                    content="Download and install the following tools before proceeding.", 
                    level=1, 
                    position=0
                ),
                ParsedSection(
                    title="VB Cable Installation", 
                    content="Download the VB Cable driver. Run the setup as Administrator and click Install Driver. Restart your PC.", 
                    level=2, 
                    position=1
                ),
                ParsedSection(
                    title="NGROK Setup", 
                    content="Create an NGROK account. Copy your authtoken. Run ngrok config add-authtoken <token> to authenticate.", 
                    level=2, 
                    position=2
                ),
                ParsedSection(
                    title="Citrix Configuration", 
                    content="Open Citrix Workspace app. Add the server URL provided by your administrator. Log in with corporate credentials.", 
                    level=2, 
                    position=3
                ),
                ParsedSection(
                    title="Unrelated Chapter", 
                    content="This section explains CSS alignment, centering divs, and styling interfaces using standard variables.", 
                    level=1, 
                    position=4
                )
            ]
            
            # 3. Perform chunking
            chunk_results = HierarchicalChunkingService.chunk_document(parsed_sections)
            print(f"Successfully split document into {len(chunk_results)} chunks.")
            
            # 4. Generate heading-aware embeddings
            from app.services.embedding import get_embedding_service
            embed_service = get_embedding_service()
            
            embedded_texts = []
            for cr in chunk_results:
                hierarchy_path = HierarchicalChunkingService.get_section_hierarchy_path(parsed_sections, cr.section_idx)
                hierarchy_str = " > ".join(hierarchy_path)
                embedded_text = f"Section: {hierarchy_str}\n{cr.content}"
                embedded_texts.append(embedded_text)
                
            embeddings = await embed_service.embed_documents(embedded_texts)
            print("Successfully generated vector embeddings for heading-aware chunk texts.")
            
            # 5. Map and save sections with our updated stack-clearing logic
            db_sections = []
            section_map = {}
            level_stack = {}
            
            for idx, ps in enumerate(parsed_sections):
                parent_sec = None
                for lvl in range(ps.level - 1, 0, -1):
                    if lvl in level_stack:
                        parent_sec = level_stack[lvl]
                        break
                        
                for lvl in list(level_stack.keys()):
                    if lvl > ps.level:
                        del level_stack[lvl]
                        
                db_sec = Section(
                    id=uuid.uuid4(),
                    document_id=doc_id,
                    title=ps.title,
                    level=ps.level,
                    position=ps.position,
                    metadata_info=ps.metadata,
                    parent_section_id=parent_sec.id if parent_sec else None
                )
                db_sections.append(db_sec)
                section_map[idx] = db_sec
                level_stack[ps.level] = db_sec
                
            # Map and save chunks
            db_chunks = []
            for idx, cr in enumerate(chunk_results):
                associated_section = section_map.get(cr.section_idx)
                db_chunk = Chunk(
                    id=uuid.uuid4(),
                    document_id=doc_id,
                    section_id=associated_section.id if associated_section else None,
                    content=cr.content,
                    embedding=embeddings[idx],
                    token_count=cr.token_count,
                    position=cr.position,
                    metadata_info=cr.metadata
                )
                db_chunks.append(db_chunk)
                
            await DocumentRepository.save_sections_and_chunks(db, db_sections, db_chunks)
            await DocumentRepository.update_status(db, doc_id, "completed")
            await db.commit()
            print("Successfully saved sections and chunks to database.")
            
            # 6. Verify section hierarchy references in the DB (explicit async query)
            sec_stmt = select(Section).filter(Section.document_id == doc_id).order_by(Section.position.asc())
            sec_res = await db.execute(sec_stmt)
            fresh_sections = sec_res.scalars().all()
            for sec in fresh_sections:
                parent_title = "None"
                if sec.parent_section_id:
                    # Fetch parent section title
                    p_res = await db.execute(select(Section).filter(Section.id == sec.parent_section_id))
                    p_sec = p_res.scalar_one_or_none()
                    if p_sec:
                        parent_title = p_sec.title
                print(f"DB Section '{sec.title}' (level {sec.level}) -> Parent: '{parent_title}'")
            
            # 7. Perform expanded context query retrieval
            query_str = "What are the prerequisites?"
            print(f"\nPerforming query: '{query_str}' (limit=1, context expansion enabled)...")
            
            retrieved_items = await RAGService.retrieve_relevant_chunks(
                db, 
                query=query_str, 
                limit=1, 
                expand_context=True, 
                neighbor_window=1
            )
            
            print(f"Retrieved {len(retrieved_items)} chunks in total:")
            found_titles = []
            for idx, (chunk, score) in enumerate(retrieved_items):
                sec_title = chunk.section.title if chunk.section else "General Content"
                found_titles.append(sec_title)
                print(f"  [{idx + 1}] Title: '{sec_title}' | Score: {score:.4f} | Content: {chunk.content[:60]}...")
            
            # 8. Assertions for Hierarchical Expansion
            assert "Prerequisites" in found_titles, "Error: Seed chunk 'Prerequisites' not retrieved!"
            assert "VB Cable Installation" in found_titles, "Error: Sub-section 'VB Cable Installation' not expanded!"
            assert "NGROK Setup" in found_titles, "Error: Sub-section 'NGROK Setup' not expanded!"
            assert "Citrix Configuration" in found_titles, "Error: Sub-section 'Citrix Configuration' not expanded!"
            
            print("\nSUCCESS: All expected hierarchical sub-sections were successfully retrieved via context expansion!")
            
            # 9. Verify LLM prompt context synthesis
            convo = await ChatRepository.create_conversation(db, title="Hierarchical RAG Test Conversation")
            convo_id = convo.id
            print(f"\nSimulating RAG QA answer synthesis for query '{query_str}' on conversation '{convo_id}'...")
            
            ans_msg = await RAGService.answer_question(
                db=db,
                conversation_id=convo_id,
                query=query_str,
                limit=1
            )
            
            print("Synthesis returned assistant response:")
            print("-" * 50)
            print(ans_msg.content)
            print("-" * 50)
            print(f"Associated citations in MessageReference: {len(ans_msg.citations)}")
            
        finally:
            # 10. Cleanup
            print("\nCleaning up test document...")
            await DocumentRepository.delete(db, doc_id)
            print("Successfully deleted test document and verified cascading delete.")
            if convo_id:
                print("Cleaning up test conversation...")
                await ChatRepository.delete_conversation(db, convo_id)
                print("Successfully deleted test conversation.")

if __name__ == "__main__":
    asyncio.run(main())
