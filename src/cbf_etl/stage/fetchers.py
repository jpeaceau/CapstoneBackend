"""Utilities for fetching source data from ACMA, ACNC, and ABS."""

import logging
import re
from pathlib import Path
import requests
from typing import Optional, Tuple
from bs4 import BeautifulSoup
from cbf_common.config import settings

log = logging.getLogger(__name__)

class ABSScraper:
    """Scraper for discovering latest ABS ASGS download links."""
    
    BASE_URL = "https://www.abs.gov.au"

    def get_latest_structure_link(self, structure_slug: str) -> Optional[Tuple[str, str, str]]:
        """Find the latest boundary link. Returns (url, edition_year, start_date_iso)."""
        try:
            # 1. Start at the top-level ABS Standards Index
            r = requests.get(settings.abs_asgs_index_url, timeout=30)
            r.raise_for_status()
            soup = BeautifulSoup(r.text, 'html.parser')
            
            # Find the latest ASGS Edition
            edition_pattern = re.compile(r"australian-statistical-geography-standard-asgs-edition-(\d+)")
            edition_links = []
            for a in soup.find_all('a', href=True):
                match = edition_pattern.search(a['href'])
                if match:
                    edition_links.append((a['href'], match.group(1)))
            
            if not edition_links:
                log.error("Could not find any ASGS Edition links on the index page.")
                return None
                
            latest_edition_url, edition_num = sorted(edition_links, key=lambda x: int(x[1]))[-1]
            if not latest_edition_url.startswith('http'):
                latest_edition_url = f"{self.BASE_URL}{latest_edition_url}"
                
            log.info(f"Discovered Latest ASGS Edition: {edition_num} at {latest_edition_url}")
            
            # 2. Go directly to the Digital Boundary Files page
            downloads_url = f"{latest_edition_url}/access-and-downloads/digital-boundary-files"
            r = requests.get(downloads_url, timeout=30)
            r.raise_for_status()
            soup = BeautifulSoup(r.text, 'html.parser')
            
            # 3. Parse filenames to find the latest vintage for the requested structure
            file_links = []
            for a in soup.find_all('a', href=True):
                href = a['href']
                if 'gda2020' in href.lower() and href.endswith('.zip'):
                    if structure_slug == 'lga' and '/lga_' in href.lower():
                        year_match = re.search(r'lga_(\d{4})', href.lower())
                        if year_match:
                            file_links.append((href, year_match.group(1)))
                    elif structure_slug == 'sal' and '/sal_' in href.lower():
                        year_match = re.search(r'sal_(\d{4})', href.lower())
                        if year_match:
                            file_links.append((href, year_match.group(1)))

            if not file_links:
                log.warning(f"Could not find any GDA2020 ZIP links for {structure_slug.upper()}")
                return None
                
            # Sort by extracted year to get the newest (e.g., LGA_2025 > LGA_2024)
            latest_href, latest_year = sorted(file_links, key=lambda x: int(x[1]))[-1]
            
            if not latest_href.startswith('http'):
                latest_href = f"{self.BASE_URL}{latest_href}"
                
            start_date_iso = f"{latest_year}-07-01"
            
            return latest_href, edition_num, start_date_iso
            
        except Exception as e:
            log.error(f"ABS Scraping error: {e}")
            return None

def download_file(url: str, dest_path: Path, setting_name: str, force: bool = False) -> bool:
    """Download a file with explicit error reporting."""
    if dest_path.exists() and not force:
        log.info(f"Skipping download, file already exists: {dest_path}")
        return True

    log.info(f"Downloading from {setting_name}: {url}")
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        with requests.get(url, stream=True, timeout=30) as r:
            r.raise_for_status()
            with open(dest_path, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        log.info(f"Successfully downloaded to {dest_path}")
        return True
    except Exception as e:
        log.error(f"CRITICAL: Failed to download from {setting_name} ({url}).")
        log.error(f"Error detail: {e}")
        return False

def fetch_acma_broadcast(force: bool = False) -> Optional[Path]:
    """Fetch the ACMA Broadcast Transmitter Access ZIP."""
    dest = settings.source_dir / "acma" / "BroadcastTransmitterAccess.zip"
    if download_file(settings.acma_broadcast_url, dest, "ACMA_BROADCAST_URL", force):
        return dest
    return None

def fetch_acnc_register(force: bool = False) -> Optional[Path]:
    """Fetch the ACNC Charity Register CSV."""
    dest = settings.source_dir / "acnc" / "charity_register.csv"
    if download_file(settings.acnc_register_url, dest, "ACNC_REGISTER_URL", force):
        return dest
    return None

def fetch_acma_spectra(force: bool = False) -> Optional[Path]:
    """Fetch the ACMA Spectra RRL ZIP."""
    dest = settings.source_dir / "acma" / "spectra_rrl.zip"
    if download_file(settings.acma_spectra_url, dest, "ACMA_SPECTRA_URL", force):
        return dest
    return None

def fetch_abs_structure(structure: str, force: bool = False) -> Optional[Tuple[Path, str]]:
    """Fetch an ABS structure and return (path, lga_start_date)."""
    log.info(f"Discovering latest ABS link for {structure.upper()}...")
    scraper = ABSScraper()
    
    slug_map = {
        "lga": "lga",
        "sal": "sal"
    }
    
    result = scraper.get_latest_structure_link(slug_map[structure])
    if not result:
        return None
        
    url, edition_year, start_date = result
    dest = settings.source_dir / "abs" / f"{structure}_latest.zip"
    if download_file(url, dest, f"ABS_{structure.upper()}_AUTO", force):
        return dest, start_date
    return None

def fetch_all(force: bool = False, update_lga: bool = False, update_sal: bool = False):
    """Orchestrate all downloads."""
    log.info("Starting data download phase...")
    
    results = {
        "acma_broadcast": fetch_acma_broadcast(force),
        "acnc_register": fetch_acnc_register(force),
        "acma_spectra": fetch_acma_spectra(force),
    }
    
    if update_lga:
        results["abs_lga"] = fetch_abs_structure("lga", force)
    if update_sal:
        results["abs_sal"] = fetch_abs_structure("sal", force)

    success = all(v is not None for v in results.values())
    return success
