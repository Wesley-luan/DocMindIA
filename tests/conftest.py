import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.database.conversation_db import ConversationDatabase


@pytest_asyncio.fixture
async def client():
    # Use test database
    import app.database.conversation_db as db_module
    from pathlib import Path
    original_path = db_module.DATABASE_PATH
    test_path = Path("data/test_conversations.db")

    # Clean up any existing test db
    if test_path.exists():
        try:
            test_path.unlink()
        except Exception:
            pass

    db_module.DATABASE_PATH = test_path

    # Initialize database
    db = ConversationDatabase()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac

    # Cleanup
    db_module.DATABASE_PATH = original_path
    if test_path.exists():
        try:
            test_path.unlink()
        except Exception:
            pass