import pytest
from httpx import AsyncClient
from app.services.auth_service import AuthService


@pytest.fixture
def auth_service():
    return AuthService()


@pytest.fixture
def auth_headers(auth_service):
    token = auth_service.create_access_token({"id": "testuser", "role": "user"})
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_register_user(client: AsyncClient):
    """Test user registration."""
    response = await client.post(
        "/auth/register",
        json={"email": "test@example.com", "password": "senha123"}
    )
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "test@example.com"


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    """Test registration with duplicate email fails."""
    await client.post(
        "/auth/register",
        json={"email": "dup@example.com", "password": "senha123"}
    )
    response = await client.post(
        "/auth/register",
        json={"email": "dup@example.com", "password": "senha123"}
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient):
    """Test successful login."""
    await client.post(
        "/auth/register",
        json={"email": "login@example.com", "password": "senha123"}
    )
    response = await client.post(
        "/auth/login",
        json={"email": "login@example.com", "password": "senha123"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["access_token"] != data["refresh_token"]


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient):
    """Test login with wrong password fails."""
    await client.post(
        "/auth/register",
        json={"email": "wrongpass@example.com", "password": "senha123"}
    )
    response = await client.post(
        "/auth/login",
        json={"email": "wrongpass@example.com", "password": "wrong"}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_token(client: AsyncClient, auth_service):
    """Test token refresh."""
    register_resp = await client.post(
        "/auth/register",
        json={"email": "refresh@example.com", "password": "senha123"}
    )
    refresh_token = register_resp.json()["refresh_token"]

    response = await client.post(
        "/auth/refresh",
        json={"refresh_token": refresh_token}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["access_token"] != data["refresh_token"]


@pytest.mark.asyncio
async def test_refresh_token_invalid(client: AsyncClient):
    """Test refresh with invalid token fails."""
    response = await client.post(
        "/auth/refresh",
        json={"refresh_token": "invalid.token.here"}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_endpoint(client: AsyncClient, auth_service):
    """Test /auth/me returns current user."""
    # Create user first
    user = auth_service.create_user("me@example.com", "senha123")
    token = auth_service.create_access_token(user)
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.get("/auth/me", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == user["id"]
    assert data["role"] == "user"


@pytest.mark.asyncio
async def test_access_token_type(auth_service):
    """Test access token has correct type claim."""
    token = auth_service.create_access_token({"id": "test", "role": "user"})
    import jwt
    payload = jwt.decode(token, options={"verify_signature": False})
    assert payload.get("type") == "access"


@pytest.mark.asyncio
async def test_refresh_token_type(auth_service):
    """Test refresh token has correct type claim."""
    token = auth_service.create_refresh_token({"id": "test", "role": "user"})
    import jwt
    payload = jwt.decode(token, options={"verify_signature": False})
    assert payload.get("type") == "refresh"