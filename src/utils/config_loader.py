"""
Load and merge pipeline configuration from YAML files and environment variables.
"""

import logging
import os
from pathlib import Path
from typing import Any, Dict

import yaml

logger = logging.getLogger(__name__)

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent.parent / "config" / "pipeline_config.yaml"


def load_config(config_path: str = "") -> Dict[str, Any]:
    """
    Load pipeline configuration from a YAML file, with environment variable overrides.

    Environment variable mapping (takes precedence over YAML values):
        RW_HOST          -> risingwave.host
        RW_PORT          -> risingwave.port
        RW_DATABASE      -> risingwave.database
        RW_USER          -> risingwave.user
        MYSQL_HOST       -> sources.mysql.hostname
        MYSQL_PORT       -> sources.mysql.port
        MYSQL_USER       -> sources.mysql.username
        MYSQL_PASSWORD   -> sources.mysql.password
        MYSQL_DATABASE   -> sources.mysql.database
        PG_HOST          -> sources.postgres.hostname
        PG_PORT          -> sources.postgres.port
        PG_USER          -> sources.postgres.username
        PG_PASSWORD      -> sources.postgres.password
        PG_DATABASE      -> sources.postgres.database
        MONGODB_URL      -> sources.mongodb.url
    """
    path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH
    if not path.exists():
        logger.warning("Config file not found at %s, using defaults.", path)
        return _default_config()

    logger.info("Loading config from %s", path)
    with open(path) as f:
        config: Dict[str, Any] = yaml.safe_load(f) or {}

    _apply_env_overrides(config)
    return config


def _default_config() -> Dict[str, Any]:
    return {
        "risingwave": {
            "host": "localhost",
            "port": 4566,
            "database": "dev",
            "user": "root",
        },
        "sources": {
            "mysql": {"enabled": False},
            "postgres": {"enabled": False},
            "mongodb": {"enabled": False},
        },
        "transformations": [],
        "sinks": {},
        "docker": {
            "risingwave_image": "risingwavelabs/risingwave:v2.7.1",
        },
    }


def _apply_env_overrides(config: Dict[str, Any]) -> None:
    """Apply environment variable overrides to the config dict."""
    env_map = {
        "RW_HOST": ("risingwave", "host"),
        "RW_PORT": ("risingwave", "port"),
        "RW_DATABASE": ("risingwave", "database"),
        "RW_USER": ("risingwave", "user"),
        "MYSQL_HOST": ("sources", "mysql", "hostname"),
        "MYSQL_PORT": ("sources", "mysql", "port"),
        "MYSQL_USER": ("sources", "mysql", "username"),
        "MYSQL_PASSWORD": ("sources", "mysql", "password"),
        "MYSQL_DATABASE": ("sources", "mysql", "database"),
        "PG_HOST": ("sources", "postgres", "hostname"),
        "PG_PORT": ("sources", "postgres", "port"),
        "PG_USER": ("sources", "postgres", "username"),
        "PG_PASSWORD": ("sources", "postgres", "password"),
        "PG_DATABASE": ("sources", "postgres", "database"),
        "MONGODB_URL": ("sources", "mongodb", "url"),
    }

    for env_var, path in env_map.items():
        value = os.environ.get(env_var)
        if value is not None:
            _set_nested(config, path, value)
            logger.debug("Override from env: %s", env_var)


def _set_nested(d: Dict[str, Any], keys: tuple, value: Any) -> None:
    """Set a value in a nested dict using a tuple of keys."""
    for key in keys[:-1]:
        d = d.setdefault(key, {})
    d[keys[-1]] = value
