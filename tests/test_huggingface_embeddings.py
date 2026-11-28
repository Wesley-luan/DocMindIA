
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from app.ai.embeddings.huggingface import HuggingFaceEmbeddings


@pytest.fixture
def fake_model():
    model = MagicMock()

    model.encode.return_value = np.array([
        [0.1, 0.2, 0.3]
    ])

    return model


def test_huggingface_loads_model():
    with patch(
        "app.ai.embeddings.huggingface.SentenceTransformer"
    ) as mock_model:

        HuggingFaceEmbeddings(
            model_name="test-model",
            device="cpu"
        )

        mock_model.assert_called_once_with(
            "test-model",
            device="cpu"
        )


@pytest.mark.asyncio
async def test_embed_documents(fake_model):
    with patch(
        "app.ai.embeddings.huggingface.SentenceTransformer",
        return_value=fake_model
    ):

        provider = HuggingFaceEmbeddings(device="cpu")

        result = await provider.embed_documents([
            "Python é uma linguagem de programação."
        ])

        assert result == [[0.1, 0.2, 0.3]]

        fake_model.encode.assert_called_once()


@pytest.mark.asyncio
async def test_embed_empty_documents(fake_model):
    with patch(
        "app.ai.embeddings.huggingface.SentenceTransformer",
        return_value=fake_model
    ):

        provider = HuggingFaceEmbeddings(device="cpu")

        result = await provider.embed_documents([])

        assert result == []
        fake_model.encode.assert_not_called()


@pytest.mark.asyncio
async def test_embed_query(fake_model):
    fake_model.encode.return_value = np.array([
        0.1, 0.2, 0.3
    ])

    with patch(
        "app.ai.embeddings.huggingface.SentenceTransformer",
        return_value=fake_model
    ):

        provider = HuggingFaceEmbeddings(device="cpu")

        result = await provider.embed_query(
            "O que é Python?"
        )

        assert result == [0.1, 0.2, 0.3]



@pytest.mark.asyncio
async def test_embed_empty_query(fake_model):
    with patch(
        "app.ai.embeddings.huggingface.SentenceTransformer",
        return_value=fake_model
    ):

        provider = HuggingFaceEmbeddings(device="cpu")

        with pytest.raises(
            ValueError,
            match="A consulta não pode estar vazia."
        ):
            await provider.embed_query("   ")
