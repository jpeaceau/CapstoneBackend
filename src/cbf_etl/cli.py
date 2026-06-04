"""Command-line entry point for the ETL orchestrator."""

from __future__ import annotations

import typer

from cbf_common.logging_setup import setup_logging
from cbf_etl.reset_orchestrator import run_reset
from cbf_etl.refresh_orchestrator import run_refresh
from cbf_etl.stage.abs_api import update_abs_catalogue

app = typer.Typer(
    help="ETL Orchestrator - Refresh and Reset Manager",
    add_completion=False,
    no_args_is_help=True,
    rich_markup_mode=None
)

log = None

def initialize():
    """Initialize logging."""
    global log
    if log is None:
        log = setup_logging("etl.cli")

@app.command()
def reset() -> None:
    """Full refresh: Wipe everything and perform a complete fresh reload and join."""
    initialize()
    if not run_reset():
        raise typer.Exit(1)

@app.command()
def refresh(
    force_geo: bool = typer.Option(False, "--force-geo", help="Auto-accept geographical updates without prompting.")
) -> None:
    """Incremental update: Only download new data and perform joins where updates exist."""
    initialize()
    if not run_refresh(force_geo=force_geo):
        raise typer.Exit(1)

@app.command("update-abs-catalogue")
def update_catalogue() -> None:
    """Fetch all available ABS Dataflows and update docs/abs_catalogue.csv."""
    initialize()
    if not update_abs_catalogue():
        raise typer.Exit(1)

def main() -> None:
    app()

if __name__ == "__main__":
    main()
