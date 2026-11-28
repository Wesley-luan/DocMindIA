
import uuid

from app.database.conversation_db import ConversationDatabase

from app.services.auth_service import AuthService
from pwdlib import PasswordHash


TEST_USER_ID = "test-user-123"


def setup_module(module):
    """Create test user before running tests."""
    # Clean up any existing test user and create fresh
    db = ConversationDatabase()
    password_hash = PasswordHash.recommended().hash("password123")
    with db.get_connection() as conn:
        # Delete in correct order to avoid FK constraints
        conn.execute("DELETE FROM messages WHERE conversation_id IN (SELECT id FROM conversations WHERE user_id = ?)", (TEST_USER_ID,))
        conn.execute("DELETE FROM conversations WHERE user_id = ?", (TEST_USER_ID,))
        conn.execute("DELETE FROM users WHERE id = ?", (TEST_USER_ID,))
        conn.execute(
            "INSERT INTO users (id, email, password_hash, role) VALUES (?, ?, ?, ?)",
            (TEST_USER_ID, "test@docmind.ai", password_hash, "user")
        )


def test_conversation_creation_and_message_history():
    db = ConversationDatabase()

    conversation_id = str(uuid.uuid4())

    db.create_conversation(
        conversation_id=conversation_id,
        title="Conversa de teste",
        user_id=TEST_USER_ID
    )

    db.save_message(
        conversation_id=conversation_id,
        role="user",
        content="Qual é o assunto do documento?"
    )

    db.save_message(
        conversation_id=conversation_id,
        role="assistant",
        content="O documento aborda um relatório financeiro."
    )

    history = db.get_history(conversation_id, TEST_USER_ID)

    assert len(history) == 2

    assert history[0] == {
        "role": "user",
        "content": "Qual é o assunto do documento?"
    }

    assert history[1] == {
        "role": "assistant",
        "content": "O documento aborda um relatório financeiro."
    }


def test_history_returns_empty_for_new_conversation():
    db = ConversationDatabase()

    history = db.get_history(str(uuid.uuid4()), TEST_USER_ID)

    assert history == []


def test_conversation_exists():
    db = ConversationDatabase()

    conversation_id = str(uuid.uuid4())

    db.create_conversation(
        conversation_id,
        "Conversa de teste",
        user_id=TEST_USER_ID
    )

    assert db.conversation_exists(conversation_id, TEST_USER_ID) is True

    assert db.conversation_exists(
        str(uuid.uuid4()), TEST_USER_ID
    ) is False