"""Smoke tests confirming the package wiring is intact."""

from __future__ import annotations


def test_cbf_etl_importable() -> None:
    """The ETL package can be imported."""
    import cbf_etl

    assert cbf_etl.__version__


def test_cbf_validator_importable() -> None:
    """The validator package can be imported."""
    import cbf_validator

    assert cbf_validator


def test_cbf_common_importable() -> None:
    """The common utilities package can be imported."""
    import cbf_common

    assert cbf_common.__version__


def test_duckdb_in_memory(in_memory_db) -> None:
    """DuckDB in-memory connection works (fixture sanity check)."""
    result = in_memory_db.execute("SELECT 1 + 1 AS answer").fetchone()
    assert result == (2,)
