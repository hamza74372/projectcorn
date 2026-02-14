"""
Data cleaning and quality assurance
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from scipy import stats

from ..utils.logger import get_logger
from ..utils.config_loader import config_loader


class DataCleaner:
    """Clean and validate data from various sources"""
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize data cleaner
        
        Args:
            config: Optional configuration dictionary
        """
        self.logger = get_logger(self.__class__.__name__)
        
        if config is None:
            config = config_loader.load_config("data_sources")
        
        self.quality_config = config.get("data_quality", {})
        self.validation_rules = self.quality_config.get("validation_rules", {})
    
    def clean(self, data: pd.DataFrame, data_type: str = "weather") -> pd.DataFrame:
        """
        Clean data with appropriate methods
        
        Args:
            data: Input DataFrame
            data_type: Type of data (weather, yield, satellite)
        
        Returns:
            Cleaned DataFrame
        """
        self.logger.info(f"Cleaning {data_type} data with {len(data)} records")
        
        if data.empty:
            self.logger.warning("Empty DataFrame provided")
            return data
        
        # Create a copy to avoid modifying original
        cleaned_data = data.copy()
        
        # Remove duplicates
        cleaned_data = self._remove_duplicates(cleaned_data)
        
        # Handle missing values
        cleaned_data = self._handle_missing_values(cleaned_data, data_type)
        
        # Detect and handle outliers
        cleaned_data = self._handle_outliers(cleaned_data, data_type)
        
        # Validate data ranges
        cleaned_data = self._validate_ranges(cleaned_data, data_type)
        
        # Type conversion
        cleaned_data = self._convert_types(cleaned_data)
        
        self.logger.info(f"Cleaning complete. {len(cleaned_data)} records remaining")
        
        return cleaned_data
    
    def _remove_duplicates(self, data: pd.DataFrame) -> pd.DataFrame:
        """Remove duplicate records"""
        initial_count = len(data)
        
        # Identify potential duplicate columns
        id_cols = [col for col in ['date', 'location', 'station', 'county'] 
                   if col in data.columns]
        
        if id_cols:
            data = data.drop_duplicates(subset=id_cols, keep='first')
        else:
            data = data.drop_duplicates()
        
        removed = initial_count - len(data)
        if removed > 0:
            self.logger.info(f"Removed {removed} duplicate records")
        
        return data
    
    def _handle_missing_values(
        self,
        data: pd.DataFrame,
        data_type: str
    ) -> pd.DataFrame:
        """
        Handle missing values using appropriate imputation methods
        
        Args:
            data: Input DataFrame
            data_type: Type of data
        
        Returns:
            DataFrame with missing values handled
        """
        missing_threshold = self.quality_config.get("missing_data", {}).get(
            "threshold", 0.05
        )
        
        # Check missing value percentage
        missing_pct = data.isnull().sum() / len(data)
        
        # Drop columns with too many missing values
        cols_to_drop = missing_pct[missing_pct > missing_threshold].index.tolist()
        if cols_to_drop:
            self.logger.warning(
                f"Dropping columns with >{missing_threshold*100}% missing: {cols_to_drop}"
            )
            data = data.drop(columns=cols_to_drop)
        
        # Impute remaining missing values
        imputation_method = self.quality_config.get("missing_data", {}).get(
            "imputation_method", "temporal_interpolation"
        )
        
        if imputation_method == "temporal_interpolation" and "date" in data.columns:
            # Sort by date for temporal interpolation
            data = data.sort_values("date")
            
            # Interpolate numeric columns
            numeric_cols = data.select_dtypes(include=[np.number]).columns
            for col in numeric_cols:
                if data[col].isnull().any():
                    data[col] = data[col].interpolate(
                        method='time',
                        limit_direction='both'
                    )
        else:
            # Simple forward fill and backward fill
            data = data.fillna(method='ffill').fillna(method='bfill')
        
        # Fill any remaining NaNs with median for numeric columns
        numeric_cols = data.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            if data[col].isnull().any():
                median_val = data[col].median()
                data[col] = data[col].fillna(median_val)
        
        return data
    
    def _handle_outliers(
        self,
        data: pd.DataFrame,
        data_type: str
    ) -> pd.DataFrame:
        """
        Detect and handle outliers
        
        Args:
            data: Input DataFrame
            data_type: Type of data
        
        Returns:
            DataFrame with outliers handled
        """
        method = self.quality_config.get("outlier_detection", {}).get(
            "method", "iqr"
        )
        threshold = self.quality_config.get("outlier_detection", {}).get(
            "threshold", 3.0
        )
        
        numeric_cols = data.select_dtypes(include=[np.number]).columns
        
        for col in numeric_cols:
            if method == "iqr":
                # Interquartile Range method
                Q1 = data[col].quantile(0.25)
                Q3 = data[col].quantile(0.75)
                IQR = Q3 - Q1
                
                lower_bound = Q1 - threshold * IQR
                upper_bound = Q3 + threshold * IQR
                
                outliers = (data[col] < lower_bound) | (data[col] > upper_bound)
                
            elif method == "zscore":
                # Z-score method
                z_scores = np.abs(stats.zscore(data[col].dropna()))
                outliers = pd.Series(False, index=data.index)
                outliers.loc[z_scores.index] = z_scores > threshold
            
            else:
                continue
            
            # Replace outliers with median
            if outliers.any():
                outlier_count = outliers.sum()
                median_val = data[col].median()
                data.loc[outliers, col] = median_val
                
                self.logger.debug(
                    f"Replaced {outlier_count} outliers in {col} with median"
                )
        
        return data
    
    def _validate_ranges(
        self,
        data: pd.DataFrame,
        data_type: str
    ) -> pd.DataFrame:
        """
        Validate data is within expected ranges
        
        Args:
            data: Input DataFrame
            data_type: Type of data
        
        Returns:
            Validated DataFrame
        """
        for col in data.columns:
            if col in self.validation_rules:
                rules = self.validation_rules[col]
                min_val = rules.get("min")
                max_val = rules.get("max")
                
                if min_val is not None:
                    invalid = data[col] < min_val
                    if invalid.any():
                        self.logger.warning(
                            f"{invalid.sum()} values in {col} below minimum {min_val}"
                        )
                        data.loc[invalid, col] = min_val
                
                if max_val is not None:
                    invalid = data[col] > max_val
                    if invalid.any():
                        self.logger.warning(
                            f"{invalid.sum()} values in {col} above maximum {max_val}"
                        )
                        data.loc[invalid, col] = max_val
        
        return data
    
    def _convert_types(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Convert data types appropriately
        
        Args:
            data: Input DataFrame
        
        Returns:
            DataFrame with correct types
        """
        # Convert date columns to datetime
        date_cols = [col for col in data.columns if 'date' in col.lower()]
        for col in date_cols:
            if not pd.api.types.is_datetime64_any_dtype(data[col]):
                try:
                    data[col] = pd.to_datetime(data[col])
                except Exception as e:
                    self.logger.warning(f"Could not convert {col} to datetime: {e}")
        
        # Convert numeric columns
        for col in data.columns:
            if data[col].dtype == 'object':
                try:
                    data[col] = pd.to_numeric(data[col], errors='ignore')
                except Exception:
                    pass
        
        return data
    
    def get_quality_report(self, data: pd.DataFrame) -> Dict:
        """
        Generate data quality report
        
        Args:
            data: DataFrame to analyze
        
        Returns:
            Quality report dictionary
        """
        report = {
            "total_records": len(data),
            "total_columns": len(data.columns),
            "missing_values": {},
            "data_types": {},
            "numeric_summary": {},
            "duplicate_count": data.duplicated().sum()
        }
        
        # Missing values
        for col in data.columns:
            missing_count = data[col].isnull().sum()
            if missing_count > 0:
                report["missing_values"][col] = {
                    "count": int(missing_count),
                    "percentage": float(missing_count / len(data) * 100)
                }
        
        # Data types
        report["data_types"] = data.dtypes.astype(str).to_dict()
        
        # Numeric summary
        numeric_cols = data.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            report["numeric_summary"][col] = {
                "mean": float(data[col].mean()),
                "median": float(data[col].median()),
                "std": float(data[col].std()),
                "min": float(data[col].min()),
                "max": float(data[col].max())
            }
        
        return report
