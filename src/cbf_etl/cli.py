"""Command-line entry point for the ETL orchestrator.

Usage examples
--------------
    cbf-etl all                      # daily default: fetch + conform + mart
    cbf-etl all --skip-fetch         # recompute derived fields without re-fetching
    cbf-etl stage                    # only download + load source data
    cbf-etl conform                  # only run transformations
    cbf-etl mart                     # only rebuild mart tables
    cbf-etl audit                    # data-quality report; no writes
"""

from __future__ import annotations

import typer

from cbf_common.logging_setup import setup_logging

app = typer.Typer(help="CBF master DB ETL orchestrator", add_completion=False)
log = setup_logging("cbf_etl.cli")


@app.command()
def stage(force_fetch: bool = typer.Option(False, help="Re-download even if Last-Modified is unchanged")) -> None:
    """Download source data and load into staging tables."""
    log.info("stage: not yet implemented")
    raise typer.Exit(code=0)


@app.command()
def conform() -> None:
    """Apply conform-layer transformations against staged data."""
    log.info("conform: not yet implemented")
    raise typer.Exit(code=0)


@app.command()
def mart() -> None:
    """Rebuild mart tables from conform layer via atomic swap."""
    log.info("mart: not yet implemented")
    raise typer.Exit(code=0)


@app.command(name="all")
def run_all(
    skip_fetch: bool = typer.Option(False, "--skip-fetch", help="Recompute against existing staging; no download"),
    force_fetch: bool = typer.Option(False, "--force-fetch", help="Re-download even if Last-Modified is unchanged"),
) -> None:
    """Full pipeline: stage + conform + mart."""
    log.info("all (skip_fetch=%s, force_fetch=%s): not yet implemented", skip_fetch, force_fetch)
    raise typer.Exit(code=0)


@app.command()
def audit() -> None:
    """Run data-quality / integrity audit; no writes."""
    log.info("audit: not yet implemented")
    raise typer.Exit(code=0)


def main() -> None:
    """Console-script entry point declared in pyproject.toml."""
    app()


if __name__ == "__main__":
    main()
