from unittest.mock import MagicMock

import pytest

from app.ai.provider_manager import ProviderPair
from app.ai.providers.base import LLMProvider
from app.core.config import settings
from app.database.vector_store import VectorStore
from app.services.document_service import DocumentService

USER_ID = "user_test_123"


class FakeEmbeddings:

    async def embed_documents(self, texts: list[str]):
        return [
            [float(index + 1), 0.5, 0.2]
            for index, _ in enumerate(texts)
        ]

    async def embed_query(self, text: str):
        return [0.1, 0.2, 0.3]


@pytest.fixture
def document_service(tmp_path, monkeypatch):

    monkeypatch.setattr(
        settings,
        "AI_EMBEDDING_PROVIDER",
        "huggingface"
    )

    vector_store = VectorStore(
        persist_directory=str(tmp_path / "chroma_test")
    )

    llm = MagicMock(spec=LLMProvider)
    llm.generate.return_value = ""

    providers = ProviderPair(
        llm=llm,
        embeddings=FakeEmbeddings()
    )

    return DocumentService(
        vector_store=vector_store,
        provider_pair=providers,
        collection_name="test_documents"
    )


@pytest.mark.asyncio
async def test_ingest_document(document_service):

    pages = [
        {
            "page": 1,
            "content": "Python é uma linguagem de programação.",
            "characters": 40
        }
    ]

    result = await document_service.ingest_document(
        pages=pages,
        filename="python.pdf",
        user_id=USER_ID
    )

    assert result["filename"] == "python.pdf"
    assert result["chunks_count"] == 1
    assert result["embedding_provider"] == "huggingface"
    assert result["document_id"]


@pytest.mark.asyncio
async def test_ingest_document_stores_metadata(document_service):

    pages = [
        {
            "page": 1,
            "content": "FastAPI permite criar APIs com Python.",
            "characters": 39
        }
    ]

    result = await document_service.ingest_document(
        pages=pages,
        filename="fastapi.pdf",
        document_id="document_test",
        user_id=USER_ID
    )

    collection = document_service.vector_store.get_or_create_collection(
        result["collection_name"]
    )

    stored = collection.get(
        ids=["document_test_0"],
        include=["documents", "metadatas"]
    )

    assert len(stored["documents"]) == 1
    assert stored["metadatas"][0]["filename"] == "fastapi.pdf"
    assert stored["metadatas"][0]["page"] == 1
    assert stored["metadatas"][0]["document_id"] == "document_test"
    assert stored["metadatas"][0]["user_id"] == USER_ID


@pytest.mark.asyncio
async def test_ingest_empty_document(document_service):

    pages = [
        {
            "page": 1,
            "content": "",
            "characters": 0
        }
    ]

    with pytest.raises(ValueError, match="não possui conteúdo"):
        await document_service.ingest_document(
            pages=pages,
            filename="empty.pdf",
            user_id=USER_ID
        )


def test_list_documents(document_service):

    document_service.vector_store.add_documents(
        collection_name="test_documents",
        ids=["doc_1_0", "doc_1_1", "doc_2_0"],
        documents=[
            "Primeiro trecho.",
            "Segundo trecho.",
            "Outro documento."
        ],
        embeddings=[
            [0.1, 0.2, 0.3],
            [0.2, 0.3, 0.4],
            [0.3, 0.4, 0.5]
        ],
        metadatas=[
            {
                "document_id": "doc_1",
                "filename": "manual.pdf",
                "page": 1,
                "user_id": USER_ID
            },
            {
                "document_id": "doc_1",
                "filename": "manual.pdf",
                "page": 2,
                "user_id": USER_ID
            },
            {
                "document_id": "doc_2",
                "filename": "contrato.pdf",
                "page": 1,
                "user_id": USER_ID
            }
        ]
    )

    documents = document_service.list_documents(user_id=USER_ID)

    assert len(documents) == 2

    manual = next(
        doc for doc in documents
        if doc["document_id"] == "doc_1"
    )

    assert manual["filename"] == "manual.pdf"
    assert manual["chunks_count"] == 2
    assert manual["pages_count"] == 2


def test_delete_document(document_service):

    document_service.vector_store.add_documents(
        collection_name="test_documents",
        ids=["doc_1_0", "doc_1_1", "doc_2_0"],
        documents=[
            "Primeiro trecho.",
            "Segundo trecho.",
            "Outro documento."
        ],
        embeddings=[
            [0.1, 0.2, 0.3],
            [0.2, 0.3, 0.4],
            [0.3, 0.4, 0.5]
        ],
        metadatas=[
            {"document_id": "doc_1", "user_id": USER_ID},
            {"document_id": "doc_1", "user_id": USER_ID},
            {"document_id": "doc_2", "user_id": USER_ID}
        ]
    )

    deleted_count = document_service.delete_document(
        "doc_1",
        user_id=USER_ID
    )

    documents = document_service.list_documents(user_id=USER_ID)

    assert deleted_count == 2
    assert len(documents) == 1
    assert documents[0]["document_id"] == "doc_2"


@pytest.mark.asyncio
async def test_ingest_document_stores_file_hash(document_service):

    pages = [
        {
            "page": 1,
            "content": "Conteúdo de teste para o documento.",
            "characters": 37
        }
    ]

    result = await document_service.ingest_document(
        pages=pages,
        filename="documento.pdf",
        document_id="document_hash_test",
        file_hash="abc123",
        user_id=USER_ID
    )

    collection = document_service.vector_store.get_or_create_collection(
        result["collection_name"]
    )

    stored = collection.get(
        ids=["document_hash_test_0"],
        include=["metadatas"]
    )

    assert stored["metadatas"][0]["file_hash"] == "abc123"
    assert stored["metadatas"][0]["user_id"] == USER_ID


def test_find_document_by_hash(document_service):

    document_service.vector_store.add_documents(
        collection_name="test_documents",
        ids=["doc_hash_0"],
        documents=["Conteúdo de teste."],
        embeddings=[[0.1, 0.2, 0.3]],
        metadatas=[
            {
                "document_id": "doc_hash",
                "filename": "manual.pdf",
                "file_hash": "sha256_123",
                "user_id": USER_ID
            }
        ]
    )

    result = document_service.find_document(
        user_id=USER_ID,
        file_hash="sha256_123"
    )

    assert result["document_id"] == "doc_hash"
    assert result["filename"] == "manual.pdf"
    assert result["file_hash"] == "sha256_123"


def test_find_document_by_filename(document_service):

    document_service.vector_store.add_documents(
        collection_name="test_documents",
        ids=["doc_filename_0"],
        documents=["Conteúdo de teste."],
        embeddings=[[0.1, 0.2, 0.3]],
        metadatas=[
            {
                "document_id": "doc_filename",
                "filename": "contrato.pdf",
                "file_hash": "sha256_456",
                "user_id": USER_ID
            }
        ]
    )

    result = document_service.find_document(
        user_id=USER_ID,
        filename="contrato.pdf"
    )

    assert result["document_id"] == "doc_filename"
    assert result["filename"] == "contrato.pdf"
    assert result["file_hash"] == "sha256_456"


@pytest.mark.asyncio
async def test_replace_document_removes_outdated_chunks(document_service):

    first_pages = [
        {
            "page": 1,
            "content": "Conteúdo inicial do documento. " * 100,
            "characters": 3200
        }
    ]

    first_result = await document_service.ingest_document(
        pages=first_pages,
        filename="manual.pdf",
        document_id="document_replace_test",
        file_hash="hash_old",
        user_id=USER_ID
    )

    second_pages = [
        {
            "page": 1,
            "content": "Conteúdo atualizado do documento.",
            "characters": 35
        }
    ]

    second_result = await document_service.ingest_document(
        pages=second_pages,
        filename="manual.pdf",
        document_id=first_result["document_id"],
        file_hash="hash_new",
        user_id=USER_ID
    )

    collection = document_service.vector_store.get_or_create_collection(
        document_service.collection_name
    )

    stored = collection.get(
        where={
            "$and": [
                {"document_id": "document_replace_test"},
                {"user_id": USER_ID}
            ]
        },
        include=["metadatas"]
    )

    assert second_result["document_id"] == first_result["document_id"]
    assert len(stored["ids"]) == second_result["chunks_count"]
    assert all(
        metadata["file_hash"] == "hash_new"
        for metadata in stored["metadatas"]
    )


@pytest.mark.asyncio
async def test_search_documents_returns_relevant_chunks(document_service):

    pages = [
        {
            "page": 1,
            "content": "Python é uma linguagem de programação.",
            "characters": 40
        },
        {
            "page": 2,
            "content": "FastAPI é um framework para construir APIs com Python.",
            "characters": 58
        }
    ]

    result = await document_service.ingest_document(
        pages=pages,
        filename="manual.pdf",
        document_id="search_test",
        user_id=USER_ID
    )

    results = await document_service.search_documents(
        query="Como construir APIs com FastAPI?",
        user_id=USER_ID,
        top_k=2,
        document_id=result["document_id"]
    )

    assert len(results) > 0
    assert all(
        "content" in chunk and "metadata" in chunk
        for chunk in results
    )
    assert all(
        chunk["metadata"]["document_id"] == "search_test"
        for chunk in results
    )


@pytest.mark.asyncio
async def test_search_documents_recovers_multiple_related_evidences(
    document_service
):

    pages = [
        {
            "page": 1,
            "content": "O contrato estabelece mensalidade de R$ 1.500,00.",
            "characters": 55
        },
        {
            "page": 2,
            "content": "O aditivo contratual registra um desconto de R$ 200,00.",
            "characters": 60
        },
        {
            "page": 3,
            "content": "O valor final após o desconto é de R$ 1.300,00.",
            "characters": 53
        }
    ]

    result = await document_service.ingest_document(
        pages=pages,
        filename="contrato.pdf",
        document_id="evidence_test",
        user_id=USER_ID
    )

    results = await document_service.search_documents(
        query=(
            "Explique como o desconto altera o valor da mensalidade "
            "e qual é o valor final do contrato."
        ),
        user_id=USER_ID,
        top_k=3,
        document_id=result["document_id"]
    )

    contents = " ".join(
        chunk["content"]
        for chunk in results
    )

    assert "1.500,00" in contents
    assert "200,00" in contents
    assert "1.300,00" in contents


def test_user_cannot_access_another_users_documents(document_service):
    other_user_id = "user_test_456"

    document_service.vector_store.add_documents(
        collection_name="test_documents",
        ids=["shared_doc_user_a", "shared_doc_user_b"],
        documents=[
            "Documento privado do usuário A.",
            "Documento privado do usuário B."
        ],
        embeddings=[
            [0.1, 0.2, 0.3],
            [0.3, 0.2, 0.1]
        ],
        metadatas=[
            {
                "document_id": "shared_document",
                "filename": "privado.pdf",
                "file_hash": "hash_user_a",
                "user_id": USER_ID
            },
            {
                "document_id": "shared_document",
                "filename": "privado.pdf",
                "file_hash": "hash_user_b",
                "user_id": other_user_id
            }
        ]
    )

    # Cada usuário deve visualizar somente seu documento.
    user_a_documents = document_service.list_documents(USER_ID)
    user_b_documents = document_service.list_documents(other_user_id)

    assert len(user_a_documents) == 1
    assert len(user_b_documents) == 1

    # O usuário A não pode localizar o documento pelo hash do usuário B.
    result = document_service.find_document(
        user_id=USER_ID,
        file_hash="hash_user_b"
    )

    assert result is None

    # O usuário A não pode excluir os chunks do usuário B.
    deleted_count = document_service.delete_document(
        document_id="shared_document",
        user_id=USER_ID
    )

    assert deleted_count == 1

    # O documento do usuário B precisa continuar intacto.
    remaining = document_service.list_documents(other_user_id)

    assert len(remaining) == 1
    assert remaining[0]["document_id"] == "shared_document"

    result = document_service.find_document(
        user_id=other_user_id,
        file_hash="hash_user_b"
    )

    assert result is not None