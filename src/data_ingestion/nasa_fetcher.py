"""
NASA data fetcher for satellite and climate data
"""

from datetime import date
from typing import Dict, List, Optional, Tuple
import pandas as pd
import os

from .base_fetcher import BaseFetcher
from ..utils.config_loader import config_loader


class NASAFetcher(BaseFetcher):
    """Fetch data from NASA POWER and satellite APIs"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize NASA fetcher
        
        Args:
            api_key: NASA API key (defaults to environment variable)
        """
        if api_key is None:
            api_key = os.getenv("NASA_API_KEY", "DEMO_KEY")
        
        config = config_loader.load_config("data_sources")
        nasa_config = config.get("nasa", {})
        power_config = nasa_config.get("power", {})
        
        super().__init__(
            api_key=api_key,
            base_url=power_config.get("base_url"),
            rate_limit=5,
            retry_attempts=3
        )
        
        self.power_config = power_config
        self.modis_config = nasa_config.get("modis", {})
    
    def fetch_data(
        self,
        start_date: date,
        end_date: date,
        region: str,
        coordinates: Optional[Tuple[float, float]] = None,
        parameters: Optional[List[str]] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Fetch NASA POWER data
        
        Args:
            start_date: Start date for data retrieval
            end_date: End date for data retrieval
            region: Geographic region
            coordinates: (latitude, longitude) tuple
            parameters: List of parameters to fetch
            **kwargs: Additional parameters
        
        Returns:
            DataFrame containing NASA POWER data
        """
        if parameters is None:
            parameters = self.power_config.get("parameters", [])
        
        if coordinates is None:
            coordinates = self._get_region_coordinates(region)
        
        latitude, longitude = coordinates
        
        self.logger.info(
            f"Fetching NASA POWER data for ({latitude}, {longitude}) "
            f"from {start_date} to {end_date}"
        )
        
        # Build API request
        params = {
            "parameters": ",".join(parameters),
            "community": "AG",  # Agricultural community
            "longitude": longitude,
            "latitude": latitude,
            "start": start_date.strftime("%Y%m%d"),
            "end": end_date.strftime("%Y%m%d"),
            "format": "JSON"
        }
        
        try:
            response = self._make_request(self.base_url, params=params)
            data = response.json()
            
            # Parse response
            df = self._parse_power_response(data)
            
            # Add location information
            df["latitude"] = latitude
            df["longitude"] = longitude
            df["region"] = region
            
            self.logger.info(f"Fetched {len(df)} records from NASA POWER")
            
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to fetch NASA POWER data: {str(e)}")
            return pd.DataFrame()
    
    def _parse_power_response(self, data: Dict) -> pd.DataFrame:
        """
        Parse NASA POWER API response
        
        Args:
            data: JSON response from API
        
        Returns:
            Parsed DataFrame
        """
        if "properties" not in data or "parameter" not in data["properties"]:
            return pd.DataFrame()
        
        parameters = data["properties"]["parameter"]
        
        # Convert to DataFrame
        records = []
        
        # Get all dates from the first parameter
        first_param = list(parameters.keys())[0]
        dates = list(parameters[first_param].keys())
        
        for date_str in dates:
            record = {"date": pd.to_datetime(date_str, format="%Y%m%d")}
            
            for param, values in parameters.items():
                record[param] = values.get(date_str)
            
            records.append(record)
        
        df = pd.DataFrame(records)
        
        return df
    
    def _get_region_coordinates(self, region: str) -> Tuple[float, float]:
        """
        Get representative coordinates for a region
        
        Args:
            region: Region name
        
        Returns:
            (latitude, longitude) tuple
        """
        # Simplified mapping of regions to coordinates
        # In production, use centroid of county/state polygons
        region_coords = {
            "Illinois": (40.0, -89.0),
            "Iowa": (42.0, -93.5),
            "Indiana": (40.0, -86.0),
            "Nebraska": (41.5, -99.8),
            "Minnesota": (46.0, -94.0),
            "South Dakota": (44.5, -100.0),
            "Kansas": (38.5, -98.0),
            "Missouri": (38.5, -92.5),
            "Ohio": (40.5, -82.5),
            "Wisconsin": (44.5, -90.0)
        }
        
        return region_coords.get(region, (41.0, -93.0))  # Default to Iowa
    
    def fetch_modis_ndvi(
        self,
        start_date: date,
        end_date: date,
        region: str,
        coordinates: Optional[Tuple[float, float]] = None
    ) -> pd.DataFrame:
        """
        Fetch MODIS NDVI data
        
        Note: This is a placeholder. Actual MODIS data requires
        more complex processing with NASA EarthData credentials
        
        Args:
            start_date: Start date
            end_date: End date
            region: Geographic region
            coordinates: (latitude, longitude) tuple
        
        Returns:
            DataFrame containing NDVI data
        """
        self.logger.info(f"Fetching MODIS NDVI data for {region}")
        
        # In production, this would:
        # 1. Authenticate with NASA EarthData
        # 2. Query MODIS data from AppEEARS or similar service
        # 3. Download and process HDF files
        # 4. Extract NDVI values for the region
        
        # For now, return empty DataFrame with expected structure
        self.logger.warning(
            "MODIS data fetching not fully implemented. "
            "Requires NASA EarthData credentials and HDF processing."
        )
        
        return pd.DataFrame(columns=["date", "ndvi", "evi", "quality", "region"])
    
    def validate_data(self, data: pd.DataFrame) -> bool:
        """
        Validate NASA data
        
        Args:
            data: DataFrame to validate
        
        Returns:
            True if data is valid, False otherwise
        """
        if data.empty:
            self.logger.warning("Data is empty")
            return False
        
        # Check for required columns
        if "date" not in data.columns:
            self.logger.error("Missing 'date' column")
            return False
        
        # Check for reasonable temperature values (if present)
        if "T2M" in data.columns:
            if data["T2M"].min() < -40 or data["T2M"].max() > 50:
                self.logger.warning(
                    f"Temperature values out of range: "
                    f"min={data['T2M'].min()}, max={data['T2M'].max()}"
                )
        
        # Check for negative precipitation (if present)
        if "PRECTOTCORR" in data.columns:
            if (data["PRECTOTCORR"] < 0).any():
                self.logger.warning("Negative precipitation values found")
        
        # Check NDVI range (if present)
        if "ndvi" in data.columns:
            if data["ndvi"].min() < -1 or data["ndvi"].max() > 1:
                self.logger.warning(
                    f"NDVI values out of range: "
                    f"min={data['ndvi'].min()}, max={data['ndvi'].max()}"
                )
        
        return True
