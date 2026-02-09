"""Unit tests for CDC source DDL generation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.connectors.cdc_source import (
    Column,
    CdcTableSpec,
    mongodb_cdc_table,
    mysql_cdc_table,
    postgres_cdc_table,
)


def test_mysql_cdc_table_standalone_ddl():
    """Test standalone MySQL CDC table DDL generation."""
    spec = mysql_cdc_table(
        table_name="orders_rw",
        columns=[
            Column("order_id", "INT"),
            Column("customer_name", "VARCHAR"),
        ],
        primary_key=["order_id"],
        hostname="mysql-host",
        port=3306,
        username="root",
        password="secret",
        database="mydb",
        upstream_table="orders",
        server_id=5,
    )
    ddl = spec.to_sql()
    assert "CREATE TABLE IF NOT EXISTS orders_rw" in ddl
    assert "connector = 'mysql-cdc'" in ddl
    assert "hostname = 'mysql-host'" in ddl
    assert "server.id = '5'" in ddl
    assert "PRIMARY KEY (order_id)" in ddl


def test_mysql_cdc_table_shared_source_ddl():
    """Test shared-source MySQL CDC table DDL generation."""
    spec = CdcTableSpec(
        table_name="lineitem_rw",
        connector="mysql-cdc",
        columns=[
            Column("L_ORDERKEY", "BIGINT"),
            Column("L_LINENUMBER", "BIGINT"),
        ],
        primary_key=["L_ORDERKEY", "L_LINENUMBER"],
        from_source="mysql_mydb",
        upstream_table="mydb.lineitem",
    )
    ddl = spec.to_sql()
    assert "FROM mysql_mydb TABLE 'mydb.lineitem'" in ddl
    assert "connector" not in ddl  # No WITH clause for shared source


def test_postgres_cdc_table_ddl():
    """Test PostgreSQL CDC table DDL generation."""
    spec = postgres_cdc_table(
        table_name="person",
        columns=[
            Column('"id"', "INT"),
            Column('"name"', "VARCHAR"),
            Column('"city"', "VARCHAR"),
        ],
        primary_key=['"id"'],
        hostname="pg-host",
        slot_name="person_slot",
    )
    ddl = spec.to_sql()
    assert "connector = 'postgres-cdc'" in ddl
    assert "hostname = 'pg-host'" in ddl
    assert "slot.name = 'person_slot'" in ddl


def test_mongodb_cdc_table_ddl():
    """Test MongoDB CDC table DDL generation."""
    spec = mongodb_cdc_table(
        table_name="users",
        mongodb_url="mongodb://mongo:27017/?replicaSet=rs0",
        collection="mydb.*",
    )
    ddl = spec.to_sql()
    assert "connector = 'mongodb-cdc'" in ddl
    assert "mongodb.url" in ddl
    assert "_id JSONB" in ddl
    assert "payload JSONB" in ddl


def test_config_loader_defaults():
    """Test that config loader returns valid defaults when no file exists."""
    from src.utils.config_loader import load_config
    config = load_config("/nonexistent/path.yaml")
    assert "risingwave" in config
    assert config["risingwave"]["port"] == 4566
    assert config["sources"]["mysql"]["enabled"] is False


if __name__ == "__main__":
    test_mysql_cdc_table_standalone_ddl()
    test_mysql_cdc_table_shared_source_ddl()
    test_postgres_cdc_table_ddl()
    test_mongodb_cdc_table_ddl()
    test_config_loader_defaults()
    print("All tests passed.")
