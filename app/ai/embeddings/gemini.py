
from google import genai

from app.ai.embeddings.base import EmbeddingProvider
from app.core.config import settings


class GeminiEmbeddings(EmbeddingProvider):

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None
    ):
        key = api_key or settings.GEMINI_API_KEY

        if not key:
            raise ValueError("GEMINI_API_KEY não configurada.")

        self.client = genai.Client(api_key=key)
        self.model = model or settings.GEMINI_EMBEDDING_MODEL

    async def embed_documents(
        self,
        texts: list[str]
    ) -> list[list[float]]:

        if not texts:
            return []

        response = await self.client.aio.models.embed_content(
            model=self.model,
            contents=texts
        )

        return [
            embedding.values
            for embedding in response.embeddings
        ]

    async def embed_query(
        self,
        text: str
    ) -> list[float]:

        response = await self.client.aio.models.embed_content(
            model=self.model,
            contents=text
        )

        if not response.embeddings:
            raise RuntimeError("O Gemini não retornou embeddings.")

        return response.embeddings[0].values
