
import sqlite3
from pathlib import Path


DATABASE_PATH = Path("data/conversations.db")


class ConversationDatabase:

    def __init__(self):
        DATABASE_PATH.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.database_path = DATABASE_PATH

        self.initialize()

    def get_connection(self):
        connection = sqlite3.connect(
            self.database_path
        )

        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")

        return connection

    def initialize(self):
        with self.get_connection() as connection:

            # Usuários
            connection.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    password_hash TEXT NOT NULL,
                    name TEXT,
                    role TEXT NOT NULL DEFAULT 'user'
                        CHECK(role IN ('admin', 'user')),
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Uso de tokens (para rate limiting diário)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS token_usage (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    tokens_used INTEGER NOT NULL DEFAULT 0,
                    usage_date DATE NOT NULL DEFAULT (DATE('now')),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    UNIQUE(user_id, usage_date)
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_token_usage_user_date
                ON token_usage(user_id, usage_date)
            """)

            # Conversas
            connection.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT,
                    document_id TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Migração: adiciona user_id sem apagar conversas existentes.
            columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(conversations)"
                ).fetchall()
            }

            if "user_id" not in columns:
                connection.execute("""
                    ALTER TABLE conversations
                    ADD COLUMN user_id TEXT
                    REFERENCES users(id)
                """)

            # Migração: adiciona document_id
            if "document_id" not in columns:
                connection.execute("""
                    ALTER TABLE conversations
                    ADD COLUMN document_id TEXT
                """)

            # Mensagens
            connection.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id)
                    ON DELETE CASCADE
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_messages_conversation
                ON messages(conversation_id, id)
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_conversations_user
                ON conversations(user_id)
            """)

    def create_conversation(
        self,
        conversation_id: str,
        title: str,
        user_id: str | None = None,
        document_id: str | None = None
    ):
        with self.get_connection() as connection:
            connection.execute(
                """
                INSERT INTO conversations (id, title, user_id, document_id)
                VALUES (?, ?, ?, ?)
                """,
                (conversation_id, title, user_id, document_id)
            )

    def save_message(
        self,
        conversation_id: str,
        role: str,
        content: str
    ):
        if role not in ("user", "assistant"):
            raise ValueError("Role de mensagem inválido.")

        with self.get_connection() as connection:
            connection.execute(
                """
                INSERT INTO messages (
                    conversation_id,
                    role,
                    content
                )
                VALUES (?, ?, ?)
                """,
                (conversation_id, role, content)
            )

            connection.execute(
                """
                UPDATE conversations
                SET updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (conversation_id,)
            )

    def get_history(
            self,
            conversation_id: str,
            user_id: str,
            limit: int = 20
    ) -> list[dict]:

        with self.get_connection() as connection:
            rows = connection.execute(
                """
                SELECT m.role, m.content
                FROM messages m
                INNER JOIN conversations c
                    ON c.id = m.conversation_id
                WHERE c.id = ?
                  AND c.user_id = ?
                ORDER BY m.id DESC
                LIMIT ?
                """,
                (conversation_id, user_id, limit)
            ).fetchall()

        return [
            {
                "role": row["role"],
                "content": row["content"]
            }
            for row in reversed(rows)
        ]

    def conversation_exists(
            self,
            conversation_id: str,
            user_id: str
    ) -> bool:

        with self.get_connection() as connection:
            row = connection.execute(
                """
                SELECT 1
                FROM conversations
                WHERE id = ?
                  AND user_id = ?
                """,
                (conversation_id, user_id)
            ).fetchone()

        return row is not None

    def list_conversations(
            self,
            user_id: str,
            document_id: str | None = None
    ) -> list[dict]:
        """Lista conversas do usuário, opcionalmente filtradas por documento."""
        with self.get_connection() as connection:
            if document_id:
                rows = connection.execute(
                    """
                    SELECT id, title, document_id, created_at, updated_at
                    FROM conversations
                    WHERE user_id = ?
                      AND document_id = ?
                    ORDER BY updated_at DESC
                    """,
                    (user_id, document_id)
                ).fetchall()
            else:
                rows = connection.execute(
                    """
                    SELECT id, title, document_id, created_at, updated_at
                    FROM conversations
                    WHERE user_id = ?
                    ORDER BY updated_at DESC
                    """,
                    (user_id,)
                ).fetchall()

        return [
            {
                "conversation_id": row["id"],
                "title": row["title"],
                "document_id": row["document_id"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"]
            }
            for row in rows
        ]

    # === Token Usage Tracking ===

    def get_daily_token_usage(self, user_id: str, date: str | None = None) -> int:
        """Retorna tokens usados no dia (padrão: hoje)."""
        if date is None:
            date = "DATE('now')"
        else:
            date = f"'{date}'"

        with self.get_connection() as connection:
            row = connection.execute(
                f"""
                SELECT tokens_used
                FROM token_usage
                WHERE user_id = ?
                  AND usage_date = {date}
                """,
                (user_id,)
            ).fetchone()

        return row["tokens_used"] if row else 0

    def add_token_usage(self, user_id: str, tokens: int) -> int:
        """Adiciona tokens ao uso diário. Retorna total do dia."""
        with self.get_connection() as connection:
            # Tenta atualizar
            cursor = connection.execute(
                """
                UPDATE token_usage
                SET tokens_used = tokens_used + ?
                WHERE user_id = ?
                  AND usage_date = DATE('now')
                """,
                (tokens, user_id)
            )

            if cursor.rowcount == 0:
                # Insere novo registro
                connection.execute(
                    """
                    INSERT INTO token_usage (user_id, tokens_used, usage_date)
                    VALUES (?, ?, DATE('now'))
                    """,
                    (user_id, tokens)
                )
                return tokens

            # Retorna total atualizado
            row = connection.execute(
                """
                SELECT tokens_used
                FROM token_usage
                WHERE user_id = ?
                  AND usage_date = DATE('now')
                """,
                (user_id,)
            ).fetchone()

            return row["tokens_used"] if row else tokens

    def check_token_limit(self, user_id: str, daily_limit: int) -> tuple[bool, int, int]:
        """
        Verifica se o usuário pode usar mais tokens.
        Retorna (pode_usar, tokens_usados_hoje, tokens_restantes).
        """
        used_today = self.get_daily_token_usage(user_id)
        remaining = max(0, daily_limit - used_today)
        can_use = used_today < daily_limit
        return (can_use, used_today, remaining)

    # === User Profile ===

    def get_user_profile(self, user_id: str) -> dict | None:
        """Retorna perfil do usuário."""
        with self.get_connection() as connection:
            row = connection.execute(
                """
                SELECT id, email, name, role, is_active, created_at, updated_at
                FROM users
                WHERE id = ?
                """,
                (user_id,)
            ).fetchone()

        if not row:
            return None

        return {
            "id": row["id"],
            "email": row["email"],
            "name": row["name"],
            "role": row["role"],
            "is_active": bool(row["is_active"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"]
        }

    def update_user_profile(self, user_id: str, name: str | None = None, email: str | None = None) -> dict | None:
        """Atualiza perfil do usuário."""
        updates = []
        params = []

        if name is not None:
            updates.append("name = ?")
            params.append(name)

        if email is not None:
            updates.append("email = ?")
            params.append(email)

        if not updates:
            return self.get_user_profile(user_id)

        updates.append("updated_at = CURRENT_TIMESTAMP")
        params.append(user_id)

        with self.get_connection() as connection:
            try:
                connection.execute(
                    f"""
                    UPDATE users
                    SET {', '.join(updates)}
                    WHERE id = ?
                    """,
                    params
                )
            except Exception as error:
                if "UNIQUE constraint failed" in str(error) and email is not None:
                    raise ValueError("Este e-mail já está em uso.")
                raise

        return self.get_user_profile(user_id)

    def delete_message(self, message_id: int, user_id: str) -> bool:
        """Deleta uma mensagem específica pelo ID."""
        with self.get_connection() as connection:
            cursor = connection.execute(
                """
                DELETE FROM messages
                WHERE id = ?
                  AND conversation_id IN (
                    SELECT id FROM conversations WHERE user_id = ?
                  )
                """,
                (message_id, user_id)
            )
            return cursor.rowcount > 0

    def delete_messages(self, message_ids: list[int], user_id: str) -> int:
        """Deleta múltiplas mensagens pelos IDs. Retorna quantas foram deletadas."""
        if not message_ids:
            return 0
        placeholders = ','.join('?' * len(message_ids))
        with self.get_connection() as connection:
            cursor = connection.execute(
                f"""
                DELETE FROM messages
                WHERE id IN ({placeholders})
                  AND conversation_id IN (
                    SELECT id FROM conversations WHERE user_id = ?
                  )
                """,
                (*message_ids, user_id)
            )
            return cursor.rowcount

    def get_messages_with_ids(
            self,
            conversation_id: str,
            user_id: str
    ) -> list[dict]:
        """Retorna mensagens com IDs para permitir deleção."""
        with self.get_connection() as connection:
            rows = connection.execute(
                """
                SELECT m.id, m.role, m.content, m.created_at
                FROM messages m
                INNER JOIN conversations c
                    ON c.id = m.conversation_id
                WHERE c.id = ?
                  AND c.user_id = ?
                ORDER BY m.id ASC
                """,
                (conversation_id, user_id)
            ).fetchall()

        return [
            {
                "id": row["id"],
                "role": row["role"],
                "content": row["content"],
                "created_at": row["created_at"]
            }
            for row in rows
        ]
