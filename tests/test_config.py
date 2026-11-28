
from app.core.config import Settings
import pytest
TEST_SECRET_KEY = "test-secret-key-for-docmind-ai"
def test_settings_without_api_keys():

    config = Settings(
        _env_file=None,
        SECRET_KEY=TEST_SECRET_KEY,
    )

    assert config.GEMINI_API_KEY is None
    assert config.OPENAI_API_KEY is None


def test_settings_with_api_keys():

    config = Settings(
        GEMINI_API_KEY="gemini-test",
        OPENAI_API_KEY="openai-test",
        _env_file=None,
        SECRET_KEY=TEST_SECRET_KEY,
    )

    assert config.GEMINI_API_KEY == "gemini-test"
    assert config.OPENAI_API_KEY == "openai-test"


def test_default_ai_provider_configuration():
    from app.core.config import Settings

    config = Settings(_env_file=None,SECRET_KEY=TEST_SECRET_KEY,)

    assert config.AI_PROVIDER_MODE == "independent"
    assert config.AI_LLM_PROVIDER == "huggingface"
    assert config.AI_EMBEDDING_PROVIDER == "huggingface"


def test_invalid_ai_provider_mode():
    from pydantic import ValidationError
    from app.core.config import Settings

    with pytest.raises(ValidationError):
        Settings(
            AI_PROVIDER_MODE="invalid",
            _env_file=None,
            SECRET_KEY=TEST_SECRET_KEY,
        )