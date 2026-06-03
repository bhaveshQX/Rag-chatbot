import io
import re
from typing import List, Dict, Any, Optional
import pdfplumber
from docx import Document as DocxDocument

class ParsedSection:
    def __init__(
        self,
        title: str,
        content: str,
        level: int = 1,
        position: int = 0,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.title = title
        self.content = content
        self.level = level
        self.position = position
        self.metadata = metadata or {}

    def __repr__(self):
        return f"<ParsedSection '{self.title}' level={self.level}>"


class DocumentParserService:
    @staticmethod
    def parse_txt(content_bytes: bytes) -> List[ParsedSection]:
        """Parses TXT files. Splits into sections by double newlines or double carriage returns if large."""
        text = content_bytes.decode("utf-8", errors="ignore")
        
        # If the text is small, treat as one section
        if len(text) < 4000:
            return [ParsedSection(title="Document Body", content=text, level=1, position=0)]
        
        # For larger TXT, split by blocks or paragraphs to make readable sections
        paragraphs = re.split(r'\n\s*\n', text)
        sections = []
        current_section_content = []
        section_idx = 0
        char_count = 0
        
        for i, para in enumerate(paragraphs):
            para = para.strip()
            if not para:
                continue
            current_section_content.append(para)
            char_count += len(para)
            
            # Create a section every ~3000 characters or at the end
            if char_count >= 3000 or i == len(paragraphs) - 1:
                section_title = f"Section {section_idx + 1}"
                sections.append(
                    ParsedSection(
                        title=section_title,
                        content="\n\n".join(current_section_content),
                        level=1,
                        position=section_idx,
                        metadata={"paragraph_range": f"{i - len(current_section_content) + 1}-{i}"}
                    )
                )
                current_section_content = []
                char_count = 0
                section_idx += 1
                
        return sections

    @staticmethod
    def parse_markdown(content_bytes: bytes) -> List[ParsedSection]:
        """Parses Markdown files. Automatically detects heading structures (# h1, ## h2, etc.)."""
        text = content_bytes.decode("utf-8", errors="ignore")
        lines = text.split("\n")
        
        sections: List[ParsedSection] = []
        current_title = "Document Start"
        current_content = []
        current_level = 1
        position = 0
        
        # Regex to match markdown headings
        heading_re = re.compile(r'^(#{1,6})\s+(.+)$')
        
        for line in lines:
            match = heading_re.match(line)
            if match:
                # Save previous section if it has content
                content_str = "\n".join(current_content).strip()
                if content_str or current_title != "Document Start":
                    sections.append(
                        ParsedSection(
                            title=current_title,
                            content=content_str or "[Empty section]",
                            level=current_level,
                            position=position
                        )
                    )
                    position += 1
                
                # Setup new section
                hashes, title = match.groups()
                current_level = len(hashes)
                current_title = title.strip()
                current_content = []
            else:
                current_content.append(line)
                
        # Append the final section
        content_str = "\n".join(current_content).strip()
        if content_str or current_title != "Document Start":
            sections.append(
                ParsedSection(
                    title=current_title,
                    content=content_str,
                    level=current_level,
                    position=position
                )
            )
            
        # If no markdown headings were found, fall back to TXT style parsing
        if not sections or (len(sections) == 1 and sections[0].title == "Document Start"):
            return [ParsedSection(title="Document Body", content=text, level=1, position=0)]
            
        return sections

    @staticmethod
    def parse_docx(content_bytes: bytes) -> List[ParsedSection]:
        """Parses Microsoft Word files (.docx). Detects standard headings."""
        doc_file = io.BytesIO(content_bytes)
        doc = DocxDocument(doc_file)
        
        sections: List[ParsedSection] = []
        current_title = "Document Start"
        current_content = []
        current_level = 1
        position = 0
        
        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue
                
            # Check if paragraph is a heading style (e.g., Heading 1, Heading 2, etc.)
            style_name = para.style.name if para.style else ""
            heading_match = re.match(r'Heading\s*([1-6])', style_name, re.IGNORECASE)
            
            if heading_match:
                # Save previous section
                content_str = "\n".join(current_content).strip()
                if content_str or current_title != "Document Start":
                    sections.append(
                        ParsedSection(
                            title=current_title,
                            content=content_str,
                            level=current_level,
                            position=position
                        )
                    )
                    position += 1
                
                current_level = int(heading_match.group(1))
                current_title = text
                current_content = []
            else:
                current_content.append(text)
                
        # Append the final section
        content_str = "\n".join(current_content).strip()
        if content_str or current_title != "Document Start":
            sections.append(
                ParsedSection(
                    title=current_title,
                    content=content_str,
                    level=current_level,
                    position=position
                )
            )
            
        if not sections:
            # Join all paragraphs as fallback
            full_text = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
            return [ParsedSection(title="Document Body", content=full_text, level=1, position=0)]
            
        return sections

    @staticmethod
    def parse_pdf(content_bytes: bytes) -> List[ParsedSection]:
        """Parses PDF documents page-by-page. Creates page-based sections to track page numbers precisely."""
        pdf_file = io.BytesIO(content_bytes)
        sections: List[ParsedSection] = []
        
        with pdfplumber.open(pdf_file) as pdf:
            for i, page in enumerate(pdf.pages):
                page_num = i + 1
                text = page.extract_text()
                if not text or not text.strip():
                    continue
                
                sections.append(
                    ParsedSection(
                        title=f"Page {page_num}",
                        content=text.strip(),
                        level=1,
                        position=i,
                        metadata={"page_number": page_num}
                    )
                )
                
        if not sections:
            raise ValueError("No extractable text found in PDF file.")
            
        return sections

    @classmethod
    def parse_document(cls, filename: str, content_bytes: bytes) -> List[ParsedSection]:
        """Orchestrates parsing based on the file extension."""
        ext = filename.split(".")[-1].lower()
        if ext == "txt":
            return cls.parse_txt(content_bytes)
        elif ext in ["md", "markdown"]:
            return cls.parse_markdown(content_bytes)
        elif ext == "docx":
            return cls.parse_docx(content_bytes)
        elif ext == "pdf":
            return cls.parse_pdf(content_bytes)
        else:
            # Fallback to TXT style for unsupported text-like formats
            try:
                return cls.parse_txt(content_bytes)
            except Exception as e:
                raise ValueError(f"Unsupported file format and failed text extraction: {e}")
