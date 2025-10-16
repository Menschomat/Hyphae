import importlib
from unittest.mock import MagicMock, patch

import pytest

# Import the module under test
import hyphae.utils.config as config


# Fixture to ensure the global CONFIG is reset before tests that rely on it
@pytest.fixture(autouse=True)
def reset_config(monkeypatch):
    """Clears the global CONFIG variable before each test and reloads the module."""
    # This is necessary because hyphae.utils.config.CONFIG is loaded on import
    monkeypatch.setattr("hyphae.utils.config.CONFIG", None)
    # Reload the module to re-run the global load_config() call
    importlib.reload(config)


@pytest.fixture
def temp_config_file(tmp_path):
    """Fixture to create a temporary config file path."""
    return tmp_path / "test_config.yaml"


# --- Tests for load_config ---


def test_load_config_success(temp_config_file):
    """Test successful loading of a valid config file."""
    yaml_content = "repo_path: /test/repo"
    expected_config = {"repo_path": "/test/repo"}

    temp_config_file.write_text(yaml_content)

    config_data = config.load_config(temp_config_file)
    assert config_data == expected_config


def test_load_config_file_not_found(tmp_path, capsys):
    """Test case where config file does not exist."""
    non_existent_path = tmp_path / "non_existent.yaml"

    config_data = config.load_config(non_existent_path)
    assert config_data == {}

    # Check warning message
    captured = capsys.readouterr()
    assert (
        f"Warning: Configuration file not found at {non_existent_path}"
        in captured.out
    )


def test_load_config_empty_file(temp_config_file):
    """Test case where config file is empty."""
    temp_config_file.write_text("")

    config_data = config.load_config(temp_config_file)
    assert config_data == {}


def test_load_config_parsing_error(temp_config_file, capsys):
    """Test case where config file has invalid YAML content."""
    invalid_yaml = "key: [unclosed_list"

    temp_config_file.write_text(invalid_yaml)

    config_data = config.load_config(temp_config_file)
    assert config_data == {}

    # Check error message
    captured = capsys.readouterr()
    assert (
        f"Error loading configuration from {temp_config_file}" in captured.out
    )


# --- Tests for get_repo_path ---


def test_get_repo_path_configured(temp_config_file):
    """Test retrieving a configured repo path."""
    yaml_content = "repo_path: /custom/path"

    temp_config_file.write_text(yaml_content)

    path = config.get_repo_path(temp_config_file)
    assert path == "/custom/path"


def test_get_repo_path_default(tmp_path, monkeypatch, capsys):
    """Test retrieving default path when config file is missing."""
    non_existent_path = tmp_path / "non_existent.yaml"

    # Mock Path.cwd() to ensure a predictable default value
    mock_cwd = MagicMock()
    mock_cwd.as_posix.return_value = "/default/cwd"
    monkeypatch.setattr("pathlib.Path.cwd", lambda: mock_cwd)

    # Suppress warning output
    with patch("sys.stdout"):
        path = config.get_repo_path(non_existent_path)
        assert path == "/default/cwd"


def test_get_repo_path_key_missing(temp_config_file, monkeypatch):
    """Test retrieving default path when repo_path key is missing."""
    yaml_content = "other_key: value"

    temp_config_file.write_text(yaml_content)

    # Mock Path.cwd()
    mock_cwd = MagicMock()
    mock_cwd.as_posix.return_value = "/default/cwd"
    monkeypatch.setattr("pathlib.Path.cwd", lambda: mock_cwd)

    path = config.get_repo_path(temp_config_file)
    assert path == "/default/cwd"
