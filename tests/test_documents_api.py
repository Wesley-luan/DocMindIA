from unittest.mock import MagicMock, AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_upload_duplicate_document(monkeypatch):
    mock_service = MagicMock()

    mock_service.find_document.return_value = {
        "document_id": "document_existing",
        "filename": "manual.pdf",
        "file_hash": "hash_existing"
    }

    monkeypatch.setattr(
        "app.api.documents.DocumentService",
        lambda: mock_service
    )

    response = client.post(
        "/documents/upload",
        files={
            "file": (
                "manual.pdf",
                b"conteudo do pdf",
                "application/pdf"
            )
        }
    )

    print("RESPONSE:", response.json())
    print("FIND_DOCUMENT CALLS:", mock_service.find_document.call_args_list)

    assert response.status_code == 200
    assert response.json()["document_id"] == "document_existing"
    assert response.json()["status"] == "already_exists"

    mock_service.find_document.assert_called_once()

def test_upload_replaces_document(monkeypatch):
    mock_service = MagicMock()

    mock_service.find_document.side_effect = [
        None,
        {
            "document_id": "document_existing",
            "filename": "manual.pdf",
            "file_hash": "hash_old"
        }
    ]

    mock_service.ingest_document = AsyncMock(
        return_value={
            "document_id": "document_existing",
            "filename": "manual.pdf",
            "chunks_count": 2,
            "collection_name": "test_documents",
            "embedding_provider": "huggingface",
            "embedding_model": "test-model"
        }
    )

    monkeypatch.setattr(
        "app.api.documents.DocumentService",
        lambda: mock_service
    )

    monkeypatch.setattr(
        "app.api.documents.extract_text_from_pdf",
        lambda content: [
            {
                "page": 1,
                "content": "Conteúdo atualizado.",
                "characters": 21
            }
        ]
    )

    response = client.post(
        "/documents/upload",
        files={
            "file": (
                "manual.pdf",
                b"novo conteudo do pdf",
                "application/pdf"
            )
        }
    )
    print("RESPONSE:", response.json())
    print("FIND_DOCUMENT CALLS:", mock_service.find_document.call_args_list)

    assert response.status_code == 200
    assert response.json()["document_id"] == "document_existing"

    kwargs = mock_service.ingest_document.call_args.kwargs

    assert kwargs["document_id"] == "document_existing"
    assert kwargs["filename"] == "manual.pdf"
    assert kwargs["file_hash"]

    mock_service.ingest_document.assert_awaited_once()


def test_upload_new_document(monkeypatch):
    mock_service = MagicMock()

    mock_service.find_document.return_value = None

    mock_service.ingest_document = AsyncMock(
        return_value={
            "document_id": "document_new",
            "filename": "novo.pdf",
            "chunks_count": 2,
            "collection_name": "test_documents",
            "embedding_provider": "huggingface",
            "embedding_model": "test-model"
        }
    )

    monkeypatch.setattr(
        "app.api.documents.DocumentService",
        lambda: mock_service
    )

    monkeypatch.setattr(
        "app.api.documents.extract_text_from_pdf",
        lambda content: [
            {
                "page": 1,
                "content": "Novo documento.",
                "characters": 16
            }
        ]
    )

    response = client.post(
        "/documents/upload",
        files={
            "file": (
                "novo.pdf",
                b"conteudo de um novo pdf",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 200
    assert response.json()["document_id"] == "document_new"
    assert response.json()["status"] == "indexed"

    kwargs = mock_service.ingest_document.call_args.kwargs

    assert kwargs["document_id"] is None
    assert kwargs["filename"] == "novo.pdf"
    assert kwargs["file_hash"]

    mock_service.ingest_document.assert_awaited_once()
