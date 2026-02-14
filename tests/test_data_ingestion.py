"""
Unit tests for data ingestion modules
"""

import pytest
import pandas as pd
from datetime import date
from unittest.mock import Mock, patch

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from src.data_ingestion.base_fetcher import BaseFetcher
from src.data_ingestion.noaa_fetcher import NOAAFetcher


class TestBaseFetcher:
    """Test base fetcher functionality"""
    
    def test_rate_limiting(self):
        """Test rate limiting mechanism"""
        fetcher = BaseFetcher(rate_limit=10)
        assert fetcher.rate_limit == 10
    
    def test_session_creation(self):
        """Test session creation with retry strategy"""
        fetcher = BaseFetcher(retry_attempts=3)
        assert fetcher.session is not None


class TestNOAAFetcher:
    """Test NOAA data fetcher"""
    
    @pytest.fixture
    def fetcher(self):
        """Create NOAA fetcher instance"""
        return NOAAFetcher(api_key="test_key")
    
    def test_initialization(self, fetcher):
        """Test fetcher initialization"""
        assert fetcher.api_key == "test_key"
        assert fetcher.base_url is not None
    
    def test_location_id_mapping(self, fetcher):
        """Test location ID mapping"""
        location_id = fetcher._get_location_id("Iowa")
        assert location_id == "FIPS:19"
    
    @patch('src.data_ingestion.noaa_fetcher.NOAAFetcher._make_request')
    def test_fetch_data(self, mock_request, fetcher):
        """Test data fetching"""
        # Mock API response
        mock_response = Mock()
        mock_response.json.return_value = {
            "results": [
                {
                    "date": "2024-01-01",
                    "datatype": "TMAX",
                    "value": 250,
                    "station": "TEST001"
                }
            ]
        }
        mock_request.return_value = mock_response
        
        # Fetch data
        data = fetcher.fetch_data(
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 2),
            region="Iowa"
        )
        
        assert isinstance(data, pd.DataFrame)
    
    def test_data_validation(self, fetcher):
        """Test data validation"""
        # Valid data
        valid_data = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=5),
            'TMAX': [20, 22, 21, 23, 24],
            'TMIN': [10, 12, 11, 13, 14]
        })
        
        assert fetcher.validate_data(valid_data) is True
        
        # Empty data
        empty_data = pd.DataFrame()
        assert fetcher.validate_data(empty_data) is False


if __name__ == "__main__":
    pytest.main([__file__])
