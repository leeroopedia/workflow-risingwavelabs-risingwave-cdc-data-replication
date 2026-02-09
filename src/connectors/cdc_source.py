"""
Helper functions to generate CDC source table DDL for RisingWave.

Supports mysql-cdc, postgres-cdc, and mongodb-cdc connector types, matching
the RisingWave CREATE TABLE ... WITH (connector = '...-cdc') syntax.
"""

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class Column:
    """A column definition for a CDC source table."""
    name: str
    data_type: str


@dataclass
class CdcTableSpec:
    """Specification for a RisingWave CDC source table."""
    table_name: str
    connector: str  # 'mysql-cdc', 'postgres-cdc', 'mongodb-cdc', 'sqlserver-cdc'
    columns: List[Column]
    primary_key: List[str]
    connection_params: Dict[str, str] = field(default_factory=dict)

    # For shared MySQL CDC source
    from_source: Optional[str] = None
    upstream_table: Optional[str] = None

    def to_sql(self) -> str:
        """Generate the CREATE TABLE DDL statement."""
        col_defs = ",\n    ".join(f"{c.name} {c.data_type}" for c in self.columns)
        pk_clause = f",\n    PRIMARY KEY ({', '.join(self.primary_key)})"

        if self.from_source and self.upstream_table:
            # Shared source syntax: CREATE TABLE ... FROM source TABLE 'db.table'
            return (
                f"CREATE TABLE IF NOT EXISTS {self.table_name} (\n"
                f"    {col_defs}{pk_clause}\n"
                f") FROM {self.from_source} TABLE '{self.upstream_table}';"
            )

        # Standalone syntax: CREATE TABLE ... WITH (connector = '...-cdc', ...)
        with_props = [f"    connector = '{self.connector}'"]
        for key, value in self.connection_params.items():
            with_props.append(f"    {key} = '{value}'")
        with_clause = ",\n".join(with_props)

        return (
            f"CREATE TABLE IF NOT EXISTS {self.table_name} (\n"
            f"    {col_defs}{pk_clause}\n"
            f") WITH (\n"
            f"{with_clause}\n"
            f");"
        )


def mysql_cdc_table(
    table_name: str,
    columns: List[Column],
    primary_key: List[str],
    hostname: str = "mysql",
    port: int = 3306,
    username: str = "root",
    password: str = "123456",
    database: str = "mydb",
    upstream_table: str = "",
    server_id: int = 2,
) -> CdcTableSpec:
    """Create a MySQL CDC table specification."""
    return CdcTableSpec(
        table_name=table_name,
        connector="mysql-cdc",
        columns=columns,
        primary_key=primary_key,
        connection_params={
            "hostname": hostname,
            "port": str(port),
            "username": username,
            "password": password,
            "database.name": database,
            "table.name": upstream_table or table_name,
            "server.id": str(server_id),
        },
    )


def postgres_cdc_table(
    table_name: str,
    columns: List[Column],
    primary_key: List[str],
    hostname: str = "postgres-source",
    port: int = 5432,
    username: str = "myuser",
    password: str = "123456",
    database: str = "mydb",
    schema: str = "public",
    upstream_table: str = "",
    slot_name: str = "",
) -> CdcTableSpec:
    """Create a PostgreSQL CDC table specification."""
    params: Dict[str, str] = {
        "hostname": hostname,
        "port": str(port),
        "username": username,
        "password": password,
        "database.name": database,
        "schema.name": schema,
        "table.name": upstream_table or table_name,
    }
    if slot_name:
        params["slot.name"] = slot_name
    return CdcTableSpec(
        table_name=table_name,
        connector="postgres-cdc",
        columns=columns,
        primary_key=primary_key,
        connection_params=params,
    )


def mongodb_cdc_table(
    table_name: str,
    mongodb_url: str = "mongodb://mongodb:27017/?replicaSet=rs0",
    collection: str = "random_data.*",
) -> CdcTableSpec:
    """Create a MongoDB CDC table specification."""
    return CdcTableSpec(
        table_name=table_name,
        connector="mongodb-cdc",
        columns=[
            Column("_id", "JSONB"),
            Column("payload", "JSONB"),
        ],
        primary_key=["_id"],
        connection_params={
            "mongodb.url": mongodb_url,
            "collection.name": collection,
        },
    )
