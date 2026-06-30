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
    
    # JWT / Auth
    JWT_SECRET_KEY: str = Field(
        default="change-me-in-production-use-a-random-256bit-key",
        validation_alias="JWT_SECRET_KEY"
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_HOURS: int = 24
    
    # Embedding Configuration
    # Can be 'local' (SentenceTransformers) or 'openai' (OpenAI API)
    EMBEDDING_PROVIDER: str = "local"
    LOCAL_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    
    # LLM Settings (env key fallbacks – DB settings take priority)
    GROQ_API_KEY: Optional[str] = None
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_CHAT_MODEL: str = "gpt-4o-mini"
    
    ANTHROPIC_API_KEY: Optional[str] = None
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-latest"
    
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-1.5-flash"
    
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
