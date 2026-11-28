
from app.ai.provider_manager import (
    ProviderManager,
    ProviderConfiguration,
    ProviderPair
)
from app.core.config import settings

def create_gemini_llm():
    from app.ai.providers.gemini import GeminiLLM
    return GeminiLLM()


def create_ollama_llm():
    from app.ai.providers.ollama import OllamaLLM
    return OllamaLLM()

def create_openai_llm():
    from app.ai.providers.openai import OpenAILLM
    return OpenAILLM()


def create_huggingface_llm():
    from app.ai.providers.huggingface import HuggingFaceLLM
    return HuggingFaceLLM()


def create_gemini_embeddings():
    from app.ai.embeddings.gemini import GeminiEmbeddings
    return GeminiEmbeddings()


def create_openai_embeddings():
    from app.ai.embeddings.openai import OpenAIEmbeddings
    return OpenAIEmbeddings()


def create_huggingface_embeddings():
    from app.ai.embeddings.huggingface import HuggingFaceEmbeddings
    return HuggingFaceEmbeddings()

def create_nvidia_llm():
    from app.ai.providers.nvidia import NvidiaLLM
    return NvidiaLLM()

def create_provider_manager() -> ProviderManager:

    llm_providers = {
        "gemini": create_gemini_llm,
        "openai": create_openai_llm,
        "huggingface": create_huggingface_llm,
        "nvidia": create_nvidia_llm,
        "ollama": create_ollama_llm
    }

    embedding_providers = {
        "gemini": create_gemini_embeddings,
        "openai": create_openai_embeddings,
        "huggingface": create_huggingface_embeddings
    }

    return ProviderManager(
        llm_providers=llm_providers,
        embedding_providers=embedding_providers
    )

def get_provider_manager() -> ProviderManager:
    return create_provider_manager()


def get_configured_providers() -> ProviderPair:

    manager = get_provider_manager()

    configuration = ProviderConfiguration(
        mode=settings.AI_PROVIDER_MODE,
        llm_provider=settings.AI_LLM_PROVIDER,
        embedding_provider=settings.AI_EMBEDDING_PROVIDER
    )

    return manager.get_providers(configuration)