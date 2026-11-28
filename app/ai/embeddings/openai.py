
from openai import AsyncOpenAI

from app.ai.embeddings.base import EmbeddingProvider
from app.core.config import settings


class OpenAIEmbeddings(EmbeddingProvider):

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None
    ):
        key = api_key or settings.OPENAI_API_KEY

        if not key:
            raise ValueError("OPENAI_API_KEY não configurada.")

        self.client = AsyncOpenAI(api_key=key)
        self.model = model or settings.OPENAI_EMBEDDING_MODEL

    async def embed_documents(
        self,
        texts: list[str]
    ) -> list[list[float]]:

        if not texts:
            return []

        response = await self.client.embeddings.create(
            model=self.model,
            input=texts
        )

        return [
            item.embedding
            for item in response.data
        ]

    async def embed_query(
        self,
        text: str
    ) -> list[float]:

        response = await self.client.embeddings.create(
            model=self.model,
            input=text
        )

        if not response.data:
            raise RuntimeError("A OpenAI não retornou embeddings.")

        return response.data[0].embedding
