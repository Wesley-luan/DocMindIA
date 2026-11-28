
from app.ai.provider_factory import create_provider_manager
from app.ai.provider_manager import ProviderManager


from app.ai.provider_manager import ProviderConfiguration
from app.ai.providers.base import LLMProvider, LLMResponse
from app.ai.embeddings.base import EmbeddingProvider
from unittest.mock import patch

from app.ai.provider_factory import (
    get_configured_providers,
    get_provider_manager
)

class FakeLLM(LLMProvider):

    def _get_model_name(self) -> str:
        return "fake-model"

    async def generate(self, system_prompt, user_prompt, context, history=None):
        return LLMResponse(
            content="Resposta simulada.",
            model="fake-model",
            tokens_used=10,
            finish_reason="stop"
        )


class FakeEmbeddings(EmbeddingProvider):

    async def embed_documents(self, texts):
        return [[0.1, 0.2] for _ in texts]

    async def embed_query(self, text):
        return [0.1, 0.2]


def test_factory_selects_independent_providers():

    manager = create_provider_manager()

    fake_llm = FakeLLM()
    fake_embeddings = FakeEmbeddings()

    manager.llm_providers["openai"] = lambda: fake_llm
    manager.embedding_providers["huggingface"] = lambda: fake_embeddings

    configuration = ProviderConfiguration(
        mode="independent",
        llm_provider="openai",
        embedding_provider="huggingface"
    )

    pair = manager.get_providers(configuration)

    assert pair.llm is fake_llm
    assert pair.embeddings is fake_embeddings

    assert "gemini" not in manager._llm_cache
    assert "gemini" not in manager._embedding_cache


def test_factory_reuses_provider_instances():

    manager = create_provider_manager()

    fake_llm = FakeLLM()
    fake_embeddings = FakeEmbeddings()

    manager.llm_providers["huggingface"] = lambda: fake_llm
    manager.embedding_providers["huggingface"] = lambda: fake_embeddings

    configuration = ProviderConfiguration(
        mode="unified",
        llm_provider="huggingface"
    )

    first_pair = manager.get_providers(configuration)
    second_pair = manager.get_providers(configuration)

    assert first_pair.llm is second_pair.llm
    assert first_pair.embeddings is second_pair.embeddings

def test_factory_creates_provider_manager():

    manager = create_provider_manager()

    assert isinstance(manager, ProviderManager)


def test_factory_registers_all_llm_providers():

    manager = create_provider_manager()

    assert set(manager.llm_providers.keys()) == {
        "gemini",
        "openai",
        "huggingface",
        "nvidia",
        "ollama"
    }


def test_factory_registers_all_embedding_providers():

    manager = create_provider_manager()

    assert set(manager.embedding_providers.keys()) == {
        "gemini",
        "openai",
        "huggingface"
    }


def test_factory_does_not_load_models_immediately():

    manager = create_provider_manager()

    assert manager._llm_cache == {}
    assert manager._embedding_cache == {}


def test_configured_providers_uses_settings():

    get_provider_manager.cache_clear()

    with (
        patch("app.ai.provider_factory.settings.AI_PROVIDER_MODE", "independent"),
        patch("app.ai.provider_factory.settings.AI_LLM_PROVIDER", "huggingface"),
        patch("app.ai.provider_factory.settings.AI_EMBEDDING_PROVIDER", "huggingface"),
        patch("app.ai.provider_factory.create_huggingface_llm") as llm_mock,
        patch("app.ai.provider_factory.create_huggingface_embeddings") as embedding_mock
    ):

        from app.ai.providers.base import LLMProvider, LLMResponse
        from app.ai.embeddings.base import EmbeddingProvider

        class FakeLLM(LLMProvider):
            def _get_model_name(self) -> str:
                return "fake-model"

            async def generate(self, system_prompt, user_prompt, context, history=None):
                return LLMResponse(
                    content="Teste",
                    model="fake-model",
                    tokens_used=10,
                    finish_reason="stop"
                )

        class FakeEmbeddings(EmbeddingProvider):
            async def embed_documents(self, texts):
                return []

            async def embed_query(self, text):
                return []

        llm_mock.return_value = FakeLLM()
        embedding_mock.return_value = FakeEmbeddings()

        pair = get_configured_providers()

        assert isinstance(pair.llm, LLMProvider)
        assert isinstance(pair.embeddings, EmbeddingProvider)

        llm_mock.assert_called_once()
        embedding_mock.assert_called_once()

    get_provider_manager.cache_clear()

def test_get_provider_manager_reuses_instance():

    get_provider_manager.cache_clear()

    first = get_provider_manager()
    second = get_provider_manager()

    assert first is second

    get_provider_manager.cache_clear()