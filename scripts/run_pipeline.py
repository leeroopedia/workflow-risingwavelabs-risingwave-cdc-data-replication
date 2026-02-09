#!/usr/bin/env python3
"""
CDC Data Replication Pipeline Runner

Orchestrates the full CDC pipeline: validate source databases, create CDC
source tables in RisingWave, apply transformations, and optionally set up sinks.

Usage:
    python scripts/run_pipeline.py --config config/pipeline_config.yaml
    python scripts/run_pipeline.py --source mysql --config config/pipeline_config.yaml
    python scripts/run_pipeline.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.connectors.risingwave_client import RisingWaveClient
from src.utils.config_loader import load_config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"


def validate_source(source_type: str, config: dict) -> bool:
    """Validate that a source database is CDC-ready."""
    source_config = config.get("sources", {}).get(source_type, {})
    if not source_config.get("enabled", False):
        logger.info("Source '%s' is not enabled, skipping validation.", source_type)
        return True

    logger.info("Validating %s source database...", source_type)
    try:
        if source_type == "mysql":
            from src.validators.mysql_validator import validate_mysql
            errors = validate_mysql(source_config)
        elif source_type == "postgres":
            from src.validators.postgres_validator import validate_postgres
            errors = validate_postgres(source_config)
        else:
            logger.info("No validator for source type '%s', skipping.", source_type)
            return True

        if errors:
            for err in errors:
                logger.error("  [FAIL] %s", err)
            return False
        logger.info("  [OK] %s source validation passed.", source_type)
        return True
    except Exception as e:
        logger.error("  [FAIL] Could not connect to %s: %s", source_type, e)
        return False


def run_sql_file(client: RisingWaveClient, sql_path: Path) -> None:
    """Execute a SQL file against RisingWave."""
    if not sql_path.exists():
        logger.warning("SQL file not found: %s", sql_path)
        return
    logger.info("Executing SQL file: %s", sql_path)
    client.execute_file(str(sql_path))


def run_pipeline(config: dict, source_filter: str = "") -> None:
    """Run the full CDC replication pipeline."""
    rw_config = config.get("risingwave", {})
    client = RisingWaveClient(
        host=rw_config.get("host", "localhost"),
        port=int(rw_config.get("port", 4566)),
        database=rw_config.get("database", "dev"),
        user=rw_config.get("user", "root"),
    )

    sources = config.get("sources", {})
    enabled_sources = [s for s in sources if sources[s].get("enabled", False)]
    if source_filter:
        enabled_sources = [s for s in enabled_sources if s == source_filter]

    if not enabled_sources:
        logger.warning("No enabled sources found. Enable at least one source in the config.")
        return

    # Step 1: Validate source databases
    logger.info("=" * 60)
    logger.info("Step 1: Validating source databases")
    logger.info("=" * 60)
    for source in enabled_sources:
        if not validate_source(source, config):
            logger.error("Source validation failed for '%s'. Fix the issues and retry.", source)
            return

    # Step 2: Connect to RisingWave
    logger.info("=" * 60)
    logger.info("Step 2: Connecting to RisingWave")
    logger.info("=" * 60)
    try:
        client.connect()
    except Exception as e:
        logger.error("Could not connect to RisingWave: %s", e)
        logger.error("Make sure RisingWave is running. Start it with:")
        logger.error("  docker compose -f docker/docker-compose.yml up -d")
        return

    # Step 3: Create CDC source tables
    logger.info("=" * 60)
    logger.info("Step 3: Creating CDC source tables")
    logger.info("=" * 60)
    for source in enabled_sources:
        sql_file = SQL_DIR / source / "create_cdc_table.sql"
        run_sql_file(client, sql_file)

    # Step 4: Verify initial snapshot
    logger.info("=" * 60)
    logger.info("Step 4: Verifying initial data snapshot")
    logger.info("=" * 60)
    existing_sources = client.list_sources()
    logger.info("Registered sources: %s", [s["name"] for s in existing_sources])

    # Step 5: Create materialized views (transformations)
    logger.info("=" * 60)
    logger.info("Step 5: Creating materialized view transformations")
    logger.info("=" * 60)
    mv_file = SQL_DIR / "transformations" / "create_materialized_views.sql"
    run_sql_file(client, mv_file)

    existing_mvs = client.list_materialized_views()
    logger.info("Materialized views: %s", [mv["name"] for mv in existing_mvs])

    # Step 6: (Optional) Create sinks
    sinks_config = config.get("sinks", {})
    any_sink_enabled = any(s.get("enabled", False) for s in sinks_config.values())
    if any_sink_enabled:
        logger.info("=" * 60)
        logger.info("Step 6: Creating downstream sinks")
        logger.info("=" * 60)
        if sinks_config.get("kafka", {}).get("enabled", False):
            run_sql_file(client, SQL_DIR / "sinks" / "create_kafka_sink.sql")
        if sinks_config.get("jdbc", {}).get("enabled", False):
            run_sql_file(client, SQL_DIR / "sinks" / "create_jdbc_sink.sql")
        existing_sinks = client.list_sinks()
        logger.info("Sinks: %s", [s["name"] for s in existing_sinks])
    else:
        logger.info("Step 6: No sinks enabled, skipping downstream delivery.")

    logger.info("=" * 60)
    logger.info("CDC replication pipeline setup complete.")
    logger.info("=" * 60)

    client.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        default="config/pipeline_config.yaml",
        help="Path to pipeline configuration YAML (default: config/pipeline_config.yaml)",
    )
    parser.add_argument(
        "--source",
        default="",
        choices=["mysql", "postgres", "mongodb", ""],
        help="Run pipeline for a specific source only (default: all enabled sources)",
    )
    args = parser.parse_args()

    config = load_config(args.config)
    run_pipeline(config, source_filter=args.source)


if __name__ == "__main__":
    main()
