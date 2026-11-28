
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.ai.providers.openai import OpenAILLM
from app.ai.embeddings.openai import OpenAIEmbeddings
from app.ai.providers.base import LLMResponse


@pytest.fixture
def fake_client():
    return SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=AsyncMock()
            )
        ),
        embeddings=SimpleNamespace(
            create=AsyncMock()
        )
    )


def test_openai_requires_api_key():
    with pytest.raises(ValueError):
        OpenAILLM(api_key="")


def test_openai_embeddings_requires_api_key():
    with pytest.raises(ValueError):
        OpenAIEmbeddings(api_key="")


@pytest.mark.asyncio
async def test_openai_generate(fake_client):

    fake_client.chat.completions.create.return_value = (
        SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="Resposta simulada"),
                    finish_reason="stop"
                )
            ],
            usage=SimpleNamespace(total_tokens=100)
        )
    )

    provider = OpenAILLM(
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
    assert result.finish_reason == "stop"
    fake_client.chat.completions.create.assert_awaited_once()

    request = fake_client.chat.completions.create.await_args

    assert "Python é uma linguagem de programação." in str(request.kwargs["messages"])
    assert "O que é Python?" in str(request.kwargs["messages"])



@pytest.mark.asyncio
async def test_openai_embed_documents(fake_client):

    fake_client.embeddings.create.return_value = (
        SimpleNamespace(
            data=[
                SimpleNamespace(embedding=[0.1, 0.2, 0.3]),
                SimpleNamespace(embedding=[0.4, 0.5, 0.6])
            ]
        )
    )

    provider = OpenAIEmbeddings(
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
async def test_openai_embed_query(fake_client):

    fake_client.embeddings.create.return_value = (
        SimpleNamespace(
            data=[
                SimpleNamespace(embedding=[0.1, 0.2, 0.3])
            ]
        )
    )

    provider = OpenAIEmbeddings(
        api_key="test-key",
        model="test-model"
    )

    provider.client = fake_client

    result = await provider.embed_query("O que é Python?")

    assert result == [0.1, 0.2, 0.3]


@pytest.mark.asyncio
async def test_openai_empty_documents(fake_client):

    provider = OpenAIEmbeddings(
        api_key="test-key",
        model="test-model"
    )

    provider.client = fake_client

    result = await provider.embed_documents([])

    assert result == []

    fake_client.embeddings.create.assert_not_awaited()
