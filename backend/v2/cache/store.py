import hashlib
import json
import sqlite3
import time

from contextlib import closing
from pathlib import Path

from backend.v2.config import DATA_DIR


class IntelligenceCache:

    VERSION = "v1"
    DEFAULT_TTL = 3600
    MAX_ENTRIES = 1000
    MAX_PAYLOAD_BYTES = 2_000_000

    def __init__(self, db_path=None):

        self.db_path = Path(
            db_path or DATA_DIR / "intelligence_cache.sqlite"
        )

        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.initialize()

    def connect(self):

        conn = sqlite3.connect(
            str(self.db_path),
            timeout=10
        )

        conn.row_factory = sqlite3.Row

        return conn

    def initialize(self):

        with closing(self.connect()) as conn:

            conn.execute("PRAGMA journal_mode=WAL")

            conn.execute("""
                CREATE TABLE IF NOT EXISTS intelligence_cache (
                    cache_key TEXT PRIMARY KEY,
                    namespace TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    hits INTEGER NOT NULL DEFAULT 0
                )
            """)

            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_cache_expiry
                ON intelligence_cache(expires_at)
            """)

            conn.commit()

    def make_key(
        self,
        namespace,
        question,
        context=None,
        data_version=None
    ):

        content = {
            "version": self.VERSION,
            "namespace": namespace,
            "question": question.strip(),
            "context": context or {},
            "data_version": data_version or "unknown"
        }

        serialized = json.dumps(
            content,
            sort_keys=True,
            ensure_ascii=False,
            default=str
        )

        return hashlib.sha256(
            serialized.encode("utf-8")
        ).hexdigest()

    def get(self, cache_key):

        now = time.time()

        with closing(self.connect()) as conn:

            row = conn.execute("""
                SELECT payload, expires_at
                FROM intelligence_cache
                WHERE cache_key = ?
            """, (cache_key,)).fetchone()

            if row is None:
                return None

            if row["expires_at"] <= now:

                conn.execute("""
                    DELETE FROM intelligence_cache
                    WHERE cache_key = ?
                """, (cache_key,))

                conn.commit()

                return None

            conn.execute("""
                UPDATE intelligence_cache
                SET hits = hits + 1
                WHERE cache_key = ?
            """, (cache_key,))

            conn.commit()

            return json.loads(row["payload"])

    def set(
        self,
        cache_key,
        namespace,
        payload,
        ttl=None
    ):

        ttl = (
            self.DEFAULT_TTL
            if ttl is None
            else int(ttl)
        )

        if ttl <= 0:
            return False

        serialized = json.dumps(
            payload,
            ensure_ascii=False,
            default=str
        )

        if len(serialized.encode("utf-8")) > self.MAX_PAYLOAD_BYTES:
            return False

        now = time.time()

        with closing(self.connect()) as conn:

            conn.execute("""
                INSERT INTO intelligence_cache (
                    cache_key,
                    namespace,
                    payload,
                    created_at,
                    expires_at,
                    hits
                )
                VALUES (?, ?, ?, ?, ?, 0)

                ON CONFLICT(cache_key)
                DO UPDATE SET
                    namespace = excluded.namespace,
                    payload = excluded.payload,
                    created_at = excluded.created_at,
                    expires_at = excluded.expires_at,
                    hits = 0
            """, (
                cache_key,
                namespace,
                serialized,
                now,
                now + ttl
            ))

            conn.execute("""
                DELETE FROM intelligence_cache
                WHERE expires_at <= ?
            """, (now,))

            conn.execute("""
                DELETE FROM intelligence_cache
                WHERE cache_key IN (
                    SELECT cache_key
                    FROM intelligence_cache
                    ORDER BY created_at DESC
                    LIMIT -1 OFFSET ?
                )
            """, (self.MAX_ENTRIES,))

            conn.commit()

        return True

    def clear(self, namespace=None):

        with closing(self.connect()) as conn:

            if namespace:

                cursor = conn.execute("""
                    DELETE FROM intelligence_cache
                    WHERE namespace = ?
                """, (namespace,))

            else:

                cursor = conn.execute("""
                    DELETE FROM intelligence_cache
                """)

            deleted = cursor.rowcount

            conn.commit()

        return deleted

    def stats(self):

        with closing(self.connect()) as conn:

            row = conn.execute("""
                SELECT
                    COUNT(*) AS entries,
                    COALESCE(SUM(hits), 0) AS total_hits,
                    COALESCE(
                        SUM(LENGTH(payload)), 0
                    ) AS payload_size
                FROM intelligence_cache
                WHERE expires_at > ?
            """, (time.time(),)).fetchone()

        return {
            "entries": row["entries"],
            "total_hits": row["total_hits"],
            "payload_size_characters": row["payload_size"]
        }


cache = IntelligenceCache()