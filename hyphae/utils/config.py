import logging
from pathlib import Path
from typing import Any, Dict

import pygit2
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


def get_fetch_interval(config_file_path: Path = CONFIG_FILE) -> int:
    """Retrieves the configured fetch interval in seconds."""
    config = load_config(config_file_path)
    # Default to 30 seconds if not specified
    return int(config.get("fetch_interval", 30))


def get_git_user_name() -> str:
    """Retrieves the Git user name from global config."""
    try:
        config = pygit2.Config.get_global_config()
        return config["user.name"]
    except (KeyError, pygit2.GitError):
        return "Unknown"


def get_git_user_email() -> str:
    """Retrieves the Git user email from global config."""
    try:
        config = pygit2.Config.get_global_config()
        return config["user.email"]
    except (KeyError, pygit2.GitError):
        return "unknown@hyphae"


# Load configuration globally on import
CONFIG = load_config()
