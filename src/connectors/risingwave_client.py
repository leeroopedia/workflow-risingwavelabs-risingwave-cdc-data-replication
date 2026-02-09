"""
Client for executing SQL statements against a RisingWave instance via its
PostgreSQL-compatible wire protocol.
"""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import psycopg2

logger = logging.getLogger(__name__)


class RisingWaveClient:
    """Thin wrapper around psycopg2 for talking to RisingWave."""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 4566,
        database: str = "dev",
        user: str = "root",
    ) -> None:
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self._conn: Optional[psycopg2.extensions.connection] = None

    def connect(self) -> None:
        """Open a connection to RisingWave."""
        logger.info("Connecting to RisingWave at %s:%d/%s", self.host, self.port, self.database)
        self._conn = psycopg2.connect(
            host=self.host,
            port=self.port,
            dbname=self.database,
            user=self.user,
        )
        self._conn.autocommit = True
        logger.info("Connected successfully.")

    def close(self) -> None:
        """Close the connection."""
        if self._conn and not self._conn.closed:
            self._conn.close()
            logger.info("Connection closed.")

    @property
    def conn(self) -> psycopg2.extensions.connection:
        if self._conn is None or self._conn.closed:
            self.connect()
        assert self._conn is not None
        return self._conn

    def execute(self, sql: str) -> None:
        """Execute a single SQL statement (no result set expected)."""
        logger.debug("Executing: %s", sql.strip()[:120])
        with self.conn.cursor() as cur:
            cur.execute(sql)

    def execute_file(self, path: str) -> None:
        """Execute all SQL statements in a file, split by semicolons."""
        sql_text = Path(path).read_text()
        statements = [s.strip() for s in sql_text.split(";") if s.strip()]
        for stmt in statements:
            # Skip pure comments
            lines = [l for l in stmt.splitlines() if not l.strip().startswith("--")]
            if not any(lines):
                continue
            logger.info("Executing statement from %s (%d chars)", path, len(stmt))
            self.execute(stmt)

    def query(self, sql: str) -> List[Tuple[Any, ...]]:
        """Execute a query and return all rows."""
        logger.debug("Querying: %s", sql.strip()[:120])
        with self.conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()

    def query_one(self, sql: str) -> Optional[Tuple[Any, ...]]:
        """Execute a query and return the first row, or None."""
        rows = self.query(sql)
        return rows[0] if rows else None

    def table_exists(self, table_name: str) -> bool:
        """Check whether a table or materialized view exists in RisingWave."""
        row = self.query_one(
            f"SELECT COUNT(*) FROM information_schema.tables WHERE table_name = '{table_name}'"
        )
        return row is not None and row[0] > 0

    def get_row_count(self, table_name: str) -> int:
        """Return the number of rows in a table or materialized view."""
        row = self.query_one(f"SELECT COUNT(*) FROM {table_name}")
        return row[0] if row else 0

    def list_sources(self) -> List[Dict[str, Any]]:
        """List all sources registered in RisingWave."""
        rows = self.query("SHOW SOURCES")
        return [{"name": r[0]} for r in rows]

    def list_materialized_views(self) -> List[Dict[str, Any]]:
        """List all materialized views in RisingWave."""
        rows = self.query("SHOW MATERIALIZED VIEWS")
        return [{"name": r[0]} for r in rows]

    def list_sinks(self) -> List[Dict[str, Any]]:
        """List all sinks in RisingWave."""
        rows = self.query("SHOW SINKS")
        return [{"name": r[0]} for r in rows]
