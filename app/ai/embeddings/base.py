
from abc import ABC, abstractmethod


class EmbeddingProvider(ABC):
    """
    Interface base para provedores de embeddings.
    """

    @abstractmethod
    async def embed_documents(
        self,
        texts: list[str]
    ) -> list[list[float]]:
        """
        Converte vários textos em vetores.
        """
        pass

    @abstractmethod
    async def embed_query(
        self,
        text: str
    ) -> list[float]:
        """
        Converte uma pergunta em um vetor.
        """
        pass
