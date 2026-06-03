from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from groq import AsyncGroq

from app.core.config import settings

class BaseLLMService(ABC):
    @abstractmethod
    async def generate_response(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """Generates a text completion based on prompt instructions and message history."""
        pass


class GroqLLMService(BaseLLMService):
    def __init__(self):
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY is not set in configurations.")
        self.client = AsyncGroq(api_key=settings.GROQ_API_KEY)

    async def generate_response(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add conversation history
        if history:
            for msg in history:
                messages.append({"role": msg["role"], "content": msg["content"]})
                
        # Add user prompt
        messages.append({"role": "user", "content": user_prompt})
        print(messages)
        response = await self.client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=messages,
            temperature=0.3,
            max_tokens=2048
        )
        return response.choices[0].message.content


class MockLLMService(BaseLLMService):
    async def generate_response(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        # Simulate thinking delay
        import asyncio
        await asyncio.sleep(1.5)
        
        # Analyze user_prompt for context block
        # We can extract document references if they exist to make the mock response feel smart
        citations_found = []
        if "DOCUMENT CONTEXT" in system_prompt or "CONTEXT" in user_prompt:
            # Look for lines mentioning document titles or references
            import re
            doc_refs = re.findall(r'Document:\s*([^\n]+)|Section:\s*([^\n]+)', system_prompt + "\n" + user_prompt)
            for doc, sec in doc_refs:
                if doc:
                    citations_found.append(doc.strip())
                if sec:
                    citations_found.append(sec.strip())
        
        response_text = (
            "**[DEMO MODE - NO GROQ API KEY CONFIGURED]**\n\n"
            f"I received your question: *\"{user_prompt}\"*\n\n"
            "Here is how RAG coordinates this query:\n"
            "1. **Vector Embeddings**: Your question was vectorized and compared with stored document embeddings in PostgreSQL.\n"
        )
        
        if citations_found:
            cleaned_citations = list(set([c for c in citations_found if c]))
            response_text += (
                f"2. **Context Retrieval**: The database returned relevant text matching your prompt, citing sources such as: **{', '.join(cleaned_citations[:3])}**.\n"
                "3. **Prompt Injection**: The retrieved text was structured alongside your query into a system prompt for the LLM.\n\n"
                "**Mock Synthesis Response:**\n"
                "Based on the retrieved documents, the content states that the queried systems are operational, and the hierarchical schema successfully maintains traceability from the chunk back to its parent section."
            )
        else:
            response_text += (
                "2. **Context Retrieval**: No relevant document chunks were found. Did you upload a document yet?\n"
                "3. **Prompt Injection**: An empty context state was presented.\n\n"
                "**Mock Synthesis Response:**\n"
                "Please upload documents (.txt, .md, .pdf, .docx) in the Document Manager tab first, and then type a query here to perform active search and RAG synthesis!"
            )
            
        return response_text


# Global cached singleton
_llm_service_instance: BaseLLMService = None

def get_llm_service() -> BaseLLMService:
    global _llm_service_instance
    if _llm_service_instance is None:
        if settings.GROQ_API_KEY:
            _llm_service_instance = GroqLLMService()
        else:
            print("WARNING: GROQ_API_KEY is missing. Using MockLLMService.")
            _llm_service_instance = MockLLMService()
            
    return _llm_service_instance
