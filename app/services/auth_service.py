
import uuid
from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash

from app.database.conversation_db import ConversationDatabase
from app.core.config import settings


class AuthService:

    def __init__(self, database=None):
        self.database = database or ConversationDatabase()
        self.password_hash = PasswordHash.recommended()

    def hash_password(self, password: str) -> str:
        return self.password_hash.hash(password)

    def verify_password(
        self,
        password: str,
        password_hash: str
    ) -> bool:
        return self.password_hash.verify(
            password,
            password_hash
        )

    def create_user(
        self,
        email: str,
        password: str,
        role: str = "user"
    ) -> dict:

        email = email.strip().lower()

        if not email or "@" not in email:
            raise ValueError("E-mail inválido.")

        if len(password) < 8:
            raise ValueError(
                "A senha deve ter pelo menos 8 caracteres."
            )

        if role not in ("admin", "user"):
            raise ValueError("Perfil inválido.")

        user_id = uuid.uuid4().hex
        password_hash = self.hash_password(password)

        try:
            with self.database.get_connection() as connection:
                connection.execute(
                    """
                    INSERT INTO users (
                        id,
                        email,
                        password_hash,
                        role
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    (user_id, email, password_hash, role)
                )
        except Exception as error:
            if "UNIQUE constraint failed" in str(error):
                raise ValueError("Este e-mail já está cadastrado.")

            raise

        return {
            "id": user_id,
            "email": email,
            "role": role
        }

    def authenticate(
        self,
        email: str,
        password: str
    ) -> dict | None:

        with self.database.get_connection() as connection:
            user = connection.execute(
                """
                SELECT id, email, password_hash, role, is_active
                FROM users
                WHERE email = ?
                """,
                (email.strip().lower(),)
            ).fetchone()

        if not user:
            return None

        if not user["is_active"]:
            return None

        if not self.verify_password(
            password,
            user["password_hash"]
        ):
            return None

        return {
            "id": user["id"],
            "email": user["email"],
            "role": user["role"]
        }

    def create_access_token(self, user: dict) -> str:
        expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )

        payload = {
            "sub": user["id"],
            "role": user["role"],
            "type": "access",
            "exp": expires_at
        }

        return jwt.encode(
            payload,
            settings.SECRET_KEY,
            algorithm="HS256"
        )

    def create_refresh_token(self, user: dict) -> str:
        expires_at = datetime.now(timezone.utc) + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )

        payload = {
            "sub": user["id"],
            "role": user["role"],
            "type": "refresh",
            "exp": expires_at
        }

        return jwt.encode(
            payload,
            settings.SECRET_KEY,
            algorithm="HS256"
        )