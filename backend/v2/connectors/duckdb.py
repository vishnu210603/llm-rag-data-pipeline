
import os
from pathlib import Path

import duckdb

from backend.v2.config import DUCKDB_PATH
from backend.v2.connectors.base import BaseConnector


class DuckDBConnector(BaseConnector):

    def __init__(self, database_path=None):

        self.database_path = Path(
            database_path or DUCKDB_PATH
        )

        self.memory_limit = os.getenv(
            "DUCKDB_MEMORY_LIMIT",
            "1GB"
        )

        self.threads = os.getenv(
            "DUCKDB_THREADS",
            "2"
        )

    @property
    def name(self):
        return "duckdb"

    @property
    def dialect(self):
        return "duckdb"

    def execute(self, query, params=None, max_rows=1000):

        if not self.database_path.is_file():

            raise RuntimeError(
                "Analytical database unavailable"
            )

        with duckdb.connect(
            str(self.database_path),
            read_only=True,
            config={
                "memory_limit": self.memory_limit,
                "threads": self.threads,
                "enable_external_access": "false",
                "preserve_insertion_order": "false"
            }
        ) as connection:

            if params is None:
                cursor = connection.execute(query)
            else:
                cursor = connection.execute(
                    query, params
                )

            if cursor.description is None:
                return []

            columns = [
                column[0].lower()
                for column in cursor.description
            ]

            rows = cursor.fetchmany(max_rows)

            return [
                dict(zip(columns, row))
                for row in rows
            ]

    def health_check(self):

        self.execute("SELECT 1 AS connected")

        return {
            "source": self.name,
            "status": "connected"
        }

    def discover_schema(self):

        query = """
        SELECT
            table_catalog,
            table_schema,
            table_name,
            column_name,
            data_type,
            is_nullable,
            ordinal_position
        FROM information_schema.columns
        WHERE table_schema NOT IN (
            'information_schema',
            'pg_catalog'
        )
        ORDER BY table_schema, table_name, ordinal_position
        """

        return self.execute(
            query,
            max_rows=10000
        )
