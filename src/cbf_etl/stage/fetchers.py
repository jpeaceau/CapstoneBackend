"""Utilities for fetching source data from ACMA, ACNC, and ABS."""

import logging
import re
import os
import time
from pathlib import Path
from typing import Optional, Tuple
from email.utils import parsedate_to_datetime

import requests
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
            # Standard updated: can be hyphenated or use slashes
            edition_pattern = re.compile(r"australian-statistical-geography-standard-asgs[/-]edition-(\d+)")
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

class ACMAScraper:
    """Scraper for discovering latest ACMA broadcast download links."""
    
    BASE_URL = "https://www.acma.gov.au/list-transmitters-licence-broadcast"

    def get_latest_broadcast_zip(self) -> Optional[str]:
        """Find the latest BroadcastingTransmitterAccess.zip link."""
        try:
            r = requests.get(self.BASE_URL, timeout=30)
            r.raise_for_status()
            soup = BeautifulSoup(r.text, 'html.parser')
            
            for a in soup.find_all('a', href=True):
                href = a['href']
                # Search for either Broadcasting... or Broadcast... for robustness
                if 'Broadcast' in href and 'TransmitterAccess.zip' in href:
                    if not href.startswith('http'):
                        if href.startswith('/'):
                            href = f"https://www.acma.gov.au{href}"
                        else:
                            href = f"https://www.acma.gov.au/{href}"
                    log.info(f"Discovered ACMA Broadcast ZIP: {href}")
                    return href
            
            log.warning("Could not find BroadcastingTransmitterAccess.zip link on ACMA page.")
            return None
        except Exception as e:
            log.error(f"Failed to scrape ACMA page: {e}")
            return None

def download_file(url: str, dest_path: Path, setting_name: str, force: bool = False, accept_header: str = "*/*") -> Tuple[bool, bool]:
    """Download a file only if it has changed or force is True. Returns (success, changed)."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    
    # 1. Check metadata via HEAD request
    try:
        log.info(f"Checking for updates from {setting_name}...")
        headers = {"Accept": accept_header}
        with requests.head(url, headers=headers, timeout=30, allow_redirects=True) as h:
            # If HEAD is not allowed, we'll fall through to the except block and proceed with GET
            if h.status_code in (405, 406):
                log.debug(f"HEAD request returned {h.status_code} for {setting_name}, will attempt GET.")
                raise requests.exceptions.HTTPError(response=h)
            
            h.raise_for_status()
            
            remote_size = int(h.headers.get("Content-Length", 0))
            remote_time_str = h.headers.get("Last-Modified")
            remote_time = parsedate_to_datetime(remote_time_str).timestamp() if remote_time_str else None
            
            if dest_path.exists() and not force:
                local_size = dest_path.stat().st_size
                local_time = dest_path.stat().st_mtime
                
                # Compare size and last-modified (if available)
                size_match = (remote_size == local_size) if remote_size > 0 else True
                time_match = (remote_time <= local_time) if (remote_time and local_time) else True
                
                if size_match and time_match:
                    log.info(f"Local file is up to date: {dest_path}")
                    return True, False
                
                log.info(f"Update detected for {setting_name}. Size: {local_size}->{remote_size}, Time: {local_time}->{remote_time}")

    except Exception as e:
        # Don't log 405/406 as warnings, as many APIs (like ABS) don't support HEAD on data queries
        if isinstance(e, requests.exceptions.HTTPError) and e.response is not None and e.response.status_code in (405, 406):
            log.debug(f"Metadata check skipped for {setting_name} ({e.response.status_code})")
        else:
            log.warning(f"Could not verify remote metadata for {setting_name}: {e}. Proceeding with cautious fetch.")
            
        if dest_path.exists() and not force:
            # We don't know if it's changed, but we have a file. 
            # For most sources, we should probably still try to GET if we're here, 
            # but to save bandwidth we'll use the existing one if it's not a "force" and it's a known non-HEAD source.
            if "ABS_" in setting_name:
                log.info(f"Using existing file {dest_path}")
                return True, False

    # 2. Download if needed
    log.info(f"Downloading from {setting_name}: {url}")
    try:
        headers = {"Accept": accept_header}
        with requests.get(url, headers=headers, stream=True, timeout=60) as r:
            r.raise_for_status()
            with open(dest_path, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        
        # Sync local mtime with remote last-modified if available
        if 'remote_time' in locals() and remote_time:
            os.utime(dest_path, (time.time(), remote_time))
            
        log.info(f"Successfully downloaded to {dest_path}")
        return True, True
    except Exception as e:
        if isinstance(e, requests.exceptions.HTTPError) and e.response is not None and e.response.status_code == 404:
            log.info(f"Resource not found (404) for {setting_name} at {url}. This may be expected for recent years.")
        else:
            log.error(f"CRITICAL: Failed to download from {setting_name} ({url}).")
            log.error(f"Error detail: {e}")
        return False, False

def fetch_acma_broadcast(force: bool = False) -> Optional[Path]:
    """Fetch the ACMA Broadcast Transmitter Access ZIP."""
    log.info("Discovering latest ACMA Broadcast link...")
    scraper = ACMAScraper()
    url = scraper.get_latest_broadcast_zip()
    
    if not url:
        # Fallback to config if scraper fails
        url = settings.acma_broadcast_url
        
    dest = settings.source_dir / "acma" / "BroadcastTransmitterAccess.zip"
    success, changed = download_file(url, dest, "ACMA_BROADCAST_URL", force)
    return dest if success else None

def fetch_acnc_register(force: bool = False) -> Optional[Path]:
    """Fetch the ACNC Charity Register CSV."""
    dest = settings.source_dir / "acnc" / "charity_register.csv"
    success, changed = download_file(settings.acnc_register_url, dest, "ACNC_REGISTER_URL", force)
    return dest if success else None

def fetch_acma_spectra(force: bool = False) -> Optional[Path]:
    """Fetch the ACMA Spectra RRL ZIP."""
    dest = settings.source_dir / "acma" / "spectra_rrl.zip"
    success, changed = download_file(settings.acma_spectra_url, dest, "ACMA_SPECTRA_URL", force)
    return dest if success else None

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
    dest = settings.source_dir / "abs_geo_raw" / f"{structure}_latest.zip"
    success, changed = download_file(url, dest, f"ABS_{structure.upper()}_AUTO", force)
    return (dest, start_date) if success else None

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
