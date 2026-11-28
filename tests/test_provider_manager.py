
import pytest

from app.ai.provider_manager import (
    ProviderManager,
    ProviderConfiguration
)

from app.ai.providers.base import LLMProvider, LLMResponse
from app.ai.embeddings.base import EmbeddingProvider


class FakeLLM(LLMProvider):

    def _get_model_name(self) -> str:
        return "fake-model"

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        context: list[str],
        history: list[dict] | None = None
    ) -> LLMResponse:
        return LLMResponse(
            content="Resposta simulada",
            model="fake-model",
            tokens_used=10,
            finish_reason="stop"
        )


class FakeEmbeddings(EmbeddingProvider):

    async def embed_documents(
        self,
        texts: list[str]
    ) -> list[list[float]]:
        return [[0.1, 0.2] for _ in texts]

    async def embed_query(
        self,
        text: str
    ) -> list[float]:
        return [0.1, 0.2]


@pytest.fixture
def manager():

    return ProviderManager(
        llm_providers={
            "gemini": FakeLLM(),
            "openai": FakeLLM(),
            "huggingface": FakeLLM()
        },
        embedding_providers={
            "gemini": FakeEmbeddings(),
            "openai": FakeEmbeddings(),
            "huggingface": FakeEmbeddings()
        }
    )


def test_unified_configuration(manager):

    config = ProviderConfiguration(
        mode="unified",
        llm_provider="openai"
    )

    result = manager.get_providers(config)

    assert isinstance(result.llm, LLMProvider)
    assert isinstance(result.embeddings, EmbeddingProvider)


def test_independent_configuration(manager):

    config = ProviderConfiguration(
        mode="independent",
        llm_provider="gemini",
        embedding_provider="huggingface"
    )

    result = manager.get_providers(config)

    assert isinstance(result.llm, LLMProvider)
    assert isinstance(result.embeddings, EmbeddingProvider)


def test_invalid_llm_provider(manager):

    config = ProviderConfiguration(
        mode="unified",
        llm_provider="invalid"
    )

    with pytest.raises(ValueError):
        manager.get_providers(config)


def test_missing_embedding_provider(manager):

    config = ProviderConfiguration(
        mode="independent",
        llm_provider="gemini"
    )

    with pytest.raises(ValueError):
        manager.get_providers(config)


def test_invalid_embedding_provider(manager):

    config = ProviderConfiguration(
        mode="independent",
        llm_provider="gemini",
        embedding_provider="invalid"
    )

    with pytest.raises(ValueError):
        manager.get_providers(config)
