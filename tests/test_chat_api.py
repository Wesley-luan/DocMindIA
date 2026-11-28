
from unittest.mock import MagicMock, AsyncMock, patch

from fastapi.testclient import TestClient
from app.api.auth import get_current_user
from app.main import app
from app.database.conversation_db import ConversationDatabase
from app.ai.providers.base import LLMResponse


client = TestClient(app)
TEST_USER = {
    "id": "user_test_123",
    "email": "test@docmind.ai",
    "role": "user"
}

app.dependency_overrides[get_current_user] = lambda: TEST_USER

def test_chat_returns_answer_and_sources(monkeypatch):
    mock_service = MagicMock()

    mock_service.search_documents = AsyncMock(
        return_value=[
            {
                "content": "O contrato possui vigência de 12 meses.",
                "metadata": {
                    "filename": "contrato.pdf",
                    "page": 3,
                    "chunk_index": 0
                },
                "distance": 0.15
            }
        ]
    )

    mock_service.providers.llm.generate = AsyncMock(
        return_value=LLMResponse(
            content="O contrato possui vigência de 12 meses.",
            model="test-model",
            tokens_used=100,
            finish_reason="stop"
        )
    )

    mock_conv_db = MagicMock()
    mock_conv_db.conversation_exists = MagicMock(return_value=False)
    mock_conv_db.get_history = MagicMock(return_value=[])
    mock_conv_db.create_conversation = MagicMock()
    mock_conv_db.save_message = MagicMock()
    mock_conv_db.check_token_limit = MagicMock(return_value=(True, 0, 50000))

    monkeypatch.setattr(
        "app.api.chat.DocumentService",
        lambda: mock_service
    )
    monkeypatch.setattr(
        "app.api.chat.ConversationDatabase",
        lambda: mock_conv_db
    )

    response = client.post(
        "/chat/",
        json={
            "question": "Qual é a vigência do contrato?",
            "document_id": "document_123",
            "top_k": 5
        }
    )

    assert response.status_code == 200

    data = response.json()

    # Answer is cleaned by ResponseEnforcer (no inline citations)
    assert "O contrato possui vigência de 12 meses" in data["answer"]
    # Citations are now in sources array only
    assert data["retrieved_chunks"] == 1
    assert data["sources"][0]["filename"] == "contrato.pdf"
    assert data["sources"][0]["page"] == 3
    assert "grounding" in data
    assert data["grounding"]["confidence_score"] >= 0.0

    mock_service.search_documents.assert_awaited_once()
    mock_service.providers.llm.generate.assert_awaited_once()

    llm_kwargs = mock_service.providers.llm.generate.call_args.kwargs

    assert "SQLAlchemy" not in llm_kwargs["system_prompt"]
    assert "PyMySQL" not in llm_kwargs["system_prompt"]



def test_chat_returns_404_when_no_relevant_chunks(monkeypatch):
    mock_service = MagicMock()

    mock_service.search_documents = AsyncMock(
        return_value=[]
    )

    mock_service.providers.llm.generate = AsyncMock()

    monkeypatch.setattr(
        "app.api.chat.DocumentService",
        lambda: mock_service
    )

    response = client.post(
        "/chat/",
        json={
            "question": "Qual é a vigência do contrato?",
            "document_id": "document_123"
        }
    )

    assert response.status_code == 404

    assert response.json()["detail"] == (
        "Nenhum trecho relevante foi encontrado."
    )

    mock_service.providers.llm.generate.assert_not_awaited()



def test_chat_returns_502_when_llm_fails(monkeypatch):
    mock_service = MagicMock()

    mock_service.search_documents = AsyncMock(
        return_value=[
            {
                "content": "O contrato possui vigência de 12 meses.",
                "metadata": {
                    "filename": "contrato.pdf",
                    "page": 3,
                    "chunk_index": 0
                },
                "distance": 0.15
            }
        ]
    )

    mock_service.providers.llm.generate = AsyncMock(
        side_effect=Exception("Erro interno do provedor")
    )

    monkeypatch.setattr(
        "app.api.chat.DocumentService",
        lambda: mock_service
    )

    response = client.post(
        "/chat/",
        json={
            "question": "Qual é a vigência do contrato?",
            "document_id": "document_123"
        }
    )

    assert response.status_code == 502

    assert response.json()["detail"] == (
        "Não foi possível gerar uma resposta com o provedor LLM."
    )

    mock_service.providers.llm.generate.assert_awaited_once()



def test_chat_rejects_question_with_only_spaces(monkeypatch):
    mock_service = MagicMock()

    mock_service.search_documents = AsyncMock()

    monkeypatch.setattr(
        "app.api.chat.DocumentService",
        lambda: mock_service
    )

    response = client.post(
        "/chat/",
        json={
            "question": "   "
        }
    )

    assert response.status_code == 400

    assert response.json()["detail"] == (
        "A pergunta não pode estar vazia."
    )

    mock_service.search_documents.assert_not_awaited()
