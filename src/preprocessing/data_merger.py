# src/preprocessing/data_merger.py
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class DataMerger:
    """
    Merges NOAA weather data with USDA yield data
    """
    
    def __init__(self):
        self.merged_data = None
    
    def merge_noaa_usda_data(self, noaa_data: pd.DataFrame, usda_data: pd.DataFrame) -> pd.DataFrame:
        """
        Merge NOAA weather data with USDA yield data
        
        Args:
            noaa_data: DataFrame containing NOAA weather data
            usda_data: DataFrame containing USDA yield data
            
        Returns:
            Merged DataFrame
        """
        try:
            if noaa_data is None or usda_data is None:
                raise ValueError("Both NOAA and USDA data must be provided")
            
            logger.info(f"NOAA data shape: {noaa_data.shape}")
            logger.info(f"USDA data shape: {usda_data.shape}")
            
            # Common merge keys (adjust based on your actual data structure)
            # Typically you'd merge on year, state, county, etc.
            common_columns = list(set(noaa_data.columns) & set(usda_data.columns))
            
            if 'year' in common_columns and 'state' in common_columns:
                merge_on = ['year', 'state']
            elif 'Year' in common_columns and 'State' in common_columns:
                merge_on = ['Year', 'State']
            else:
                # Try to find common columns automatically
                merge_on = common_columns
                logger.warning(f"Using automatic merge columns: {merge_on}")
            
            # Perform the merge
            if merge_on:
                merged_df = pd.merge(noaa_data, usda_data, on=merge_on, how='inner')
                logger.info(f"Merged data shape: {merged_df.shape}")
                self.merged_data = merged_df
                return merged_df
            else:
                raise ValueError("No common columns found for merging")
                
        except Exception as e:
            logger.error(f"Error merging data: {e}")
            raise
    
    def load_and_merge(self, noaa_path: str, usda_path: str) -> pd.DataFrame:
        """
        Load data from file paths and merge
        
        Args:
            noaa_path: Path to NOAA data file
            usda_path: Path to USDA data file
            
        Returns:
            Merged DataFrame
        """
        try:
            logger.info(f"Loading NOAA data from: {noaa_path}")
            logger.info(f"Loading USDA data from: {usda_path}")
            
            # Load data based on file extension
            if noaa_path.endswith('.csv'):
                noaa_data = pd.read_csv(noaa_path)
            elif noaa_path.endswith('.parquet'):
                noaa_data = pd.read_parquet(noaa_path)
            else:
                raise ValueError(f"Unsupported file format: {noaa_path}")
            
            if usda_path.endswith('.csv'):
                usda_data = pd.read_csv(usda_path)
            elif usda_path.endswith('.parquet'):
                usda_data = pd.read_parquet(usda_path)
            else:
                raise ValueError(f"Unsupported file format: {usda_path}")
            
            # Merge the data
            return self.merge_noaa_usda_data(noaa_data, usda_data)
            
        except Exception as e:
            logger.error(f"Error in load_and_merge: {e}")
            raise
    
    def get_merged_data(self) -> Optional[pd.DataFrame]:
        """Get the merged data"""
        return self.merged_data
    
    def save_merged_data(self, output_path: str):
        """Save merged data to file"""
        if self.merged_data is not None:
            if output_path.endswith('.csv'):
                self.merged_data.to_csv(output_path, index=False)
            elif output_path.endswith('.parquet'):
                self.merged_data.to_parquet(output_path, index=False)
            logger.info(f"Merged data saved to: {output_path}")
        else:
            logger.warning("No merged data to save")