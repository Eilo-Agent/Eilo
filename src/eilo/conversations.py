"""Persistent, session-scoped conversation history."""

import json
import os
import sqlite3
import uuid
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Any, Iterator

_ALLOWED_ROLES = {"user", "assistant", "tool"}


class ConversationStore:
    """Store provider-compatible messages in a local SQLite database."""

    def __init__(self, database_path: str) -> None:
        self.database_path = database_path
        self._uri = database_path == ":memory:"
        self._dsn = (
            f"file:eilo-conversations-{uuid.uuid4().hex}?mode=memory&cache=shared"
            if self._uri
            else database_path
        )
        self._keeper = sqlite3.connect(self._dsn, uri=True) if self._uri else None

        if not self._uri:
            path = Path(database_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            if os.name == "posix":
                if path.is_symlink():
                    raise ValueError("Conversation database path cannot be a symbolic link.")
                try:
                    descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                except FileExistsError:
                    if not path.is_file() or path.is_symlink():
                        raise ValueError(
                            "Conversation database path must be a regular, non-symlink file."
                        )
                    os.chmod(path, 0o600)
                else:
                    os.close(descriptor)

        with self._session() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS conversation_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    message_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_conversation_messages_session_id
                ON conversation_messages(session_id, id)
                """
            )

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._dsn, uri=self._uri)

    @contextmanager
    def _session(self) -> Iterator[sqlite3.Connection]:
        with closing(self._connect()) as connection:
            with connection:
                yield connection

    def close(self) -> None:
        """Release the anchor connection used to keep an in-memory database alive."""
        if self._keeper is not None:
            self._keeper.close()
            self._keeper = None

    @staticmethod
    def _validate_session_id(session_id: str) -> None:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("Session ID cannot be empty.")
        if len(session_id) > 128:
            raise ValueError("Session ID cannot exceed 128 characters.")

    @staticmethod
    def _validate_message(message: dict[str, Any]) -> str:
        if not isinstance(message, dict):
            raise ValueError("Conversation messages must be objects.")
        role = message.get("role")
        if not isinstance(role, str) or role not in _ALLOWED_ROLES:
            raise ValueError("Only user, assistant, and tool messages can be stored.")
        try:
            return json.dumps(message, ensure_ascii=False, separators=(",", ":"))
        except (TypeError, ValueError) as exc:
            raise ValueError("Conversation messages must be JSON serializable.") from exc

    def load(self, session_id: str, limit: int = 100) -> list[dict[str, Any]]:
        """Return the latest messages in chronological order, excluding system prompts."""
        self._validate_session_id(session_id)
        if limit < 1:
            raise ValueError("Message history limit must be at least 1.")
        bounded_limit = min(limit, 1000)
        with self._session() as connection:
            rows = connection.execute(
                """
                SELECT message_json
                FROM conversation_messages
                WHERE session_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (session_id, bounded_limit),
            ).fetchall()
        messages = [json.loads(row[0]) for row in reversed(rows)]
        turn_start = next(
            (index for index, message in enumerate(messages) if message.get("role") == "user"),
            None,
        )
        return messages[turn_start:] if turn_start is not None else []

    def append(
        self, session_id: str, messages: list[dict[str, Any]], keep_last: int = 100
    ) -> None:
        """Append messages atomically and prune history to the requested bound."""
        self._validate_session_id(session_id)
        if keep_last < 1:
            raise ValueError("Message history limit must be at least 1.")
        if not messages:
            return

        serialized = [self._validate_message(message) for message in messages]
        bounded_limit = min(keep_last, 1000)
        with self._session() as connection:
            connection.executemany(
                "INSERT INTO conversation_messages(session_id, message_json) VALUES (?, ?)",
                [(session_id, message) for message in serialized],
            )
            connection.execute(
                """
                DELETE FROM conversation_messages
                WHERE session_id = ?
                  AND id NOT IN (
                      SELECT id FROM conversation_messages
                      WHERE session_id = ?
                      ORDER BY id DESC
                      LIMIT ?
                  )
                """,
                (session_id, session_id, bounded_limit),
            )
