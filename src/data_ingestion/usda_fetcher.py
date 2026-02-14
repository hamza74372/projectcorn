"""
USDA NASS data fetcher for crop yield and condition data
"""

from datetime import date
from typing import Dict, List, Optional
import pandas as pd
import os

from .base_fetcher import BaseFetcher
from ..utils.config_loader import config_loader


class USDAFetcher(BaseFetcher):
    """Fetch data from USDA NASS QuickStats API"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize USDA fetcher
        
        Args:
            api_key: USDA NASS API key (defaults to environment variable)
        """
        if api_key is None:
            api_key = os.getenv("USDA_API_KEY")
        
        config = config_loader.load_config("data_sources")
        usda_config = config.get("usda_nass", {})
        
        super().__init__(
            api_key=api_key,
            base_url=usda_config.get("base_url"),
            rate_limit=usda_config.get("rate_limit", {}).get("requests_per_second", 2),
            retry_attempts=usda_config.get("rate_limit", {}).get("retry_attempts", 3)
        )
        
        self.datasets = usda_config.get("datasets", {})
    
    def fetch_data(
        self,
        start_date: date,
        end_date: date,
        region: str,
        data_type: str = "yield",
        **kwargs
    ) -> pd.DataFrame:
        """
        Fetch USDA NASS data
        
        Args:
            start_date: Start date for data retrieval
            end_date: End date for data retrieval
            region: Geographic region (state or county)
            data_type: Type of data (yield, progress, condition)
            **kwargs: Additional parameters
        
        Returns:
            DataFrame containing USDA data
        """
        self.logger.info(
            f"Fetching USDA {data_type} data for {region} "
            f"from {start_date.year} to {end_date.year}"
        )
        
        if data_type == "yield":
            return self.fetch_yield_data(start_date, end_date, region)
        elif data_type == "progress":
            return self.fetch_crop_progress(start_date, end_date, region)
        elif data_type == "condition":
            return self.fetch_crop_condition(start_date, end_date, region)
        else:
            raise ValueError(f"Unknown data type: {data_type}")
    
    def fetch_yield_data(
        self,
        start_date: date,
        end_date: date,
        region: str
    ) -> pd.DataFrame:
        """
        Fetch corn yield data
        
        Args:
            start_date: Start date
            end_date: End date
            region: Geographic region
        
        Returns:
            DataFrame containing yield data
        """
        params = {
            "key": self.api_key,
            "source_desc": "SURVEY",
            "sector_desc": "CROPS",
            "group_desc": "FIELD CROPS",
            "commodity_desc": "CORN",
            "statisticcat_desc": "YIELD",
            "agg_level_desc": "COUNTY",
            "state_name": region,
            "year__GE": start_date.year,
            "year__LE": end_date.year,
            "format": "JSON"
        }
        
        try:
            response = self._make_request(self.base_url, params=params)
            data = response.json()
            
            if "data" not in data:
                self.logger.warning("No yield data returned")
                return pd.DataFrame()
            
            df = pd.DataFrame(data["data"])
            
            # Post-process
            df = self._process_yield_data(df)
            
            self.logger.info(f"Fetched {len(df)} yield records")
            
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to fetch yield data: {str(e)}")
            return pd.DataFrame()
    
    def _process_yield_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Process yield data
        
        Args:
            data: Raw yield data
        
        Returns:
            Processed DataFrame
        """
        if data.empty:
            return data
        
        # Select relevant columns
        cols_to_keep = [
            "year", "state_name", "county_name", "short_desc",
            "Value", "unit_desc"
        ]
        
        available_cols = [col for col in cols_to_keep if col in data.columns]
        df = data[available_cols].copy()
        
        # Convert Value to numeric
        if "Value" in df.columns:
            df["Value"] = pd.to_numeric(
                df["Value"].str.replace(",", ""),
                errors="coerce"
            )
        
        # Rename columns
        df = df.rename(columns={
            "Value": "yield",
            "state_name": "state",
            "county_name": "county"
        })
        
        return df
    
    def fetch_crop_progress(
        self,
        start_date: date,
        end_date: date,
        region: str
    ) -> pd.DataFrame:
        """
        Fetch crop progress data (planting, emergence, etc.)
        
        Args:
            start_date: Start date
            end_date: End date
            region: Geographic region
        
        Returns:
            DataFrame containing crop progress data
        """
        params = {
            "key": self.api_key,
            "source_desc": "SURVEY",
            "sector_desc": "CROPS",
            "group_desc": "FIELD CROPS",
            "commodity_desc": "CORN",
            "statisticcat_desc": "PROGRESS",
            "agg_level_desc": "STATE",
            "state_name": region,
            "year__GE": start_date.year,
            "year__LE": end_date.year,
            "format": "JSON"
        }
        
        try:
            response = self._make_request(self.base_url, params=params)
            data = response.json()
            
            if "data" not in data:
                self.logger.warning("No crop progress data returned")
                return pd.DataFrame()
            
            df = pd.DataFrame(data["data"])
            
            # Post-process
            df = self._process_progress_data(df)
            
            self.logger.info(f"Fetched {len(df)} crop progress records")
            
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to fetch crop progress data: {str(e)}")
            return pd.DataFrame()
    
    def _process_progress_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Process crop progress data
        
        Args:
            data: Raw progress data
        
        Returns:
            Processed DataFrame
        """
        if data.empty:
            return data
        
        # Select relevant columns
        cols_to_keep = [
            "year", "week_ending", "state_name", "short_desc",
            "Value", "unit_desc"
        ]
        
        available_cols = [col for col in cols_to_keep if col in data.columns]
        df = data[available_cols].copy()
        
        # Convert Value to numeric
        if "Value" in df.columns:
            df["Value"] = pd.to_numeric(df["Value"], errors="coerce")
        
        # Parse week_ending to date
        if "week_ending" in df.columns:
            df["date"] = pd.to_datetime(df["week_ending"], errors="coerce")
        
        # Extract growth stage from description
        if "short_desc" in df.columns:
            df["growth_stage"] = df["short_desc"].str.extract(
                r"PROGRESS, MEASURED IN PCT (\w+)"
            )[0]
        
        # Rename columns
        df = df.rename(columns={
            "Value": "percent_complete",
            "state_name": "state"
        })
        
        return df
    
    def fetch_crop_condition(
        self,
        start_date: date,
        end_date: date,
        region: str
    ) -> pd.DataFrame:
        """
        Fetch crop condition data
        
        Args:
            start_date: Start date
            end_date: End date
            region: Geographic region
        
        Returns:
            DataFrame containing crop condition data
        """
        params = {
            "key": self.api_key,
            "source_desc": "SURVEY",
            "sector_desc": "CROPS",
            "group_desc": "FIELD CROPS",
            "commodity_desc": "CORN",
            "statisticcat_desc": "CONDITION",
            "agg_level_desc": "STATE",
            "state_name": region,
            "year__GE": start_date.year,
            "year__LE": end_date.year,
            "format": "JSON"
        }
        
        try:
            response = self._make_request(self.base_url, params=params)
            data = response.json()
            
            if "data" not in data:
                self.logger.warning("No crop condition data returned")
                return pd.DataFrame()
            
            df = pd.DataFrame(data["data"])
            
            # Post-process
            df = self._process_condition_data(df)
            
            self.logger.info(f"Fetched {len(df)} crop condition records")
            
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to fetch crop condition data: {str(e)}")
            return pd.DataFrame()
    
    def _process_condition_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Process crop condition data
        
        Args:
            data: Raw condition data
        
        Returns:
            Processed DataFrame
        """
        if data.empty:
            return data
        
        # Select relevant columns
        cols_to_keep = [
            "year", "week_ending", "state_name", "short_desc",
            "Value", "unit_desc"
        ]
        
        available_cols = [col for col in cols_to_keep if col in data.columns]
        df = data[available_cols].copy()
        
        # Convert Value to numeric
        if "Value" in df.columns:
            df["Value"] = pd.to_numeric(df["Value"], errors="coerce")
        
        # Parse week_ending to date
        if "week_ending" in df.columns:
            df["date"] = pd.to_datetime(df["week_ending"], errors="coerce")
        
        # Extract condition category from description
        if "short_desc" in df.columns:
            df["condition"] = df["short_desc"].str.extract(
                r"CONDITION, MEASURED IN PCT (\w+)"
            )[0]
        
        # Rename columns
        df = df.rename(columns={
            "Value": "percent",
            "state_name": "state"
        })
        
        return df
    
    def validate_data(self, data: pd.DataFrame) -> bool:
        """
        Validate USDA data
        
        Args:
            data: DataFrame to validate
        
        Returns:
            True if data is valid, False otherwise
        """
        if data.empty:
            self.logger.warning("Data is empty")
            return False
        
        # Check for required columns
        if "year" not in data.columns:
            self.logger.error("Missing 'year' column")
            return False
        
        # Check for reasonable yield values (if present)
        if "yield" in data.columns:
            if data["yield"].min() < 0 or data["yield"].max() > 300:
                self.logger.warning(
                    f"Yield values out of expected range: "
                    f"min={data['yield'].min()}, max={data['yield'].max()}"
                )
        
        # Check for percentage values in valid range (if present)
        pct_cols = ["percent_complete", "percent"]
        for col in pct_cols:
            if col in data.columns:
                if data[col].min() < 0 or data[col].max() > 100:
                    self.logger.warning(
                        f"Percentage values out of range for {col}: "
                        f"min={data[col].min()}, max={data[col].max()}"
                    )
        
        return True
