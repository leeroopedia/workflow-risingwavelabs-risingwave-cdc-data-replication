#!/usr/bin/env python3
"""
Source Database Validator

Checks whether a source database (MySQL or PostgreSQL) is properly configured
for Change Data Capture with RisingWave.

Usage:
    python scripts/validate_source.py mysql --host localhost --port 3306 --user root --password 123456
    python scripts/validate_source.py postgres --host localhost --port 5432 --user myuser --password 123456
    python scripts/validate_source.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "source_type",
        choices=["mysql", "postgres"],
        help="Type of source database to validate",
    )
    parser.add_argument("--host", default="localhost", help="Database host (default: localhost)")
    parser.add_argument("--port", type=int, default=0, help="Database port (auto-detected if omitted)")
    parser.add_argument("--user", default="", help="Database user")
    parser.add_argument("--password", default="", help="Database password")
    parser.add_argument("--database", default="mydb", help="Database name (default: mydb)")
    args = parser.parse_args()

    config = {
        "hostname": args.host,
        "port": args.port,
        "username": args.user,
        "password": args.password,
        "database": args.database,
    }

    if args.source_type == "mysql":
        if not args.port:
            config["port"] = 3306
        if not args.user:
            config["username"] = "root"
        from src.validators.mysql_validator import validate_mysql
        errors = validate_mysql(config)
    elif args.source_type == "postgres":
        if not args.port:
            config["port"] = 5432
        if not args.user:
            config["username"] = "myuser"
        from src.validators.postgres_validator import validate_postgres
        errors = validate_postgres(config)
    else:
        logger.error("Unsupported source type: %s", args.source_type)
        sys.exit(1)

    if errors:
        logger.error("Validation FAILED with %d issue(s):", len(errors))
        for i, err in enumerate(errors, 1):
            logger.error("  %d. %s", i, err)
        sys.exit(1)
    else:
        logger.info("Validation PASSED. Source database is ready for CDC.")


if __name__ == "__main__":
    main()
