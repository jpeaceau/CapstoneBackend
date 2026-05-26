"""Tests for the ETL fetching logic and error reporting."""

import logging
import pytest
import requests
from pathlib import Path
from unittest.mock import patch, MagicMock
from cbf_etl.stage import fetchers

def test_download_file_reports_specific_setting_on_failure(caplog):
    """Verify that a failed download identifies the correct .env setting."""
    caplog.set_level(logging.ERROR)
    
    url = "https://example.com/broken"
    dest = Path("test_data/fail.csv")
    setting_name = "TEST_SETTING_URL"

    with patch("requests.get") as mock_get:
        # Simulate a 404 error
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError("404 Client Error")
        mock_get.return_value.__enter__.return_value = mock_response

        success = fetchers.download_file(url, dest, setting_name, force=True)

        assert success is False
        assert f"Failed to download from {setting_name}" in caplog.text
        assert f"verify the '{setting_name}' value in your .env file" in caplog.text

def test_fetch_acma_broadcast_failure_reporting(caplog):
    """Verify that fetch_acma_broadcast reports ACMA_BROADCAST_URL on failure."""
    caplog.set_level(logging.ERROR)
    
    with patch("requests.get") as mock_get:
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = requests.exceptions.ConnectionError("Connection failed")
        mock_get.return_value.__enter__.return_value = mock_response

        fetchers.fetch_acma_broadcast(force=True)

        assert "ACMA_BROADCAST_URL" in caplog.text

def test_fetch_acnc_register_failure_reporting(caplog):
    """Verify that fetch_acnc_register reports ACNC_REGISTER_URL on failure."""
    caplog.set_level(logging.ERROR)
    
    with patch("requests.get") as mock_get:
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = requests.exceptions.Timeout("Timeout")
        mock_get.return_value.__enter__.return_value = mock_response

        fetchers.fetch_acnc_register(force=True)

        assert "ACNC_REGISTER_URL" in caplog.text
