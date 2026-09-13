"""Tests for main module."""

from python_13.main import hello


def test_hello():
    """Test hello function."""
    assert hello("World") == "Hello, World!"
