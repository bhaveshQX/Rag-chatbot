import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    # Base Configuration
    PROJECT_NAME: str = "Production RAG API"
    API_V1_STR: str = "/api"
    
    # Database Settings
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://postgres:postgres@db:5432/rag_db",
        validation_alias="DATABASE_URL"
    )
    
    # Embedding Configuration
    # Can be 'local' (SentenceTransformers) or 'openai' (OpenAI API)
    EMBEDDING_PROVIDER: str = "local"
    LOCAL_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    
    # LLM Settings
    GROQ_API_KEY: Optional[str] = None
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_CHAT_MODEL: str = "gpt-4o-mini"
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )
    
    @property
    def embedding_dimension(self) -> int:
        if self.EMBEDDING_PROVIDER.lower() == "openai":
            return 1536
        # Default all-MiniLM-L6-v2
        return 384

settings = Settings()
