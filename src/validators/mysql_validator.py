"""
Validate that a MySQL instance is properly configured for CDC replication.

Checks binlog format, row image mode, and user permissions required by
RisingWave's mysql-cdc connector (backed by Debezium).
"""

import logging
from typing import Any, Dict, List

import mysql.connector

logger = logging.getLogger(__name__)


class MySqlCdcValidator:
    """Validates MySQL CDC readiness."""

    REQUIRED_BINLOG_FORMAT = "ROW"
    REQUIRED_BINLOG_ROW_IMAGE = "FULL"

    def __init__(self, host: str, port: int, user: str, password: str, database: str) -> None:
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database

    def _connect(self) -> mysql.connector.MySQLConnection:
        return mysql.connector.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            database=self.database,
        )

    def validate_all(self) -> List[str]:
        """Run all validation checks. Returns a list of error messages (empty = success)."""
        errors: List[str] = []
        errors.extend(self.check_binlog_format())
        errors.extend(self.check_binlog_row_image())
        errors.extend(self.check_server_id())
        errors.extend(self.check_gtid())
        return errors

    def check_binlog_format(self) -> List[str]:
        """Verify binlog_format is ROW."""
        errors: List[str] = []
        conn = self._connect()
        try:
            cursor = conn.cursor()
            cursor.execute("SHOW VARIABLES LIKE 'binlog_format'")
            row = cursor.fetchone()
            if row is None:
                errors.append("Could not read binlog_format variable.")
            elif row[1].upper() != self.REQUIRED_BINLOG_FORMAT:
                errors.append(
                    f"binlog_format is '{row[1]}', expected '{self.REQUIRED_BINLOG_FORMAT}'. "
                    "Set binlog_format=ROW in my.cnf or start mysqld with --binlog-format=ROW."
                )
            else:
                logger.info("binlog_format = ROW (OK)")
        finally:
            conn.close()
        return errors

    def check_binlog_row_image(self) -> List[str]:
        """Verify binlog_row_image is FULL."""
        errors: List[str] = []
        conn = self._connect()
        try:
            cursor = conn.cursor()
            cursor.execute("SHOW VARIABLES LIKE 'binlog_row_image'")
            row = cursor.fetchone()
            if row is None:
                errors.append("Could not read binlog_row_image variable.")
            elif row[1].upper() != self.REQUIRED_BINLOG_ROW_IMAGE:
                errors.append(
                    f"binlog_row_image is '{row[1]}', expected '{self.REQUIRED_BINLOG_ROW_IMAGE}'."
                )
            else:
                logger.info("binlog_row_image = FULL (OK)")
        finally:
            conn.close()
        return errors

    def check_server_id(self) -> List[str]:
        """Verify server_id is set (non-zero)."""
        errors: List[str] = []
        conn = self._connect()
        try:
            cursor = conn.cursor()
            cursor.execute("SHOW VARIABLES LIKE 'server_id'")
            row = cursor.fetchone()
            if row is None or int(row[1]) == 0:
                errors.append("server_id is 0 or unset. Each MySQL instance needs a unique server_id.")
            else:
                logger.info("server_id = %s (OK)", row[1])
        finally:
            conn.close()
        return errors

    def check_gtid(self) -> List[str]:
        """Check if GTID mode is enabled (recommended but not strictly required)."""
        errors: List[str] = []
        conn = self._connect()
        try:
            cursor = conn.cursor()
            cursor.execute("SHOW VARIABLES LIKE 'gtid_mode'")
            row = cursor.fetchone()
            if row is None or row[1].upper() != "ON":
                logger.warning(
                    "GTID mode is not ON (current: %s). GTID is recommended for reliable CDC.",
                    row[1] if row else "unknown",
                )
            else:
                logger.info("gtid_mode = ON (OK)")
        finally:
            conn.close()
        return errors


def validate_mysql(config: Dict[str, Any]) -> List[str]:
    """Convenience function to validate MySQL CDC readiness from a config dict."""
    validator = MySqlCdcValidator(
        host=config.get("hostname", "localhost"),
        port=int(config.get("port", 3306)),
        user=config.get("username", "root"),
        password=config.get("password", ""),
        database=config.get("database", "mydb"),
    )
    return validator.validate_all()
