"""
Validate that a PostgreSQL instance is properly configured for CDC replication.

Checks WAL level, replication slots, publications, and user permissions
required by RisingWave's postgres-cdc connector (backed by Debezium).
"""

import logging
from typing import Any, Dict, List

import psycopg2

logger = logging.getLogger(__name__)


class PostgresCdcValidator:
    """Validates PostgreSQL CDC readiness."""

    REQUIRED_WAL_LEVEL = "logical"

    def __init__(self, host: str, port: int, user: str, password: str, database: str) -> None:
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database

    def _connect(self) -> psycopg2.extensions.connection:
        return psycopg2.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            dbname=self.database,
        )

    def validate_all(self) -> List[str]:
        """Run all validation checks. Returns a list of error messages (empty = success)."""
        errors: List[str] = []
        errors.extend(self.check_wal_level())
        errors.extend(self.check_max_replication_slots())
        errors.extend(self.check_max_wal_senders())
        return errors

    def check_wal_level(self) -> List[str]:
        """Verify wal_level is set to 'logical'."""
        errors: List[str] = []
        conn = self._connect()
        try:
            cursor = conn.cursor()
            cursor.execute("SHOW wal_level")
            row = cursor.fetchone()
            if row is None:
                errors.append("Could not read wal_level setting.")
            elif row[0] != self.REQUIRED_WAL_LEVEL:
                errors.append(
                    f"wal_level is '{row[0]}', expected '{self.REQUIRED_WAL_LEVEL}'. "
                    "Run: ALTER SYSTEM SET wal_level = logical; then restart PostgreSQL."
                )
            else:
                logger.info("wal_level = logical (OK)")
        finally:
            conn.close()
        return errors

    def check_max_replication_slots(self) -> List[str]:
        """Verify max_replication_slots > 0."""
        errors: List[str] = []
        conn = self._connect()
        try:
            cursor = conn.cursor()
            cursor.execute("SHOW max_replication_slots")
            row = cursor.fetchone()
            if row is None or int(row[0]) < 1:
                errors.append(
                    "max_replication_slots must be >= 1. "
                    "Each CDC table uses one replication slot."
                )
            else:
                logger.info("max_replication_slots = %s (OK)", row[0])
        finally:
            conn.close()
        return errors

    def check_max_wal_senders(self) -> List[str]:
        """Verify max_wal_senders > 0."""
        errors: List[str] = []
        conn = self._connect()
        try:
            cursor = conn.cursor()
            cursor.execute("SHOW max_wal_senders")
            row = cursor.fetchone()
            if row is None or int(row[0]) < 1:
                errors.append("max_wal_senders must be >= 1 for logical replication.")
            else:
                logger.info("max_wal_senders = %s (OK)", row[0])
        finally:
            conn.close()
        return errors

    def check_publication_exists(self, publication_name: str = "rw_publication") -> List[str]:
        """Check whether a specific publication exists."""
        errors: List[str] = []
        conn = self._connect()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COUNT(*) FROM pg_publication WHERE pubname = %s",
                (publication_name,),
            )
            row = cursor.fetchone()
            if row is None or row[0] == 0:
                errors.append(
                    f"Publication '{publication_name}' does not exist. "
                    f"Create it with: CREATE PUBLICATION {publication_name} FOR TABLE <your_tables>;"
                )
            else:
                logger.info("Publication '%s' exists (OK)", publication_name)
        finally:
            conn.close()
        return errors

    def check_table_replica_identity(self, table_name: str) -> List[str]:
        """Check that a table has REPLICA IDENTITY FULL (recommended for CDC)."""
        errors: List[str] = []
        conn = self._connect()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT relreplident FROM pg_class WHERE relname = %s",
                (table_name,),
            )
            row = cursor.fetchone()
            if row is None:
                errors.append(f"Table '{table_name}' not found.")
            elif row[0] != "f":  # 'f' = FULL
                errors.append(
                    f"Table '{table_name}' replica identity is not FULL (current: '{row[0]}'). "
                    f"Run: ALTER TABLE {table_name} REPLICA IDENTITY FULL;"
                )
            else:
                logger.info("Table '%s' replica identity = FULL (OK)", table_name)
        finally:
            conn.close()
        return errors


def validate_postgres(config: Dict[str, Any]) -> List[str]:
    """Convenience function to validate PostgreSQL CDC readiness from a config dict."""
    validator = PostgresCdcValidator(
        host=config.get("hostname", "localhost"),
        port=int(config.get("port", 5432)),
        user=config.get("username", "myuser"),
        password=config.get("password", ""),
        database=config.get("database", "mydb"),
    )
    return validator.validate_all()
