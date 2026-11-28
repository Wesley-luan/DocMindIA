

import chromadb

import re
import unicodedata

from pathlib import Path
from rank_bm25 import BM25Plus

class VectorStore:

    def __init__(
        self,
        persist_directory: str = "chroma_db"
    ):
        self.persist_directory = Path(persist_directory)

        self.persist_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        self.client = chromadb.PersistentClient(
            path=str(self.persist_directory)
        )

    def get_or_create_collection(
        self,
        collection_name: str
    ):
        return self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )

    def add_documents(
        self,
        collection_name: str,
        ids: list[str],
        documents: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict]
    ):

        if not (
            len(ids)
            == len(documents)
            == len(embeddings)
            == len(metadatas)
        ):
            raise ValueError(
                "As listas devem possuir o mesmo tamanho."
            )

        if not ids:
            return

        collection = self.get_or_create_collection(
            collection_name
        )

        collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas
        )

    def replace_document(
            self,
            collection_name: str,
            document_id: str,
            ids: list[str],
            documents: list[str],
            embeddings: list[list[float]],
            metadatas: list[dict]
    ):
        if not document_id:
            raise ValueError("document_id não pode ser vazio.")

        # Primeiro, grava os novos chunks.
        self.add_documents(
            collection_name=collection_name,
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas
        )

        collection = self.get_or_create_collection(
            collection_name
        )

        # Busca os IDs atuais somente deste documento.
        existing = collection.get(
            where={"document_id": document_id},
            include=[]
        )

        new_ids = set(ids)

        # Identifica chunks antigos que não existem mais.
        stale_ids = [
            existing_id
            for existing_id in existing["ids"]
            if existing_id not in new_ids
        ]

        # Remove somente os chunks excedentes.
        if stale_ids:
            collection.delete(ids=stale_ids)

    def search(
            self,
            collection_name: str,
            query_embedding: list[float],
            user_id: str,
            top_k: int = 5,
            document_id: str | None = None,
            query_text: str | None = None
    ) -> dict:

        if not query_embedding:
            raise ValueError("O embedding da consulta está vazio.")

        if not user_id:
            raise ValueError("user_id é obrigatório para realizar a busca.")

        if top_k <= 0:
            raise ValueError("top_k deve ser maior que zero.")

        collection = self.get_or_create_collection(collection_name)

        filters = [{"user_id": user_id}]

        if document_id:
            filters.append({"document_id": document_id})

        where_filter = (
            {"$and": filters}
            if len(filters) > 1
            else filters[0]
        )

        # Recupera somente os chunks pertencentes ao usuário.
        stored = collection.get(
            where=where_filter,
            include=["documents", "metadatas"]
        )

        if not stored["ids"]:
            return {
                "documents": [],
                "metadatas": [],
                "distances": []
            }

        candidates = {}

        for chunk_id, document, metadata in zip(
                stored["ids"],
                stored["documents"],
                stored["metadatas"]
        ):
            candidates[chunk_id] = {
                "document": document,
                "metadata": metadata,
                "distance": None
            }

        # 1. Busca semântica.
        semantic_results = collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k * 3, len(candidates)),
            where=where_filter
        )

        semantic_ids = semantic_results["ids"][0]
        semantic_distances = semantic_results["distances"][0]

        # 2. Busca lexical.
        lexical_ids = []

        if query_text and query_text.strip():

            def tokenize(text: str) -> list[str]:
                normalized = unicodedata.normalize(
                    "NFKD",
                    text.lower()
                )

                normalized = "".join(
                    char for char in normalized
                    if not unicodedata.combining(char)
                )

                return re.findall(
                    r"[a-z0-9]+(?:[./_-][a-z0-9]+)*",
                    normalized
                )

            corpus = [
                tokenize(candidate["document"])
                for candidate in candidates.values()
            ]

            query_tokens = tokenize(query_text)

            if query_tokens and any(corpus):
                bm25 = BM25Plus(corpus)
                scores = bm25.get_scores(query_tokens)

                ranked = sorted(
                    zip(candidates.keys(), scores),
                    key=lambda item: item[1],
                    reverse=True
                )

                lexical_ids = [
                    chunk_id
                    for chunk_id, score in ranked
                    if score > 0
                ][:top_k * 3]

        # 3. Fusão Reciprocal Rank Fusion.
        rrf_scores = {}
        k = 60

        for rank, chunk_id in enumerate(semantic_ids, start=1):
            rrf_scores[chunk_id] = (
                    rrf_scores.get(chunk_id, 0)
                    + 1 / (k + rank)
            )

        for rank, chunk_id in enumerate(lexical_ids, start=1):
            rrf_scores[chunk_id] = (
                    rrf_scores.get(chunk_id, 0)
                    + 2 / (k + rank)
            )

        ranked_ids = sorted(
            rrf_scores,
            key=rrf_scores.get,
            reverse=True
        )[:top_k]

        # 4. Preserva as distâncias semânticas.
        distance_map = dict(
            zip(semantic_ids, semantic_distances)
        )

        return {
            "documents": [
                candidates[chunk_id]["document"]
                for chunk_id in ranked_ids
            ],
            "metadatas": [
                candidates[chunk_id]["metadata"]
                for chunk_id in ranked_ids
            ],
            "distances": [
                distance_map.get(chunk_id)
                for chunk_id in ranked_ids
            ]
        }

    def list_documents(
            self,
            collection_name: str,
            user_id: str
    ) -> list[dict]:

        collection = self.get_or_create_collection(collection_name)

        results = collection.get(
            where={"user_id": user_id},
            include=["metadatas"]
        )

        documents = {}

        for metadata in results["metadatas"]:
            document_id = metadata.get("document_id")

            if not document_id:
                continue

            if document_id not in documents:
                documents[document_id] = {
                    "document_id": document_id,
                    "filename": metadata.get("filename"),
                    "file_type": metadata.get("file_type"),
                    "chunks_count": 0,
                    "pages": set(),
                    "embedding_provider": metadata.get("embedding_provider"),
                    "embedding_model": metadata.get("embedding_model"),
                    "uploaded_at": metadata.get("uploaded_at"),
                }

            documents[document_id]["chunks_count"] += 1

            page = metadata.get("page")
            if page is not None:
                documents[document_id]["pages"].add(page)

        result = []

        for document in documents.values():
            document["pages_count"] = len(document["pages"])
            del document["pages"]
            result.append(document)

        return result

    def delete_collection(
        self,
        collection_name: str
    ):
        self.client.delete_collection(
            name=collection_name
        )

    def delete_document(
            self,
            collection_name: str,
            document_id: str,
            user_id: str
    ) -> int:

        if not document_id:
            raise ValueError("document_id não pode ser vazio.")

        collection = self.get_or_create_collection(collection_name)

        existing = collection.get(
            where={
                "$and": [
                    {"document_id": document_id},
                    {"user_id": user_id}
                ]
            },
            include=[]
        )

        ids = existing["ids"]

        if ids:
            collection.delete(ids=ids)

        return len(ids)

    def find_document(
            self,
            collection_name: str,
            user_id: str,
            file_hash: str | None = None,
            filename: str | None = None
    ) -> dict | None:

        if not file_hash and not filename:
            raise ValueError("Informe o hash ou o nome do arquivo.")

        collection = self.get_or_create_collection(collection_name)

        search_field = "file_hash" if file_hash else "filename"
        search_value = file_hash if file_hash else filename

        results = collection.get(
            where={
                "$and": [
                    {"user_id": user_id},
                    {search_field: search_value}
                ]
            },
            include=["metadatas"]
        )

        if not results["metadatas"]:
            return None

        metadata = results["metadatas"][0]

        return {
            "document_id": metadata.get("document_id"),
            "filename": metadata.get("filename"),
            "file_hash": metadata.get("file_hash"),
        }

    def remove_outdated_document_chunks(
            self,
            collection_name: str,
            document_id: str,
            valid_ids: list[str],
            user_id: str
    ):
        if not user_id:
            raise ValueError("user_id é obrigatório para remover chunks.")

        collection = self.get_or_create_collection(collection_name)

        existing = collection.get(
            where={
                "$and": [
                    {"document_id": document_id},
                    {"user_id": user_id}
                ]
            },
            include=[]
        )

        valid_ids_set = set(valid_ids)

        outdated_ids = [
            chunk_id
            for chunk_id in existing["ids"]
            if chunk_id not in valid_ids_set
        ]

        if outdated_ids:
            collection.delete(ids=outdated_ids)
