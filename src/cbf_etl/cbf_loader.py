"""Loader for user-provided CBF Application data."""

import logging
import re
from pathlib import Path
import yaml
from cbf_common.config import settings

log = logging.getLogger(__name__)

def camel_to_snake(name: str) -> str:
    """Convert camelCase or PascalCase to snake_case for database columns."""
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower()

def load_cbf_applications(con):
    """Load CBF Application CSVs using a dynamic field mapping."""
    cbf_dir = settings.source_dir / "cbf_application"
    mapping_file = cbf_dir / "field_mapping.yml"
    
    if not cbf_dir.exists():
        return
        
    csv_files = list(cbf_dir.glob("*.csv"))
    if not csv_files:
        log.info("No CBF Application CSVs found. Skipping CBF load.")
        return

    # Default baseline mapping
    mapping = {
        "applicationId": "applicationId",
        "abn": "abn",
        "applicationApproved": "applicationApproved",
        "fundingAmount": "fundingAmount"
    }

    # Load user mapping if it exists, extending or overriding defaults
    if mapping_file.exists():
        try:
            with open(mapping_file, "r") as f:
                user_mapping = yaml.safe_load(f)
                if user_mapping and isinstance(user_mapping, dict):
                    # Filter user mapping to only allow the specified keys
                    allowed_keys = ["applicationId", "abn", "applicationApproved", "fundingAmount"]
                    mapping = {k: v for k, v in user_mapping.items() if k in allowed_keys}
        except Exception as e:
            log.error(f"Failed to read {mapping_file}: {e}")
            log.warning("Falling back to default field mapping.")

    # Build dynamic SELECT clause
    select_clauses = []
    
    for yaml_key, csv_col in mapping.items():
        safe_csv_col = f'"{csv_col}"'
        
        # Explicit casting for known core fields
        if yaml_key == "applicationId":
            select_clauses.append(f"CAST({safe_csv_col} AS BIGINT) AS application_id")
        elif yaml_key == "abn":
            select_clauses.append(f"CAST({safe_csv_col} AS TEXT) AS abn")
        elif yaml_key == "applicationApproved":
            select_clauses.append(f"CAST({safe_csv_col} AS BOOLEAN) AS application_approved")
        elif yaml_key == "fundingAmount":
            select_clauses.append(f"CAST({safe_csv_col} AS DECIMAL) AS funding_amount")
        else:
            # Dynamic fields: Let DuckDB infer the type via read_csv_auto, 
            # but convert the alias to standard snake_case
            snake_alias = camel_to_snake(yaml_key)
            select_clauses.append(f"{safe_csv_col} AS {snake_alias}")
            
    select_sql = ",\n                ".join(select_clauses)
    
    log.info(f"Loading CBF Applications from {cbf_dir} with {len(mapping)} mapped fields...")
    
    try:
        query = f"""
            CREATE OR REPLACE TABLE conform.cbf_application AS
            SELECT 
                {select_sql}
            FROM read_csv_auto('{cbf_dir}/*.csv', ignore_errors=true);
        """
        con.execute(query)
        log.info("Successfully loaded conform.cbf_application.")
    except Exception as e:
        log.error("Failed to load CBF Application data.")
        log.error("ACTION REQUIRED: Ensure your CSV files contain the exact column headers defined in field_mapping.yml.")
        log.error(f"DuckDB Error detail: {e}")
