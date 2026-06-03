from typing import List, Dict, Any, Optional
from app.services.parsing import ParsedSection

class ChunkResult:
    def __init__(
        self,
        content: str,
        position: int,
        section_idx: int,
        char_start: int,
        char_end: int,
        token_count: int,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.content = content
        self.position = position  # Global position within document
        self.section_idx = section_idx  # Index of the section it belongs to
        self.char_start = char_start
        self.char_end = char_end
        self.token_count = token_count
        self.metadata = metadata or {}

    def __repr__(self):
        return f"<ChunkResult pos={self.position} len={len(self.content)}>"


class RecursiveCharacterTextSplitter:
    """Smart text splitter that recursively splits text by a sequence of separators
    (paragraphs, lines, sentences, and spaces) to keep semantic content blocks intact.
    """
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200, separators: List[str] = None):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = separators or ["\n\n", "\n", ". ", " ", ""]

    def split_text(self, text: str) -> List[str]:
        return self._split_text(text, self.separators)

    def _split_text(self, text: str, separators: List[str]) -> List[str]:
        if not text:
            return []
            
        # If the text block fits within the chunk size limit, return it whole
        if len(text) <= self.chunk_size:
            return [text]
            
        # Determine the first matching separator in the current block
        separator = separators[-1]  # default fallback
        new_separators = []
        for i, s in enumerate(separators):
            if s == "":
                separator = s
                break
            if s in text:
                separator = s
                new_separators = separators[i + 1:]
                break
                
        # Split text by the selected separator
        if separator != "":
            splits = text.split(separator)
        else:
            splits = list(text)
            
        # Filter empty elements
        good_splits = [s for s in splits if s.strip()]
        if not good_splits:
            return []
            
        final_chunks = []
        current_chunk = []
        current_len = 0
        
        for s in good_splits:
            # Length of this element when joined with separator
            join_len = len(s) + (len(separator) if current_chunk else 0)
            
            if current_len + join_len > self.chunk_size:
                if current_chunk:
                    joined_text = separator.join(current_chunk)
                    if len(joined_text) > self.chunk_size:
                        # Recurse on the too-large chunk
                        final_chunks.extend(self._split_text(joined_text, new_separators))
                    else:
                        final_chunks.append(joined_text)
                        
                    # Build overlap block: backtrack in current_chunk
                    overlap_chunk = []
                    overlap_len = 0
                    for prev in reversed(current_chunk):
                        prev_join_len = len(prev) + (len(separator) if overlap_chunk else 0)
                        if overlap_len + prev_join_len <= self.chunk_overlap:
                            overlap_chunk.insert(0, prev)
                            overlap_len += prev_join_len
                        else:
                            break
                    current_chunk = overlap_chunk
                    current_len = overlap_len
                
                # If a single split is larger than chunk_size, recurse on it
                if len(s) > self.chunk_size:
                    final_chunks.extend(self._split_text(s, new_separators))
                else:
                    current_chunk.append(s)
                    current_len += len(s) + (len(separator) if len(current_chunk) > 1 else 0)
            else:
                current_chunk.append(s)
                current_len += join_len
                
        if current_chunk:
            joined_text = separator.join(current_chunk)
            if len(joined_text) > self.chunk_size:
                final_chunks.extend(self._split_text(joined_text, new_separators))
            else:
                final_chunks.append(joined_text)
                
        return final_chunks


class HierarchicalChunkingService:
    @staticmethod
    def chunk_section(
        text: str,
        section_position: int,
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ) -> List[Dict[str, Any]]:
        """Semantic/Recursive splitting of section text into chunks."""
        if not text or not text.strip():
            return []

        # Perform smart semantic chunking
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )
        chunk_texts = splitter.split_text(text)
        
        chunks = []
        last_found_idx = 0
        for chunk_text in chunk_texts:
            chunk_text = chunk_text.strip()
            if not chunk_text:
                continue
                
            # Find char start and end offsets in original text
            char_start = text.find(chunk_text, last_found_idx)
            if char_start == -1:
                # Fallback search from start if index shifted (e.g., due to duplicate terms)
                char_start = text.find(chunk_text)
                
            char_end = char_start + len(chunk_text)
            if char_start != -1:
                last_found_idx = char_start
                
            chunks.append({
                "content": chunk_text,
                "char_start": max(0, char_start),
                "char_end": max(0, char_end),
                "token_count": max(1, len(chunk_text) // 4)  # Rough token estimate
            })
            
        return chunks

    @staticmethod
    def get_section_hierarchy_path(sections: List[ParsedSection], index: int) -> List[str]:
        """Traces back the section hierarchy for a given section index based on level."""
        if not sections or index < 0 or index >= len(sections):
            return []
        path = []
        curr = sections[index]
        path.append(curr.title)
        
        curr_level = curr.level
        for i in range(index - 1, -1, -1):
            prev = sections[i]
            if prev.level < curr_level:
                path.append(prev.title)
                curr_level = prev.level
                if curr_level <= 1:
                    break
        return list(reversed(path))

    @classmethod
    def chunk_document(
        cls,
        sections: List[ParsedSection],
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ) -> List[ChunkResult]:
        """Iterates through all parsed sections of a document and chunks them,
        maintaining structural references.
        """
        all_chunks: List[ChunkResult] = []
        global_chunk_position = 0

        for sec_idx, section in enumerate(sections):
            sec_chunks = cls.chunk_section(
                section.content,
                section_position=section.position,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap
            )
            
            for chunk_data in sec_chunks:
                # Merge section-specific metadata with chunk metadata
                meta = {
                    **section.metadata,
                    "section_title": section.title,
                    "char_start": chunk_data["char_start"],
                    "char_end": chunk_data["char_end"]
                }
                
                chunk_res = ChunkResult(
                    content=chunk_data["content"],
                    position=global_chunk_position,
                    section_idx=sec_idx,
                    char_start=chunk_data["char_start"],
                    char_end=chunk_data["char_end"],
                    token_count=chunk_data["token_count"],
                    metadata=meta
                )
                all_chunks.append(chunk_res)
                global_chunk_position += 1

        return all_chunks
