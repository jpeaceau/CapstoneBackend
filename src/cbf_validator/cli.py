"""Command-line entry point for the CBF applicant validator.

Usage
-----
    cbf-validate input.csv
    cbf-validate input.csv --format json
    cbf-validate lookup ABN
    cbf-validate refresh-acnc
"""

from __future__ import annotations

from pathlib import Path

import typer

from cbf_common.logging_setup import setup_logging

app = typer.Typer(help="CBF applicant validator", add_completion=False)
log = setup_logging("cbf_validator.cli")


@app.command()
def validate(
    input_path: Path = typer.Argument(..., help="CSV of CBF applicants with ABN + call_sign + declared flags"),
    output_format: str = typer.Option("terminal", "--format", help="terminal | json | csv | html"),
) -> None:
    """Cross-check CBF applicant declarations against ACMA and ACNC."""
    log.info("validate %s (format=%s): not yet implemented", input_path, output_format)
    raise typer.Exit(code=0)


@app.command()
def lookup(abn: str = typer.Argument(..., help="11-digit ABN")) -> None:
    """Single-ABN lookup against the master DB; prints the applicant profile."""
    log.info("lookup %s: not yet implemented", abn)
    raise typer.Exit(code=0)


def main() -> None:
    """Console-script entry point declared in pyproject.toml."""
    app()


if __name__ == "__main__":
    main()
