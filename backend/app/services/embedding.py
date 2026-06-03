import asyncio
from abc import ABC, abstractmethod
from typing import List
from sentence_transformers import SentenceTransformer
from openai import AsyncOpenAI

from app.core.config import settings

class BaseEmbeddingService(ABC):
    @abstractmethod
    async def embed_query(self, text: str) -> List[float]:
        """Embeds a single query string."""
        pass

    @abstractmethod
    async def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Embeds a list of document strings."""
        pass


class LocalEmbeddingService(BaseEmbeddingService):
    def __init__(self):
        # This will load the model (or use the one cached during docker build)
        self.model = SentenceTransformer(settings.LOCAL_EMBEDDING_MODEL)

    async def embed_query(self, text: str) -> List[float]:
        # Run CPU/GPU bound encoding in a threadpool to keep FastAPI async loop non-blocking
        embeddings = await asyncio.to_thread(self.model.encode, text, convert_to_numpy=True)
        return embeddings.tolist()

    async def embed_documents(self, texts: List[str]) -> List[List[float]]:
        embeddings = await asyncio.to_thread(self.model.encode, texts, convert_to_numpy=True)
        return embeddings.tolist()


class OpenAIEmbeddingService(BaseEmbeddingService):
    def __init__(self):
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not set in environment.")
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    async def embed_query(self, text: str) -> List[float]:
        response = await self.client.embeddings.create(
            input=text,
            model=settings.OPENAI_EMBEDDING_MODEL
        )
        return response.data[0].embedding

    async def embed_documents(self, texts: List[str]) -> List[List[float]]:
        # Handle batching if necessary, but simple api call usually works for standard sizes
        response = await self.client.embeddings.create(
            input=texts,
            model=settings.OPENAI_EMBEDDING_MODEL
        )
        return [item.embedding for item in response.data]


# Global singleton cache
_embedding_service_instance: BaseEmbeddingService = None

def get_embedding_service() -> BaseEmbeddingService:
    global _embedding_service_instance
    if _embedding_service_instance is None:
        provider = settings.EMBEDDING_PROVIDER.lower()
        if provider == "openai":
            try:
                _embedding_service_instance = OpenAIEmbeddingService()
            except ValueError:
                # Fallback to local if key is missing
                print("WARNING: OpenAI API key missing. Falling back to local SentenceTransformers embedding.")
                _embedding_service_instance = LocalEmbeddingService()
        else:
            _embedding_service_instance = LocalEmbeddingService()
            
    return _embedding_service_instance
