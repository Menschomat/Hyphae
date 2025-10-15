import logging
from pathlib import Path
from typing import Any, Dict

import yaml

CONFIG_FILE = Path("config.yaml")


def load_config(config_file_path: Path = CONFIG_FILE) -> Dict[str, Any]:
    """Loads configuration from config.yaml."""
    if not config_file_path.exists():
        logging.warning(
            f"Configuration file not found at {config_file_path}."
            " Using default settings."
        )
        return {}

    try:
        with open(config_file_path, "r") as f:
            config = yaml.safe_load(f)
        return config if config is not None else {}
    except Exception as e:
        logging.error(
            f"Error loading configuration from {config_file_path}: {e}"
        )
        return {}


def get_repo_path(config_file_path: Path = CONFIG_FILE) -> str:
    """Retrieves the configured repository path."""
    config = load_config(config_file_path)
    # Default to the current working directory if not specified
    return str(config.get("repo_path", Path.cwd().as_posix()))


# Load configuration globally on import
CONFIG = load_config()
