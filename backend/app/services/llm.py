import os
import httpx
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from groq import AsyncGroq
from openai import AsyncOpenAI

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
    def __init__(self, api_key: str, model: Optional[str] = None):
        self.client = AsyncGroq(api_key=api_key)
        self.model = model or "llama-3.3-70b-versatile"

    async def generate_response(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        messages = [{"role": "system", "content": system_prompt}]
        if history:
            for msg in history:
                messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": user_prompt})

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.1,
            max_tokens=2048
        )
        return response.choices[0].message.content


class OpenAILLMService(BaseLLMService):
    def __init__(self, api_key: str, model: Optional[str] = None):
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model or "gpt-4o-mini"

    async def generate_response(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        messages = [{"role": "system", "content": system_prompt}]
        if history:
            for msg in history:
                messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": user_prompt})

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.1,
            max_tokens=2048
        )
        return response.choices[0].message.content


class AnthropicLLMService(BaseLLMService):
    def __init__(self, api_key: str, model: Optional[str] = None):
        self.api_key = api_key
        self.model = model or "claude-3-5-haiku-latest"

    async def generate_response(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        # Construct Anthropic API payload
        # System prompt goes in system parameter, messages in messages list
        messages = []
        if history:
            for msg in history:
                messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": user_prompt})

        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "system": system_prompt,
            "messages": messages,
            "max_tokens": 1024,
            "temperature": 0.1
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post("https://api.anthropic.com/v1/messages", headers=headers, json=payload)
            if response.status_code != 200:
                raise ValueError(f"Anthropic API error: {response.text}")
            data = response.json()
            return data["content"][0]["text"]


class GeminiLLMService(BaseLLMService):
    def __init__(self, api_key: str, model: Optional[str] = None):
        self.api_key = api_key
        self.model = model or "gemini-1.5-flash"

    async def generate_response(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        # Combine system prompt, history and user prompt
        combined_text = f"{system_prompt}\n\n"
        if history:
            for msg in history:
                combined_text += f"{msg['role'].upper()}: {msg['content']}\n"
        combined_text += f"USER: {user_prompt}\nASSISTANT:"

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        headers = {"Content-Type": "application/json"}
        payload = {
            "contents": [
                {"parts": [{"text": combined_text}]}
            ]
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            if response.status_code != 200:
                raise ValueError(f"Gemini API error: {response.text}")
            data = response.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]


class MockLLMService(BaseLLMService):
    async def generate_response(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        import asyncio
        await asyncio.sleep(1.0)
        
        citations_found = []
        if "DOCUMENT CONTEXT" in system_prompt or "CONTEXT" in user_prompt:
            import re
            doc_refs = re.findall(r'Document:\s*([^\n]+)|Section:\s*([^\n]+)', system_prompt + "\n" + user_prompt)
            for doc, sec in doc_refs:
                if doc:
                    citations_found.append(doc.strip())
                if sec:
                    citations_found.append(sec.strip())

        response_text = (
            "**[MOCK LLM RESPONSE]**\n\n"
            f"I received your question: *\"{user_prompt}\"*\n\n"
        )
        if citations_found:
            cleaned_citations = list(set([c for c in citations_found if c]))
            response_text += (
                f"Based on the retrieved context sources (including **{', '.join(cleaned_citations[:3])}**), "
                "the RAG system has located matching text chunks and generated this grounded response."
            )
        else:
            response_text += "No matching context sources were found in the active department repository."
            
        return response_text


def get_llm_service_by_config(provider: str, api_key: Optional[str], model: Optional[str]) -> BaseLLMService:
    """Helper factory to instantiate correct LLM service based on provider config."""
    prov = (provider or "").lower()
    if not api_key:
        return MockLLMService()

    try:
        if prov == "groq":
            return GroqLLMService(api_key=api_key, model=model)
        elif prov == "openai":
            return OpenAILLMService(api_key=api_key, model=model)
        elif prov == "anthropic":
            return AnthropicLLMService(api_key=api_key, model=model)
        elif prov == "gemini":
            return GeminiLLMService(api_key=api_key, model=model)
    except Exception as e:
        print(f"Error initializing LLM provider {provider}: {e}. Falling back to MockLLMService.")
        
    return MockLLMService()


# Legacy support for the global singleton (will use settings variables if database settings not queried yet)
_llm_service_instance: BaseLLMService = None

def get_llm_service() -> BaseLLMService:
    global _llm_service_instance
    if _llm_service_instance is None:
        if settings.GROQ_API_KEY:
            _llm_service_instance = GroqLLMService(api_key=settings.GROQ_API_KEY, model=settings.GROQ_MODEL)
        elif settings.OPENAI_API_KEY:
            _llm_service_instance = OpenAILLMService(api_key=settings.OPENAI_API_KEY, model=settings.OPENAI_CHAT_MODEL)
        elif settings.ANTHROPIC_API_KEY:
            _llm_service_instance = AnthropicLLMService(api_key=settings.ANTHROPIC_API_KEY, model=settings.ANTHROPIC_MODEL)
        elif settings.GEMINI_API_KEY:
            _llm_service_instance = GeminiLLMService(api_key=settings.GEMINI_API_KEY, model=settings.GEMINI_MODEL)
        else:
            print("WARNING: No default LLM keys found in environment. Using MockLLMService.")
            _llm_service_instance = MockLLMService()
            
    return _llm_service_instance
