
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.services.document_service import DocumentService


@pytest.fixture
def service():
    vector_store = MagicMock()

    embeddings = MagicMock()
    embeddings.embed_query = AsyncMock(
        return_value=[0.1, 0.2, 0.3]
    )

    llm = MagicMock()
    llm.generate = AsyncMock(return_value="consulta expandida 1\nconsulta expandida 2")

    providers = MagicMock()
    providers.embeddings = embeddings
    providers.llm = llm

    return DocumentService(
        vector_store=vector_store,
        provider_pair=providers,
        collection_name="test_collection"
    )


@pytest.mark.asyncio
async def test_search_documents_success(service):

    service.vector_store.search.return_value = {
        "documents": ["Conteúdo relevante do PDF."],
        "metadatas": [{
            "document_id": "123",
            "filename": "documento.pdf",
            "page": 2
        }],
        "distances": [0.15]
    }

    results = await service.search_documents(
        query="Qual é o conteúdo do documento?",
        user_id="user-123"
    )

    assert len(results) == 1
    assert results[0]["content"] == "Conteúdo relevante do PDF."
    assert results[0]["metadata"]["page"] == 2
    assert results[0]["distance"] == 0.15


@pytest.mark.asyncio
async def test_search_documents_empty_query(service):

    with pytest.raises(ValueError):
        await service.search_documents("   ", user_id="user-123")


@pytest.mark.asyncio
async def test_search_documents_invalid_top_k(service):

    with pytest.raises(ValueError):
        await service.search_documents(
            query="Pergunta",
            top_k=0,
            user_id="user-123"
        )


@pytest.mark.asyncio
async def test_search_documents_filters_by_document(service):

    service.vector_store.search.return_value = {
        "documents": [],
        "metadatas": [],
        "distances": []
    }

    await service.search_documents(
        query="Pergunta",
        document_id="document-123",
        user_id="user-123"
    )

    # Query expansion generates 2 extra queries, so 3 total calls
    assert service.vector_store.search.call_count == 3

    # Check the first call was with the original query
    first_call = service.vector_store.search.call_args_list[0]
    assert first_call.kwargs["document_id"] == "document-123"
    assert first_call.kwargs["user_id"] == "user-123"
    assert first_call.kwargs["query_text"] == "Pergunta"