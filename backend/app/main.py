from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

import app.models.base  # Force registration of all models and relationships
from app.core.config import settings
from app.core.database import get_db
from app.api.documents import router as documents_router
from app.api.search import router as search_router
from app.api.conversations import router as conversations_router
from app.api.auth import router as auth_router
from app.api.folders import router as folders_router
from app.api.admin import router as admin_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="Production-ready RAG application using FastAPI, React, PostgreSQL with pgvector, and Groq."
)

# Configure CORS for local development
# Allow frontend dev server (typically 5173) and production build domains
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(admin_router, prefix=settings.API_V1_STR)
app.include_router(folders_router, prefix=settings.API_V1_STR)
app.include_router(documents_router, prefix=settings.API_V1_STR)
app.include_router(search_router, prefix=settings.API_V1_STR)
app.include_router(conversations_router, prefix=settings.API_V1_STR)

@app.get("/", tags=["health"])
async def root_health_check(db: AsyncSession = Depends(get_db)):
    """Health check endpoint to verify database and app operational status."""
    database_ok = False
    try:
        # Perform simple SELECT 1 to verify DB connection
        await db.execute(text("SELECT 1"))
        database_ok = True
    except Exception as e:
        print(f"Database health check failed: {e}")

    return {
        "status": "online" if database_ok else "degraded",
        "project": settings.PROJECT_NAME,
        "database_connected": database_ok,
        "embedding_provider": settings.EMBEDDING_PROVIDER,
        "embedding_dimension": settings.embedding_dimension,
        "llm_provider": "groq" if settings.GROQ_API_KEY else "mock-demo",
        "groq_model": settings.GROQ_MODEL
    }
