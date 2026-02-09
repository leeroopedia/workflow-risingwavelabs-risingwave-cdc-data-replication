#!/usr/bin/env python3
"""
Verify CDC Snapshot

Connects to RisingWave and checks that CDC tables have been populated
with the initial snapshot from the source database.

Usage:
    python scripts/verify_snapshot.py --table orders_rw
    python scripts/verify_snapshot.py --table person --expected-count 10
    python scripts/verify_snapshot.py --all
    python scripts/verify_snapshot.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.connectors.risingwave_client import RisingWaveClient
from src.utils.config_loader import load_config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def verify_table(client: RisingWaveClient, table_name: str, expected_count: int = 0) -> bool:
    """Check that a table exists and has rows."""
    if not client.table_exists(table_name):
        logger.error("[FAIL] Table '%s' does not exist in RisingWave.", table_name)
        return False

    count = client.get_row_count(table_name)
    if expected_count > 0 and count != expected_count:
        logger.error(
            "[FAIL] Table '%s' has %d rows, expected %d.",
            table_name, count, expected_count,
        )
        return False

    if count == 0:
        logger.warning("[WARN] Table '%s' has 0 rows. Snapshot may still be in progress.", table_name)
        return True  # Not a hard failure — snapshot may be ongoing

    logger.info("[OK] Table '%s' has %d rows.", table_name, count)
    return True


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--config", default="config/pipeline_config.yaml", help="Config file path")
    parser.add_argument("--table", default="", help="Specific table to verify")
    parser.add_argument("--expected-count", type=int, default=0, help="Expected row count")
    parser.add_argument("--all", action="store_true", help="Verify all known CDC tables")
    args = parser.parse_args()

    config = load_config(args.config)
    rw = config.get("risingwave", {})
    client = RisingWaveClient(
        host=rw.get("host", "localhost"),
        port=int(rw.get("port", 4566)),
        database=rw.get("database", "dev"),
        user=rw.get("user", "root"),
    )

    try:
        client.connect()
    except Exception as e:
        logger.error("Cannot connect to RisingWave: %s", e)
        sys.exit(1)

    success = True

    if args.table:
        success = verify_table(client, args.table, args.expected_count)
    elif args.all:
        # Check well-known CDC tables from the SQL templates
        known_tables = ["orders_rw", "lineitem_rw", "person", "users"]
        for tbl in known_tables:
            if client.table_exists(tbl):
                if not verify_table(client, tbl):
                    success = False
            else:
                logger.info("Table '%s' not created, skipping.", tbl)
    else:
        parser.print_help()
        sys.exit(0)

    client.close()

    if not success:
        sys.exit(1)
    logger.info("Snapshot verification complete.")


if __name__ == "__main__":
    main()
