

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.ai.providers.gemini import GeminiLLM
from app.ai.embeddings.gemini import GeminiEmbeddings
from app.ai.providers.base import LLMResponse


@pytest.fixture
def fake_client():
    client = SimpleNamespace(
        aio=SimpleNamespace(
            models=SimpleNamespace(
                generate_content=AsyncMock(),
                embed_content=AsyncMock()
            )
        )
    )
    return client


def test_gemini_requires_api_key():
    with pytest.raises(ValueError):
        GeminiLLM(api_key="")


def test_gemini_embeddings_requires_api_key():
    with pytest.raises(ValueError):
        GeminiEmbeddings(api_key="")


@pytest.mark.asyncio
async def test_gemini_generate(fake_client):

    fake_client.aio.models.generate_content.return_value = (
        SimpleNamespace(
            text="Resposta simulada",
            usage_metadata=SimpleNamespace(total_token_count=100),
            candidates=[SimpleNamespace(finish_reason=SimpleNamespace(name="STOP"))]
        )
    )

    provider = GeminiLLM(
        api_key="test-key",
        model="test-model"
    )

    provider.client = fake_client

    result = await provider.generate(
        system_prompt="Você é um assistente.",
        user_prompt="O que é Python?",
        context=["Python é uma linguagem de programação."]
    )

    assert isinstance(result, LLMResponse)
    assert result.content == "Resposta simulada"
    assert result.model == "test-model"
    assert result.tokens_used == 100
    assert result.finish_reason == "STOP"
    fake_client.aio.models.generate_content.assert_awaited_once()


@pytest.mark.asyncio
async def test_gemini_embed_documents(fake_client):

    fake_client.aio.models.embed_content.return_value = (
        SimpleNamespace(
            embeddings=[
                SimpleNamespace(values=[0.1, 0.2, 0.3]),
                SimpleNamespace(values=[0.4, 0.5, 0.6])
            ]
        )
    )

    provider = GeminiEmbeddings(
        api_key="test-key",
        model="test-model"
    )

    provider.client = fake_client

    result = await provider.embed_documents(
        ["Primeiro texto", "Segundo texto"]
    )

    assert len(result) == 2
    assert result[0] == [0.1, 0.2, 0.3]


@pytest.mark.asyncio
async def test_gemini_embed_query(fake_client):

    fake_client.aio.models.embed_content.return_value = (
        SimpleNamespace(
            embeddings=[
                SimpleNamespace(values=[0.1, 0.2, 0.3])
            ]
        )
    )

    provider = GeminiEmbeddings(
        api_key="test-key",
        model="test-model"
    )

    provider.client = fake_client

    result = await provider.embed_query("O que é Python?")

    assert result == [0.1, 0.2, 0.3]


@pytest.mark.asyncio
async def test_gemini_empty_documents(fake_client):

    provider = GeminiEmbeddings(
        api_key="test-key",
        model="test-model"
    )

    provider.client = fake_client

    result = await provider.embed_documents([])

    assert result == []
    fake_client.aio.models.embed_content.assert_not_awaited()
