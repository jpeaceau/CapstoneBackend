"""Environment and YAML-driven configuration."""

from __future__ import annotations

from pathlib import Path
import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Project-wide configuration, loaded from environment variables and ``.env``."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    master_db_path: Path = Field(default=Path("data/master.duckdb"))
    data_dir: Path = Field(default=Path("data"))
    source_dir: Path = Field(default=Path("data/source"))
    geo_dir: Path = Field(default=Path("data/geo"))
    log_dir: Path = Field(default=Path("logs"))
    log_level: str = Field(default="INFO")

    # Values populated by load_data_sources()
    acma_spectra_url: str = ""
    acma_broadcast_index_url: str = ""
    acnc_register_url: str = ""
    abs_asgs_index_url: str = ""

    coverage_threshold_pct: float = Field(default=20.0)
    conservative_range_multiplier: float = Field(default=0.7)

    def load_data_sources(self, yaml_path: Path = Path("data_sources.yml")):
        """Load external URLs from the YAML configuration file."""
        if not yaml_path.exists():
            return
            
        with open(yaml_path, "r") as f:
            data = yaml.safe_load(f)
            
        if "acma" in data:
            self.acma_spectra_url = data["acma"].get("spectra_url", "")
            self.acma_broadcast_index_url = data["acma"].get("broadcast_index_url", "")
            
        if "acnc" in data:
            self.acnc_register_url = data["acnc"].get("register_url", "")
            
        if "abs" in data:
            self.abs_asgs_index_url = data["abs"].get("asgs_index_url", "")


settings = Settings()
settings.load_data_sources()
