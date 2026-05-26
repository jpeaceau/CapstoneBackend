"""Utilities for unzipping and extracting data from ACMA source files."""

import logging
import subprocess
import zipfile
from pathlib import Path
from typing import List

log = logging.getLogger(__name__)

def unzip_file(zip_path: Path, extract_to: Path) -> List[Path]:
    """Unzip a file and return the list of extracted paths."""
    if not zip_path.exists():
        log.error(f"Zip file not found: {zip_path}")
        return []
    
    log.info(f"Unzipping {zip_path} to {extract_to}")
    extract_to.mkdir(parents=True, exist_ok=True)
    
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(extract_to)
    
    extracted_files = list(extract_to.glob("**/*"))
    log.info(f"Extracted {len(extracted_files)} files.")
    return extracted_files

def extract_mdb_tables(mdb_path: Path, output_dir: Path) -> List[Path]:
    """Extract all tables from an Access .mdb file into CSVs using mdbtools."""
    if not mdb_path.exists():
        log.error(f"MDB file not found: {mdb_path}")
        return []

    log.info(f"Extracting tables from {mdb_path} using mdbtools...")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        # Get table names
        tables_proc = subprocess.run(
            ["mdb-tables", "-1", str(mdb_path)],
            capture_output=True, text=True, check=True
        )
        tables = tables_proc.stdout.strip().split('\n')
        
        extracted_csvs = []
        for table in tables:
            if not table: continue
            csv_path = output_dir / f"{table}.csv"
            log.debug(f"Extracting table {table} to {csv_path}")
            
            with open(csv_path, "w") as f:
                subprocess.run(
                    ["mdb-export", str(mdb_path), table],
                    stdout=f, check=True
                )
            extracted_csvs.append(csv_path)
            
        log.info(f"Extracted {len(extracted_csvs)} tables to CSV.")
        return extracted_csvs
    except Exception as e:
        log.error(f"Failed to extract MDB tables: {e}")
        return []
