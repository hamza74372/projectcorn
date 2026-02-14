"""
NOAA data fetcher for climate and weather data
"""

from datetime import date
from typing import Dict, List, Optional
import pandas as pd
import os

from .base_fetcher import BaseFetcher
from ..utils.config_loader import config_loader


class NOAAFetcher(BaseFetcher):
    """Fetch data from NOAA Climate Data Online (CDO) API"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize NOAA fetcher
        
        Args:
            api_key: NOAA API key (defaults to environment variable)
        """
        if api_key is None:
            api_key = os.getenv("NOAA_API_KEY")
        
        config = config_loader.load_config("data_sources")
        noaa_config = config.get("noaa", {})
        
        super().__init__(
            api_key=api_key,
            base_url=noaa_config.get("base_url"),
            rate_limit=noaa_config.get("rate_limit", {}).get("requests_per_second", 5),
            retry_attempts=noaa_config.get("rate_limit", {}).get("retry_attempts", 3)
        )
        
        self.datasets = noaa_config.get("datasets", {})
    
    def fetch_data(
        self,
        start_date: date,
        end_date: date,
        region: str,
        data_types: Optional[List[str]] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Fetch NOAA climate data
        
        Args:
            start_date: Start date for data retrieval
            end_date: End date for data retrieval
            region: Geographic region (state or county)
            data_types: List of data types to fetch (TMAX, TMIN, PRCP, etc.)
            **kwargs: Additional parameters
        
        Returns:
            DataFrame containing climate data
        """
        if data_types is None:
            data_types = ["TMAX", "TMIN", "TAVG", "PRCP"]
        
        self.logger.info(
            f"Fetching NOAA data for {region} from {start_date} to {end_date}"
        )
        
        all_data = []
        
        # Fetch data in chunks to avoid API limits
        for chunk_start, chunk_end in self.get_date_range(start_date, end_date):
            try:
                chunk_data = self._fetch_chunk(
                    chunk_start, chunk_end, region, data_types
                )
                if not chunk_data.empty:
                    all_data.append(chunk_data)
            except Exception as e:
                self.logger.error(
                    f"Failed to fetch data for {chunk_start} to {chunk_end}: {str(e)}"
                )
        
        if not all_data:
            self.logger.warning("No data fetched from NOAA")
            return pd.DataFrame()
        
        # Combine all chunks
        combined_data = pd.concat(all_data, ignore_index=True)
        
        # Post-process data
        combined_data = self._post_process(combined_data)
        
        self.logger.info(f"Fetched {len(combined_data)} records from NOAA")
        
        return combined_data
    
    def _fetch_chunk(
        self,
        start_date: date,
        end_date: date,
        region: str,
        data_types: List[str]
    ) -> pd.DataFrame:
        """
        Fetch a chunk of data from NOAA API
        
        Args:
            start_date: Chunk start date
            end_date: Chunk end date
            region: Geographic region
            data_types: List of data types
        
        Returns:
            DataFrame containing chunk data
        """
        # Build API request parameters
        params = {
            "datasetid": "GHCND",  # Global Historical Climatology Network Daily
            "datatypeid": ",".join(data_types),
            "locationid": self._get_location_id(region),
            "startdate": start_date.isoformat(),
            "enddate": end_date.isoformat(),
            "units": "metric",
            "limit": 1000
        }
        
        headers = {
            "token": self.api_key
        }
        
        # Make API request
        response = self._make_request(
            self.base_url,
            params=params,
            headers=headers
        )
        
        # Parse response
        data = response.json()
        
        if "results" not in data:
            return pd.DataFrame()
        
        # Convert to DataFrame
        df = pd.DataFrame(data["results"])
        
        return df
    
    def _get_location_id(self, region: str) -> str:
        """
        Get NOAA location ID for a region
        
        Args:
            region: Region name (state or county)
        
        Returns:
            NOAA location ID
        """
        # This is a simplified implementation
        # In production, you would have a mapping of regions to NOAA location IDs
        state_codes = {
            "Illinois": "FIPS:17",
            "Iowa": "FIPS:19",
            "Indiana": "FIPS:18",
            "Nebraska": "FIPS:31",
            "Minnesota": "FIPS:27",
            "South Dakota": "FIPS:46",
            "Kansas": "FIPS:20",
            "Missouri": "FIPS:29",
            "Ohio": "FIPS:39",
            "Wisconsin": "FIPS:55"
        }
        
        return state_codes.get(region, f"FIPS:{region}")
    
    def _post_process(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Post-process fetched data
        
        Args:
            data: Raw data from API
        
        Returns:
            Processed DataFrame
        """
        if data.empty:
            return data
        
        # Convert date column to datetime
        if "date" in data.columns:
            data["date"] = pd.to_datetime(data["date"])
        
        # Pivot data types to columns
        if "datatype" in data.columns and "value" in data.columns:
            data = data.pivot_table(
                index=["date", "station"],
                columns="datatype",
                values="value",
                aggfunc="mean"
            ).reset_index()
        
        # Convert temperature from tenths of degrees C to degrees C
        temp_cols = ["TMAX", "TMIN", "TAVG"]
        for col in temp_cols:
            if col in data.columns:
                data[col] = data[col] / 10.0
        
        # Convert precipitation from tenths of mm to mm
        if "PRCP" in data.columns:
            data["PRCP"] = data["PRCP"] / 10.0
        
        return data
    
    def validate_data(self, data: pd.DataFrame) -> bool:
        """
        Validate NOAA data
        
        Args:
            data: DataFrame to validate
        
        Returns:
            True if data is valid, False otherwise
        """
        if data.empty:
            self.logger.warning("Data is empty")
            return False
        
        # Check for required columns
        required_cols = ["date"]
        missing_cols = [col for col in required_cols if col not in data.columns]
        
        if missing_cols:
            self.logger.error(f"Missing required columns: {missing_cols}")
            return False
        
        # Check for reasonable temperature values
        temp_cols = ["TMAX", "TMIN", "TAVG"]
        for col in temp_cols:
            if col in data.columns:
                if data[col].min() < -40 or data[col].max() > 50:
                    self.logger.warning(
                        f"Temperature values out of range for {col}: "
                        f"min={data[col].min()}, max={data[col].max()}"
                    )
        
        # Check for negative precipitation
        if "PRCP" in data.columns:
            if (data["PRCP"] < 0).any():
                self.logger.warning("Negative precipitation values found")
        
        return True
    
    def fetch_drought_indices(
        self,
        start_date: date,
        end_date: date,
        region: str
    ) -> pd.DataFrame:
        """
        Fetch drought indices (PDSI, SPI, etc.)
        
        Args:
            start_date: Start date
            end_date: End date
            region: Geographic region
        
        Returns:
            DataFrame containing drought indices
        """
        self.logger.info(f"Fetching drought indices for {region}")
        
        drought_types = ["PDSI", "PHDI", "PMDI", "SPI"]
        
        return self.fetch_data(
            start_date=start_date,
            end_date=end_date,
            region=region,
            data_types=drought_types
        )
