"""
Base class for data fetchers
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from datetime import datetime, date
import pandas as pd
from pathlib import Path
import time
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from ..utils.logger import get_logger


class BaseFetcher(ABC):
    """Abstract base class for data fetchers"""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        rate_limit: int = 5,
        retry_attempts: int = 3
    ):
        """
        Initialize base fetcher
        
        Args:
            api_key: API key for authentication
            base_url: Base URL for API requests
            rate_limit: Maximum requests per second
            retry_attempts: Number of retry attempts for failed requests
        """
        self.api_key = api_key
        self.base_url = base_url
        self.rate_limit = rate_limit
        self.retry_attempts = retry_attempts
        self.logger = get_logger(self.__class__.__name__)
        
        # Set up session with retry strategy
        self.session = self._create_session()
        
        # Track request timing for rate limiting
        self.last_request_time = 0
    
    def _create_session(self) -> requests.Session:
        """
        Create a requests session with retry strategy
        
        Returns:
            Configured requests session
        """
        session = requests.Session()
        
        retry_strategy = Retry(
            total=self.retry_attempts,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS", "POST"]
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        return session
    
    def _rate_limit_wait(self):
        """Implement rate limiting"""
        if self.rate_limit > 0:
            min_interval = 1.0 / self.rate_limit
            elapsed = time.time() - self.last_request_time
            
            if elapsed < min_interval:
                time.sleep(min_interval - elapsed)
        
        self.last_request_time = time.time()
    
    def _make_request(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> requests.Response:
        """
        Make an HTTP request with rate limiting and error handling
        
        Args:
            url: Request URL
            params: Query parameters
            headers: Request headers
        
        Returns:
            Response object
        
        Raises:
            requests.RequestException: If request fails after retries
        """
        self._rate_limit_wait()
        
        try:
            response = self.session.get(url, params=params, headers=headers)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            self.logger.error(f"Request failed: {url}, Error: {str(e)}")
            raise
    
    @abstractmethod
    def fetch_data(
        self,
        start_date: date,
        end_date: date,
        region: str,
        **kwargs
    ) -> pd.DataFrame:
        """
        Fetch data from the source
        
        Args:
            start_date: Start date for data retrieval
            end_date: End date for data retrieval
            region: Geographic region
            **kwargs: Additional parameters
        
        Returns:
            DataFrame containing fetched data
        """
        pass
    
    @abstractmethod
    def validate_data(self, data: pd.DataFrame) -> bool:
        """
        Validate fetched data
        
        Args:
            data: DataFrame to validate
        
        Returns:
            True if data is valid, False otherwise
        """
        pass
    
    def save_data(
        self,
        data: pd.DataFrame,
        output_path: Path,
        format: str = "parquet"
    ):
        """
        Save data to file
        
        Args:
            data: DataFrame to save
            output_path: Output file path
            format: Output format (parquet, csv, json)
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        if format == "parquet":
            data.to_parquet(output_path, index=False)
        elif format == "csv":
            data.to_csv(output_path, index=False)
        elif format == "json":
            data.to_json(output_path, orient="records", date_format="iso")
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        self.logger.info(f"Data saved to {output_path}")
    
    def get_date_range(
        self,
        start_date: date,
        end_date: date,
        chunk_size_days: int = 30
    ):
        """
        Split date range into chunks for batch processing
        
        Args:
            start_date: Start date
            end_date: End date
            chunk_size_days: Size of each chunk in days
        
        Yields:
            Tuple of (chunk_start_date, chunk_end_date)
        """
        current_date = start_date
        
        while current_date < end_date:
            chunk_end = min(
                current_date + pd.Timedelta(days=chunk_size_days),
                end_date
            )
            yield current_date, chunk_end
            current_date = chunk_end
