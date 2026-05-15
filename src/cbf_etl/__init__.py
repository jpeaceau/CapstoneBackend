"""CBF master DB ETL orchestrator.

Sub-packages
------------
- ``stage``: download and load source data into staging tables.
- ``conform``: apply transformations, dedup, joins, derive flags.
- ``mart``: build the final analytical tables via atomic swap.

The CLI entry point (``cbf-etl``) lives in :mod:`cbf_etl.cli`.
"""

__version__ = "0.1.0"
