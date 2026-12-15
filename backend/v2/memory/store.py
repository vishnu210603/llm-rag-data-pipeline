
import json
import sqlite3
import uuid

from contextlib import contextmanager
from datetime import datetime, timezone

from backend.v2.config import DATA_DIR


MEMORY_DB_PATH = DATA_DIR / "conversations.sqlite"


class MemoryStore:

    def __init__(self, db_path=MEMORY_DB_PATH):

        self.db_path = db_path
        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.initialize()

    def now(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    @contextmanager
    def connection(self):

        conn = sqlite3.connect(
            str(self.db_path),
            timeout=10
        )

        conn.row_factory = sqlite3.Row

        try:

            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("PRAGMA busy_timeout = 10000")

            yield conn

            conn.commit()

        except Exception:

            conn.rollback()
            raise

        finally:

            conn.close()

    def initialize(self):

        with self.connection() as conn:

            conn.execute("PRAGMA journal_mode = WAL")

            conn.executescript("""
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    message_id INTEGER PRIMARY KEY
                        AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL
                        CHECK (
                            role IN ('user', 'assistant')
                        ),
                    content TEXT NOT NULL,
                    metadata TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,

                    FOREIGN KEY (session_id)
                        REFERENCES sessions(session_id)
                        ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS
                    idx_messages_session
                ON messages(session_id, message_id);
            """)

    def create_session(self, title="New conversation"):

        session_id = str(uuid.uuid4())
        timestamp = self.now()

        with self.connection() as conn:

            conn.execute("""
                INSERT INTO sessions (
                    session_id,
                    title,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?)
            """, (
                session_id,
                title[:150],
                timestamp,
                timestamp
            ))

        return session_id

    def get_session(self, session_id):

        with self.connection() as conn:

            row = conn.execute("""
                SELECT *
                FROM sessions
                WHERE session_id = ?
            """, (session_id,)).fetchone()

        return dict(row) if row else None

    def list_sessions(self, limit=50):

        limit = max(1, min(int(limit), 100))

        with self.connection() as conn:

            rows = conn.execute("""
                SELECT
                    s.session_id,
                    s.title,
                    s.created_at,
                    s.updated_at,
                    COUNT(m.message_id) AS message_count

                FROM sessions s

                LEFT JOIN messages m
                    ON s.session_id = m.session_id

                GROUP BY s.session_id

                ORDER BY s.updated_at DESC

                LIMIT ?
            """, (limit,)).fetchall()

        return [dict(row) for row in rows]

    def add_message(
        self,
        session_id,
        role,
        content,
        metadata=None
    ):

        if role not in {"user", "assistant"}:

            raise ValueError("Invalid message role")

        if not isinstance(content, str):

            raise ValueError("Content must be text")

        if not content.strip():

            raise ValueError("Message cannot be empty")

        if len(content) > 50000:

            raise ValueError("Message is too long")

        if metadata is not None and not isinstance(
            metadata, dict
        ):

            raise ValueError("Metadata must be a dictionary")

        metadata_json = json.dumps(
            metadata or {},
            default=str,
            ensure_ascii=False
        )

        if len(metadata_json.encode("utf-8")) > 262144:

            raise ValueError("Metadata is too large")

        timestamp = self.now()

        with self.connection() as conn:

            exists = conn.execute("""
                SELECT 1
                FROM sessions
                WHERE session_id = ?
            """, (session_id,)).fetchone()

            if not exists:

                raise ValueError("Session does not exist")

            cursor = conn.execute("""
                INSERT INTO messages (
                    session_id,
                    role,
                    content,
                    metadata,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                session_id,
                role,
                content,
                metadata_json,
                timestamp
            ))

            conn.execute("""
                UPDATE sessions
                SET updated_at = ?
                WHERE session_id = ?
            """, (
                timestamp,
                session_id
            ))

            message_id = cursor.lastrowid

        return message_id

    def get_messages(self, session_id, limit=20):

        limit = max(1, min(int(limit), 100))

        with self.connection() as conn:

            rows = conn.execute("""
                SELECT *
                FROM messages
                WHERE session_id = ?
                ORDER BY message_id DESC
                LIMIT ?
            """, (
                session_id,
                limit
            )).fetchall()

        messages = []

        for row in reversed(rows):

            message = dict(row)

            message["metadata"] = json.loads(
                message["metadata"]
            )

            messages.append(message)

        return messages

    def rename_session(self, session_id, title):

        title = title.strip()

        if not title:

            raise ValueError("Title cannot be empty")

        with self.connection() as conn:

            cursor = conn.execute("""
                UPDATE sessions
                SET title = ?, updated_at = ?
                WHERE session_id = ?
            """, (
                title[:150],
                self.now(),
                session_id
            ))

            return cursor.rowcount > 0

    def clear_session(self, session_id):

        with self.connection() as conn:

            cursor = conn.execute("""
                DELETE FROM messages
                WHERE session_id = ?
            """, (session_id,))

            conn.execute("""
                UPDATE sessions
                SET updated_at = ?
                WHERE session_id = ?
            """, (
                self.now(),
                session_id
            ))

            return cursor.rowcount

    def delete_session(self, session_id):

        with self.connection() as conn:

            cursor = conn.execute("""
                DELETE FROM sessions
                WHERE session_id = ?
            """, (session_id,))

            return cursor.rowcount > 0


memory_store = MemoryStore()
