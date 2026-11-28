
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.ai.providers.nvidia import NvidiaLLM
from app.ai.providers.base import LLMResponse


def test_nvidia_initialization():
    with patch("app.ai.providers.nvidia.AsyncOpenAI") as mock_client:
        provider = NvidiaLLM(
            api_key="test-key",
            model="test-model"
        )

        assert provider.model == "test-model"

        mock_client.assert_called_once_with(
            api_key="test-key",
            base_url="https://integrate.api.nvidia.com/v1"
        )


@pytest.mark.asyncio
async def test_nvidia_generate():
    provider = NvidiaLLM(
        api_key="test-key",
        model="test-model"
    )

    mock_response = MagicMock()
    mock_response.choices = [
        MagicMock(
            message=MagicMock(content="Resposta da NVIDIA"),
            finish_reason="stop"
        )
    ]
    mock_response.usage = MagicMock(total_tokens=100)

    provider.client.chat.completions.create = AsyncMock(
        return_value=mock_response
    )

    response = await provider.generate(
        system_prompt="Você é um assistente.",
        user_prompt="O que é RAG?",
        context=["RAG utiliza recuperação de documentos."]
    )

    assert isinstance(response, LLMResponse)
    assert response.content == "Resposta da NVIDIA"
    assert response.model == "test-model"
    assert response.tokens_used == 100
    assert response.finish_reason == "stop"

    provider.client.chat.completions.create.assert_awaited_once()


@pytest.mark.asyncio
async def test_nvidia_empty_response():
    provider = NvidiaLLM(
        api_key="test-key",
        model="test-model"
    )

    mock_response = MagicMock()
    mock_response.choices = [
        MagicMock(message=MagicMock(content=None))
    ]

    provider.client.chat.completions.create = AsyncMock(
        return_value=mock_response
    )

    with pytest.raises(RuntimeError, match="NVIDIA retornou"):
        await provider.generate(
            system_prompt="Sistema",
            user_prompt="Pergunta",
            context=[]
        )
