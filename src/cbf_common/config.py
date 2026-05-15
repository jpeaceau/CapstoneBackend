"""Environment-driven configuration."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Project-wide configuration, loaded from environment variables and ``.env``."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    master_db_path: Path = Field(default=Path("data/master.duckdb"))
    data_dir: Path = Field(default=Path("data"))
    source_dir: Path = Field(default=Path("data/source"))
    geo_dir: Path = Field(default=Path("data/geo"))
    exports_dir: Path = Field(default=Path("data/exports"))
    log_dir: Path = Field(default=Path("logs"))
    log_level: str = Field(default="INFO")

    acma_rrl_url: str = Field(default="https://web.acma.gov.au/rrl/")
    acma_retention_days: int = Field(default=30)

    acnc_register_url: str = Field(default="https://data.gov.au/data/dataset/acnc-register")
    acnc_retention_days: int = Field(default=90)

    asgs_edition: str = Field(default="2021")
    erp_year: int = Field(default=2024)

    coverage_threshold_pct: float = Field(default=20.0)
    conservative_range_multiplier: float = Field(default=0.7)


settings = Settings()  # type: ignore[call-arg]
