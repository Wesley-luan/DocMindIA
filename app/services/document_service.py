
import hashlib
import uuid
from datetime import datetime, timezone
from app.services.query_expansion_service import QueryExpansionService
from app.ai.provider_manager import ProviderPair
from app.ai.provider_factory import get_configured_providers
from app.core.config import settings
from app.database.vector_store import VectorStore
from app.services.chucking_service import split_text_into_chunks


def get_embedding_model_name() -> str:
    """Retorna o modelo de embeddings configurado."""

    models = {
        "gemini": settings.GEMINI_EMBEDDING_MODEL,
        "openai": settings.OPENAI_EMBEDDING_MODEL,
        "huggingface": settings.HF_EMBEDDING_MODEL,
    }

    provider = settings.AI_EMBEDDING_PROVIDER

    model = models.get(provider)

    if not model:
        raise ValueError(
            f"Provedor de embeddings não suportado: {provider}"
        )

    return model


def get_embedding_collection_name() -> str:
    """
    Cria um nome de coleção específico para o provedor
    e modelo de embeddings configurados.
    """

    provider = settings.AI_EMBEDDING_PROVIDER
    model = get_embedding_model_name()

    identifier = f"{provider}:{model}"

    model_hash = hashlib.sha256(
        identifier.encode("utf-8")
    ).hexdigest()[:10]

    return f"docmind_{provider}_{model_hash}"


class DocumentService:

    def __init__(
        self,
        vector_store: VectorStore | None = None,
        provider_pair: ProviderPair | None = None,
        collection_name: str | None = None
    ):

        self.vector_store = vector_store or VectorStore()

        self.providers = (
            provider_pair or get_configured_providers()
        )
        self.query_expansion = QueryExpansionService(
            self.providers.llm
        )
        self.collection_name = (
            collection_name or get_embedding_collection_name()
        )

    async def search_documents_fast(
            self,
            query: str,
            user_id: str,
            top_k: int = 5,
            document_id: str | None = None
    ) -> list[dict]:
        """
        Fast search - single query, no expansion, smaller candidate pool.
        """
        if not query.strip():
            raise ValueError("A pergunta não pode estar vazia.")

        if top_k <= 0:
            raise ValueError("top_k deve ser maior que zero.")

        query_embedding = await self.providers.embeddings.embed_query(query)

        candidate_k = top_k * 2  # Reduced from 3x

        results = self.vector_store.search(
            collection_name=self.collection_name,
            query_embedding=query_embedding,
            top_k=candidate_k,
            document_id=document_id,
            query_text=query,
            user_id=user_id
        )

        ranked_chunks = {}
        distance_map = {}

        for rank, (document, metadata, distance) in enumerate(
                zip(
                    results["documents"],
                    results["metadatas"],
                    results["distances"]
                ),
                start=1
        ):
            chunk_key = (
                metadata.get("document_id"),
                metadata.get("chunk_index"),
                metadata.get("page"),
                document
            )

            if chunk_key not in ranked_chunks:
                ranked_chunks[chunk_key] = {
                    "content": document,
                    "metadata": metadata
                }

            if distance is not None:
                previous_distance = distance_map.get(chunk_key)

                if (
                        previous_distance is None
                        or distance < previous_distance
                ):
                    distance_map[chunk_key] = distance

        ranked_keys = sorted(
            ranked_chunks,
            key=lambda k: distance_map.get(k, float('inf'))
        )[:top_k]

        return [
            {
                "content": ranked_chunks[key]["content"],
                "metadata": ranked_chunks[key]["metadata"],
                "distance": distance_map.get(key)
            }
            for key in ranked_keys
        ]

    async def ingest_document(
            self,
            pages: list[dict],
            filename: str,
            document_id: str | None = None,
            file_hash: str | None = None,
            user_id: str | None = None,
            file_type: str | None = None
    ) -> dict:
        """
        Divide o documento em chunks, gera embeddings
        e armazena os vetores no ChromaDB.
        """
        if not user_id:
            raise ValueError("user_id é obrigatório para indexar documentos.")

        chunks = split_text_into_chunks(pages)

        if not chunks:
            raise ValueError(
                "O documento não possui conteúdo para indexação."
            )

        texts = [
            chunk["content"]
            for chunk in chunks
        ]

        embeddings = await self.providers.embeddings.embed_documents(
            texts
        )

        if len(embeddings) != len(chunks):
            raise ValueError(
                "A quantidade de embeddings retornada "
                "não corresponde à quantidade de chunks."
            )

        if any(not embedding for embedding in embeddings):
            raise ValueError(
                "Um ou mais embeddings foram retornados vazios."
            )

        document_id = document_id or uuid.uuid4().hex

        embedding_provider = settings.AI_EMBEDDING_PROVIDER
        embedding_model = get_embedding_model_name()

        ids = []
        metadatas = []

        uploaded_at = datetime.now(timezone.utc).isoformat()

        for index, chunk in enumerate(chunks):

            ids.append(f"{document_id}_{index}")

            metadatas.append({

                "document_id": document_id,
                "user_id": user_id,
                "filename": filename,
                "file_type": file_type,
                "page": chunk["metadata"]["page"],
                "sheet_name": chunk["metadata"].get("sheet_name", chunk["metadata"]["page"]),
                "start_index": chunk["metadata"]["start_index"],
                "end_index": chunk["metadata"]["end_index"],
                "chunk_index": index,
                "embedding_provider": embedding_provider,
                "embedding_model": embedding_model,
                "file_hash": file_hash,
                "uploaded_at": uploaded_at,
            })

        self.vector_store.add_documents(
            collection_name=self.collection_name,
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas
        )

        self.vector_store.remove_outdated_document_chunks(
            collection_name=self.collection_name,
            document_id=document_id,
            valid_ids=ids,
            user_id=user_id
        )

        return {
            "document_id": document_id,
            "filename": filename,
            "chunks_count": len(chunks),
            "collection_name": self.collection_name,
            "embedding_provider": embedding_provider,
            "embedding_model": embedding_model,
        }

    def list_documents(self, user_id: str) -> list[dict]:
        return self.vector_store.list_documents(
            collection_name=self.collection_name,
            user_id=user_id
        )

    def find_document(
            self,
            user_id: str,
            file_hash: str | None = None,
            filename: str | None = None
    ) -> dict | None:
        return self.vector_store.find_document(
            collection_name=self.collection_name,
            user_id=user_id,
            file_hash=file_hash,
            filename=filename
        )

    def delete_document(
            self,
            document_id: str,
            user_id: str
    ) -> int:
        if not document_id:
            raise ValueError("document_id não pode ser vazio.")

        return self.vector_store.delete_document(
            collection_name=self.collection_name,
            document_id=document_id,
            user_id=user_id
        )

    async def search_documents(
            self,
            query: str,
            user_id: str,
            top_k: int = 5,
            document_id: str | None = None
    ) -> list[dict]:
        """
        Recupera evidências utilizando múltiplas consultas
        e combina os resultados por Reciprocal Rank Fusion.
        """

        if not query.strip():
            raise ValueError("A pergunta não pode estar vazia.")

        if top_k <= 0:
            raise ValueError("top_k deve ser maior que zero.")

        # 1. Gera consultas complementares.
        expanded_queries = await self.query_expansion.generate_queries(
            query
        )

        queries = [query] + expanded_queries

        # 2. Recupera candidatos para cada consulta.
        candidate_k = top_k * 3

        ranked_chunks = {}
        rrf_scores = {}
        distance_map = {}

        k = 60

        for search_query in queries:

            query_embedding = (
                await self.providers.embeddings.embed_query(search_query)
            )

            results = self.vector_store.search(
                collection_name=self.collection_name,
                query_embedding=query_embedding,
                top_k=candidate_k,
                document_id=document_id,
                query_text=search_query,
                user_id=user_id
            )

            # 3. Combina os rankings e elimina duplicidades.
            for rank, (document, metadata, distance) in enumerate(
                    zip(
                        results["documents"],
                        results["metadatas"],
                        results["distances"]
                    ),
                    start=1
            ):
                chunk_key = (
                    metadata.get("document_id"),
                    metadata.get("chunk_index"),
                    metadata.get("page"),
                    document
                )

                if chunk_key not in ranked_chunks:
                    ranked_chunks[chunk_key] = {
                        "content": document,
                        "metadata": metadata
                    }

                rrf_scores[chunk_key] = (
                        rrf_scores.get(chunk_key, 0)
                        + 1 / (k + rank)
                )

                if distance is not None:
                    previous_distance = distance_map.get(chunk_key)

                    if (
                            previous_distance is None
                            or distance < previous_distance
                    ):
                        distance_map[chunk_key] = distance

        # 4. Ordena os candidatos pelo RRF global.
        ranked_keys = sorted(
            rrf_scores,
            key=rrf_scores.get,
            reverse=True
        )[:top_k]

        # 5. Retorna os melhores chunks.
        return [
            {
                "content": ranked_chunks[key]["content"],
                "metadata": ranked_chunks[key]["metadata"],
                "distance": distance_map.get(key)
            }
            for key in ranked_keys
        ]

