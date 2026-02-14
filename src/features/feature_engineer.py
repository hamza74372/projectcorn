"""
Feature engineering for weather and crop data
"""

import pandas as pd
import numpy as np
from typing import List, Optional, Dict
from datetime import timedelta

from ..utils.logger import get_logger
from ..utils.config_loader import config_loader


class FeatureEngineer:
    """Engineer features from raw data"""
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize feature engineer
        
        Args:
            config: Optional configuration dictionary
        """
        self.logger = get_logger(self.__class__.__name__)
        
        if config is None:
            config = config_loader.load_config("model_config")
        
        self.feature_config = config.get("data", {}).get("features", {})
        self.temporal_lags = config.get("data", {}).get("features", {}).get(
            "temporal_lags", [1, 2, 4]
        )
    
    def engineer_features(
        self,
        data: pd.DataFrame,
        feature_types: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """
        Engineer all features
        
        Args:
            data: Input DataFrame with raw data
            feature_types: Optional list of feature types to engineer
        
        Returns:
            DataFrame with engineered features
        """
        self.logger.info("Engineering features")
        
        if data.empty:
            self.logger.warning("Empty DataFrame provided")
            return data
        
        # Create copy
        features = data.copy()
        
        # Sort by date if available
        if "date" in features.columns:
            features = features.sort_values("date")
        
        # Engineer derived features
        if feature_types is None or "derived" in feature_types:
            features = self._create_derived_features(features)
        
        # Create temporal lag features
        if feature_types is None or "temporal" in feature_types:
            features = self._create_temporal_lags(features)
        
        # Create aggregated features
        if feature_types is None or "aggregated" in feature_types:
            features = self._create_aggregated_features(features)
        
        # Create interaction features
        if feature_types is None or "interaction" in feature_types:
            features = self._create_interaction_features(features)
        
        self.logger.info(
            f"Feature engineering complete. {len(features.columns)} features created"
        )
        
        return features
    
    def _create_derived_features(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Create derived features from raw data
        
        Args:
            data: Input DataFrame
        
        Returns:
            DataFrame with derived features
        """
        # Heat Index
        if "temperature_mean" in data.columns and "humidity" in data.columns:
            data["heat_index"] = self._calculate_heat_index(
                data["temperature_mean"],
                data["humidity"]
            )
        
        # Rainfall Anomaly
        if "precipitation" in data.columns:
            data["rainfall_anomaly"] = self._calculate_anomaly(
                data["precipitation"]
            )
        
        # Drought Severity Index (Standardized Precipitation Index)
        if "precipitation" in data.columns:
            data["spi_30"] = self._calculate_spi(data["precipitation"], window=30)
            data["spi_90"] = self._calculate_spi(data["precipitation"], window=90)
        
        # Vegetation Health Index (NDVI anomaly)
        if "ndvi" in data.columns:
            data["vegetation_health_index"] = self._calculate_anomaly(
                data["ndvi"]
            )
        
        # Soil Water Deficit
        if "soil_moisture" in data.columns and "precipitation" in data.columns:
            data["soil_water_deficit"] = self._calculate_water_deficit(
                data["soil_moisture"],
                data["precipitation"]
            )
        
        # Growing Degree Days (GDD)
        if "temperature_max" in data.columns and "temperature_min" in data.columns:
            data["gdd"] = self._calculate_gdd(
                data["temperature_max"],
                data["temperature_min"],
                base_temp=10,
                max_temp=30
            )
        
        # Vapor Pressure Deficit
        if "temperature_mean" in data.columns and "humidity" in data.columns:
            data["vpd"] = self._calculate_vpd(
                data["temperature_mean"],
                data["humidity"]
            )
        
        return data
    
    def _calculate_heat_index(
        self,
        temperature: pd.Series,
        humidity: pd.Series
    ) -> pd.Series:
        """
        Calculate heat index
        
        Args:
            temperature: Temperature in Celsius
            humidity: Relative humidity (0-100)
        
        Returns:
            Heat index series
        """
        # Convert to Fahrenheit for calculation
        T = temperature * 9/5 + 32
        RH = humidity
        
        # Simplified heat index formula
        HI = 0.5 * (T + 61.0 + ((T - 68.0) * 1.2) + (RH * 0.094))
        
        # Convert back to Celsius
        HI = (HI - 32) * 5/9
        
        return HI
    
    def _calculate_anomaly(self, series: pd.Series) -> pd.Series:
        """
        Calculate anomaly (deviation from rolling mean)
        
        Args:
            series: Input series
        
        Returns:
            Anomaly series
        """
        rolling_mean = series.rolling(window=30, min_periods=1).mean()
        anomaly = series - rolling_mean
        return anomaly
    
    def _calculate_spi(
        self,
        precipitation: pd.Series,
        window: int = 30
    ) -> pd.Series:
        """
        Calculate Standardized Precipitation Index
        
        Args:
            precipitation: Precipitation series
            window: Rolling window in days
        
        Returns:
            SPI series
        """
        # Calculate rolling sum
        rolling_sum = precipitation.rolling(window=window, min_periods=1).sum()
        
        # Standardize
        mean = rolling_sum.mean()
        std = rolling_sum.std()
        
        spi = (rolling_sum - mean) / std
        
        return spi
    
    def _calculate_water_deficit(
        self,
        soil_moisture: pd.Series,
        precipitation: pd.Series
    ) -> pd.Series:
        """
        Calculate soil water deficit
        
        Args:
            soil_moisture: Soil moisture series
            precipitation: Precipitation series
        
        Returns:
            Water deficit series
        """
        # Simplified water balance
        # In production, use more sophisticated models
        field_capacity = soil_moisture.quantile(0.9)
        deficit = field_capacity - soil_moisture
        
        return deficit.clip(lower=0)
    
    def _calculate_gdd(
        self,
        temp_max: pd.Series,
        temp_min: pd.Series,
        base_temp: float = 10,
        max_temp: float = 30
    ) -> pd.Series:
        """
        Calculate Growing Degree Days
        
        Args:
            temp_max: Maximum temperature
            temp_min: Minimum temperature
            base_temp: Base temperature for crop growth
            max_temp: Maximum effective temperature
        
        Returns:
            GDD series
        """
        # Average temperature
        temp_avg = (temp_max + temp_min) / 2
        
        # Clip to base and max temperatures
        temp_avg = temp_avg.clip(lower=base_temp, upper=max_temp)
        
        # Calculate GDD
        gdd = temp_avg - base_temp
        gdd = gdd.clip(lower=0)
        
        return gdd
    
    def _calculate_vpd(
        self,
        temperature: pd.Series,
        humidity: pd.Series
    ) -> pd.Series:
        """
        Calculate Vapor Pressure Deficit
        
        Args:
            temperature: Temperature in Celsius
            humidity: Relative humidity (0-100)
        
        Returns:
            VPD series in kPa
        """
        # Saturation vapor pressure (kPa)
        es = 0.6108 * np.exp((17.27 * temperature) / (temperature + 237.3))
        
        # Actual vapor pressure
        ea = es * (humidity / 100)
        
        # VPD
        vpd = es - ea
        
        return vpd
    
    def _create_temporal_lags(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Create lagged features
        
        Args:
            data: Input DataFrame
        
        Returns:
            DataFrame with lagged features
        """
        if "date" not in data.columns:
            self.logger.warning("No date column found, skipping temporal lags")
            return data
        
        # Select numeric columns for lagging
        numeric_cols = data.select_dtypes(include=[np.number]).columns.tolist()
        
        # Remove columns that shouldn't be lagged
        exclude_cols = ["year", "month", "day", "latitude", "longitude"]
        numeric_cols = [col for col in numeric_cols if col not in exclude_cols]
        
        # Create lags
        for lag in self.temporal_lags:
            for col in numeric_cols:
                lag_col_name = f"{col}_lag_{lag}"
                data[lag_col_name] = data[col].shift(lag)
        
        return data
    
    def _create_aggregated_features(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Create aggregated features (rolling statistics)
        
        Args:
            data: Input DataFrame
        
        Returns:
            DataFrame with aggregated features
        """
        if "date" not in data.columns:
            return data
        
        # Select numeric columns
        numeric_cols = data.select_dtypes(include=[np.number]).columns.tolist()
        exclude_cols = ["year", "month", "day", "latitude", "longitude"]
        numeric_cols = [col for col in numeric_cols if col not in exclude_cols]
        
        # Rolling windows
        windows = [7, 14, 30]
        
        for window in windows:
            for col in numeric_cols:
                # Rolling mean
                data[f"{col}_rolling_mean_{window}d"] = (
                    data[col].rolling(window=window, min_periods=1).mean()
                )
                
                # Rolling std
                data[f"{col}_rolling_std_{window}d"] = (
                    data[col].rolling(window=window, min_periods=1).std()
                )
        
        return data
    
    def _create_interaction_features(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Create interaction features
        
        Args:
            data: Input DataFrame
        
        Returns:
            DataFrame with interaction features
        """
        # Temperature * Precipitation interaction
        if "temperature_mean" in data.columns and "precipitation" in data.columns:
            data["temp_precip_interaction"] = (
                data["temperature_mean"] * data["precipitation"]
            )
        
        # Temperature * Humidity interaction
        if "temperature_mean" in data.columns and "humidity" in data.columns:
            data["temp_humidity_interaction"] = (
                data["temperature_mean"] * data["humidity"]
            )
        
        # NDVI * Soil Moisture interaction
        if "ndvi" in data.columns and "soil_moisture" in data.columns:
            data["ndvi_soil_interaction"] = (
                data["ndvi"] * data["soil_moisture"]
            )
        
        return data
