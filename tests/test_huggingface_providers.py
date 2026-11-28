
from unittest.mock import MagicMock, patch

import pytest
import torch

from app.ai.providers.huggingface import HuggingFaceLLM
from app.ai.providers.base import LLMResponse


def test_huggingface_loads_model():

    with (
        patch(
            "app.ai.providers.huggingface.AutoTokenizer.from_pretrained"
        ) as tokenizer_mock,
        patch(
            "app.ai.providers.huggingface.AutoModelForCausalLM.from_pretrained"
        ) as model_mock,
        patch(
            "app.ai.providers.huggingface.torch.cuda.is_available",
            return_value=False
        )
    ):
        llm = HuggingFaceLLM()

    assert llm.device == "cpu"
    assert llm.model_name

    tokenizer_mock.assert_called_once()
    model_mock.assert_called_once()


@pytest.mark.asyncio
async def test_generate_calls_sync_generation():

    with (
        patch(
            "app.ai.providers.huggingface.AutoTokenizer.from_pretrained"
        ),
        patch(
            "app.ai.providers.huggingface.AutoModelForCausalLM.from_pretrained"
        ),
        patch(
            "app.ai.providers.huggingface.torch.cuda.is_available",
            return_value=False
        )
    ):
        llm = HuggingFaceLLM()

    with patch.object(
        llm,
        "_generate_sync",
        return_value=LLMResponse(
            content="Resposta gerada pelo modelo.",
            model="test-model",
            tokens_used=50,
            finish_reason="stop"
        )
    ) as generate_mock:

        response = await llm.generate(
            system_prompt="Você é um assistente.",
            user_prompt="O que é Python?",
            context=["Python é uma linguagem de programação."]
        )

    assert isinstance(response, LLMResponse)
    assert response.content == "Resposta gerada pelo modelo."
    generate_mock.assert_called_once()


def test_generate_sync_returns_decoded_response():

    with (
        patch(
            "app.ai.providers.huggingface.AutoTokenizer.from_pretrained"
        ) as tokenizer_mock,
        patch(
            "app.ai.providers.huggingface.AutoModelForCausalLM.from_pretrained"
        ) as model_mock,
        patch(
            "app.ai.providers.huggingface.torch.cuda.is_available",
            return_value=False
        )
    ):
        llm = HuggingFaceLLM()

    inputs = MagicMock()
    inputs.to.return_value = inputs
    # Mock the input_ids tensor properly
    input_ids = torch.tensor([[1, 2, 3]])
    inputs.__getitem__.return_value = input_ids
    inputs.input_ids = input_ids

    # Generated tokens (output from model.generate)
    generated_tokens = torch.tensor([[1, 2, 3, 4, 5]])  # shape: (1, 5)
    outputs = MagicMock()
    outputs.__getitem__.return_value = generated_tokens

    llm.tokenizer.apply_chat_template.return_value = "prompt"
    llm.tokenizer.return_value = inputs
    llm.model.generate.return_value = outputs
    llm.tokenizer.decode.return_value = "Resposta de teste."

    response = llm._generate_sync(
        system_prompt="Você é um assistente.",
        user_prompt="Explique Python.",
        context=["Python é uma linguagem."]
    )

    assert isinstance(response, LLMResponse)
    assert response.content == "Resposta de teste."
    assert response.model == llm.model_name
    assert response.tokens_used == 5  # len(generated_tokens[0])
    llm.tokenizer.apply_chat_template.assert_called_once()
    llm.model.generate.assert_called_once()
