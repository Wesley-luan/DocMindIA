
import asyncio
import torch

from sentence_transformers import SentenceTransformer

from app.ai.embeddings.base import EmbeddingProvider
from app.core.config import settings


class HuggingFaceEmbeddings(EmbeddingProvider):

    def __init__(
        self,
        model_name: str | None = None,
        device: str | None = None
    ):
        self.model_name = model_name or settings.HF_EMBEDDING_MODEL

        self.device = device or (
            "cuda" if torch.cuda.is_available() else "cpu"
        )

        self.model = SentenceTransformer(
            self.model_name,
            device=self.device
        )

    async def embed_documents(
        self,
        texts: list[str]
    ) -> list[list[float]]:

        if not texts:
            return []

        embeddings = await asyncio.to_thread(
            self.model.encode,
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False
        )

        return embeddings.tolist()

    async def embed_query(
        self,
        text: str
    ) -> list[float]:

        if not text.strip():
            raise ValueError("A consulta não pode estar vazia.")

        embedding = await asyncio.to_thread(
            self.model.encode,
            text,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False
        )

        return embedding.tolist()
