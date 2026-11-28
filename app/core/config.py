
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal, List

class Settings(BaseSettings):
    """
    Configurações gerais da aplicação.
    As credenciais são carregadas pelo ambiente.
    """

    GEMINI_API_KEY: str | None = None
    OPENAI_API_KEY: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    SECRET_KEY: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    GEMINI_LLM_MODEL: str = "gemini-3.8-flash"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"

    OPENAI_LLM_MODEL: str = "gpt-5.5"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"

    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_LLM_MODEL: str = "qwen3:8b"

    HF_EMBEDDING_MODEL: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    HF_LLM_MODEL: str = "Qwen/Qwen3-8B"

    NVIDIA_API_KEY: str | None = None
    NVIDIA_LLM_MODEL: str = "nvidia/nemotron-3.5-lightning-30b-a3b"
    NVIDIA_BASE_URL: str = "https://integrate.api.nvidia.com/v1"

    # Configuração dos provedores de IA
    AI_PROVIDER_MODE: Literal["unified", "independent"] = "independent"

    AI_LLM_PROVIDER: Literal[
        "gemini",
        "openai",
        "huggingface",
        "nvidia",
        "ollama"
    ] = "ollama"

    AI_EMBEDDING_PROVIDER: Literal[
        "gemini",
        "openai",
        "huggingface"
    ] = "huggingface"

    # Limite diário de tokens por usuário (para rate limiting)
    DAILY_TOKEN_LIMIT: int = 50000

settings = Settings()
