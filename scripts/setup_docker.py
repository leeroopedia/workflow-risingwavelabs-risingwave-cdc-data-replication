#!/usr/bin/env python3
"""
Docker Environment Setup Helper

Starts RisingWave and the selected source database(s) using Docker Compose.

Usage:
    python scripts/setup_docker.py --source mysql
    python scripts/setup_docker.py --source postgres
    python scripts/setup_docker.py --down
    python scripts/setup_docker.py --help
"""

import argparse
import logging
import subprocess
import sys
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

DOCKER_DIR = Path(__file__).resolve().parent.parent / "docker"
BASE_COMPOSE = DOCKER_DIR / "docker-compose.yml"

SOURCE_COMPOSE_MAP = {
    "mysql": DOCKER_DIR / "docker-compose.mysql-cdc.yml",
    "postgres": DOCKER_DIR / "docker-compose.postgres-cdc.yml",
}


def run_cmd(cmd: list, check: bool = True) -> subprocess.CompletedProcess:
    """Run a shell command and log it."""
    logger.info("Running: %s", " ".join(cmd))
    return subprocess.run(cmd, check=check)


def compose_up(source: str) -> None:
    """Start RisingWave and the selected source database."""
    compose_files = ["-f", str(BASE_COMPOSE)]
    if source in SOURCE_COMPOSE_MAP:
        compose_files += ["-f", str(SOURCE_COMPOSE_MAP[source])]
    else:
        logger.error("Unknown source: '%s'. Available: %s", source, list(SOURCE_COMPOSE_MAP.keys()))
        sys.exit(1)

    cmd = ["docker", "compose"] + compose_files + ["up", "-d"]
    run_cmd(cmd)
    logger.info("Services started. RisingWave frontend available at localhost:4566")


def compose_down() -> None:
    """Stop all services and remove volumes."""
    compose_files = ["-f", str(BASE_COMPOSE)]
    for path in SOURCE_COMPOSE_MAP.values():
        if path.exists():
            compose_files += ["-f", str(path)]
    cmd = ["docker", "compose"] + compose_files + ["down", "-v"]
    run_cmd(cmd, check=False)
    logger.info("All services stopped and volumes removed.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--source",
        choices=["mysql", "postgres"],
        help="Source database type to start alongside RisingWave",
    )
    parser.add_argument(
        "--down",
        action="store_true",
        help="Stop all services and remove volumes",
    )
    args = parser.parse_args()

    if args.down:
        compose_down()
    elif args.source:
        compose_up(args.source)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
