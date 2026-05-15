"""Shared pytest configuration and fixtures."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pytest


@pytest.fixture
def fixtures_dir() -> Path:
    """Path to the test-fixtures directory."""
    return Path(__file__).parent / "fixtures"


@pytest.fixture
def in_memory_db() -> duckdb.DuckDBPyConnection:
    """Fresh in-memory DuckDB connection for each test."""
    con = duckdb.connect(":memory:")
    yield con
    con.close()
