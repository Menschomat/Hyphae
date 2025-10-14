"""Tests for the main module."""

from hyphae.main import main


def test_main_returns_zero():
    """Test that main function returns 0 (success)."""
    result = main()
    assert result == 0