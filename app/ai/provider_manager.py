
from dataclasses import dataclass
from collections.abc import Callable
from typing import Literal, TypeAlias

from app.ai.providers.base import LLMProvider
from app.ai.embeddings.base import EmbeddingProvider


@dataclass
class ProviderConfiguration:
    mode: Literal["unified", "independent"]
    llm_provider: str
    embedding_provider: str | None = None


@dataclass
class ProviderPair:
    llm: LLMProvider
    embeddings: EmbeddingProvider


LLMSource: TypeAlias = LLMProvider | Callable[[], LLMProvider]

EmbeddingSource: TypeAlias = (
    EmbeddingProvider | Callable[[], EmbeddingProvider]
)


class ProviderManager:

    def __init__(
        self,
        llm_providers: dict[str, LLMSource],
        embedding_providers: dict[str, EmbeddingSource]
    ):
        self.llm_providers = {
            name.lower(): provider
            for name, provider in llm_providers.items()
        }

        self.embedding_providers = {
            name.lower(): provider
            for name, provider in embedding_providers.items()
        }

        self._llm_cache: dict[str, LLMProvider] = {}
        self._embedding_cache: dict[str, EmbeddingProvider] = {}

    def _get_llm(self, name: str) -> LLMProvider:

        if name in self._llm_cache:
            return self._llm_cache[name]

        source = self.llm_providers.get(name)

        if source is None:
            raise ValueError(
                f"Provedor de LLM não encontrado: {name}"
            )

        provider = (
            source if isinstance(source, LLMProvider)
            else source()
        )

        if not isinstance(provider, LLMProvider):
            raise TypeError(
                f"Instância inválida para o provedor LLM: {name}"
            )

        self._llm_cache[name] = provider

        return provider

    def _get_embeddings(self, name: str) -> EmbeddingProvider:

        if name in self._embedding_cache:
            return self._embedding_cache[name]

        source = self.embedding_providers.get(name)

        if source is None:
            raise ValueError(
                f"Provedor de embeddings não encontrado: {name}"
            )

        provider = (
            source if isinstance(source, EmbeddingProvider)
            else source()
        )

        if not isinstance(provider, EmbeddingProvider):
            raise TypeError(
                f"Instância inválida para o provedor de embeddings: {name}"
            )

        self._embedding_cache[name] = provider

        return provider

    def get_providers(
        self,
        configuration: ProviderConfiguration
    ) -> ProviderPair:

        llm_name = configuration.llm_provider.lower()

        if configuration.mode == "unified":
            embedding_name = llm_name

        elif configuration.mode == "independent":

            if not configuration.embedding_provider:
                raise ValueError(
                    "O provedor de embeddings deve ser informado "
                    "no modo independente."
                )

            embedding_name = configuration.embedding_provider.lower()

        else:
            raise ValueError(
                f"Modo de configuração inválido: {configuration.mode}"
            )

        llm = self._get_llm(llm_name)
        embeddings = self._get_embeddings(embedding_name)

        return ProviderPair(
            llm=llm,
            embeddings=embeddings
        )
