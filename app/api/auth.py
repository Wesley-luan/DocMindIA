
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
import jwt
from jwt.exceptions import InvalidTokenError
from datetime import timedelta

from app.services.auth_service import AuthService
from app.database.conversation_db import ConversationDatabase
from app.core.config import settings

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

security = HTTPBearer(auto_error=False)


class RegisterRequest(BaseModel):
    email: str
    password: str = Field(min_length=8)


class LoginRequest(BaseModel):
    email: str
    password: str


class RefreshTokenRequest(BaseModel):
    refresh_token: str


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Autenticação necessária."
        )

    try:
        payload = __import__("jwt").decode(
            credentials.credentials,
            settings.SECRET_KEY,
            algorithms=["HS256"]
        )

        user_id = payload.get("sub")

        if not user_id:
            raise InvalidTokenError()

    except InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Token inválido ou expirado."
        )

    database = ConversationDatabase()

    with database.get_connection() as connection:
        user = connection.execute(
            """
            SELECT id, email, role, is_active
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

    if not user or not user["is_active"]:
        raise HTTPException(
            status_code=401,
            detail="Usuário não encontrado ou inativo."
        )

    return {
        "id": user["id"],
        "email": user["email"],
        "role": user["role"]
    }


@router.post("/register", status_code=201)
def register(request: RegisterRequest):
    auth_service = AuthService()

    try:
        user = auth_service.create_user(
            email=request.email,
            password=request.password
        )

        access_token = auth_service.create_access_token(user)
        refresh_token = auth_service.create_refresh_token(user)

        return {
            "message": "Usuário cadastrado com sucesso.",
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user": user
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@router.post("/login")
def login(request: LoginRequest):
    auth_service = AuthService()

    user = auth_service.authenticate(
        email=request.email,
        password=request.password
    )

    if not user:
        raise HTTPException(
            status_code=401,
            detail="E-mail ou senha inválidos."
        )

    access_token = auth_service.create_access_token(user)
    refresh_token = auth_service.create_refresh_token(user)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user": user
    }


@router.get("/me")
def get_me(user: dict = Depends(get_current_user)):
    return user


@router.post("/refresh")
def refresh_token(request: RefreshTokenRequest):
    """Refresh access token using refresh token."""
    auth_service = AuthService()

    try:
        payload = jwt.decode(
            request.refresh_token,
            settings.SECRET_KEY,
            algorithms=["HS256"]
        )
        user_id = payload.get("sub")
        if not user_id:
            raise InvalidTokenError()
    except InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Refresh token inválido ou expirado."
        )

    database = ConversationDatabase()
    with database.get_connection() as connection:
        user = connection.execute(
            "SELECT id, email, role, is_active FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()

    if not user or not user["is_active"]:
        raise HTTPException(
            status_code=401,
            detail="Usuário não encontrado ou inativo."
        )

    user_dict = {"id": user["id"], "email": user["email"], "role": user["role"]}
    access_token = auth_service.create_access_token(user_dict)
    refresh_token = auth_service.create_refresh_token(user_dict)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }
