
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.auth import router as auth_router
from app.api.documents import router as documents_router
from app.api.chat import router as chat_router
from app.core.config import settings
from app.ai.provider_factory import get_configured_providers

app = FastAPI(
    title="DocMind AI",
    description="Assistente inteligente de documentos utilizando RAG.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents_router)
app.include_router(chat_router)
app.include_router(auth_router)


@app.get("/")
async def root():
    return {
        "message": "DocMind AI está funcionando!",
        "status": "online"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy"
    }


@app.get("/debug/provider")
async def debug_provider():
    providers = get_configured_providers()
    return {
        "llm_provider": type(providers.llm).__name__,
        "llm_model": providers.llm._get_model_name(),
        "embedding_provider": type(providers.embeddings).__name__,
        "ai_llm_provider_config": settings.AI_LLM_PROVIDER,
        "ai_embedding_provider_config": settings.AI_EMBEDDING_PROVIDER,
        "ollama_base_url": settings.OLLAMA_BASE_URL,
        "ollama_llm_model": settings.OLLAMA_LLM_MODEL,
    }
