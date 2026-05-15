"""DuckDB connection helpers."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import duckdb

from cbf_common.config import settings


@contextmanager
def connect(read_only: bool = False) -> Iterator[duckdb.DuckDBPyConnection]:
    """Open a connection to the master DuckDB file.

    The connection is closed when the context exits.
    """
    settings.master_db_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(settings.master_db_path), read_only=read_only)
    try:
        yield con
    finally:
        con.close()


def execute_sql_file(con: duckdb.DuckDBPyConnection, path: Path | str) -> None:
    """Execute a SQL file against the given connection."""
    sql = Path(path).read_text(encoding="utf-8")
    con.execute(sql)


def execute_sql_dir(con: duckdb.DuckDBPyConnection, directory: Path | str) -> None:
    """Execute every ``.sql`` file in ``directory`` in lexical order.

    The numeric file-name prefix convention (``01_*``, ``02_*``) ensures
    correct ordering for DDL.
    """
    files = sorted(Path(directory).glob("*.sql"))
    for f in files:
        execute_sql_file(con, f)
