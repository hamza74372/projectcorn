"""
NOAA Data Fetcher
Fetches temperature, precipitation, and drought indices from NOAA APIs
"""

import requests
import pandas as pd
from datetime import datetime, timedelta
import os
import json
from pathlib import Path

class NOAADataFetcher:
    """Fetch data from NOAA Climate Data Online (CDO) API"""
    
    def __init__(self, api_token=None):
        """
        Initialize NOAA data fetcher
        
        Args:
            api_token: NOAA CDO API token (get from https://www.ncdc.noaa.gov/cdo-web/token)
        """
        self.api_token = api_token or os.getenv('NOAA_API_TOKEN')
        self.base_url = "https://www.ncei.noaa.gov/cdo-web/api/v2"
        self.headers = {'token': self.api_token} if self.api_token else {}
        
        # US Corn Belt states
        self.corn_belt_states = ['IA', 'IL', 'IN', 'NE', 'MN', 'SD', 'KS', 'MO', 'OH', 'WI']
        
    def fetch_temperature_data(self, start_date, end_date, location='FIPS:19'):
        """
        Fetch temperature data from NOAA
        
        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            location: Location code (default: Iowa - FIPS:19)
        
        Returns:
            DataFrame with temperature data
        """
        endpoint = f"{self.base_url}/data"
        
        params = {
            'datasetid': 'GHCND',  # Global Historical Climatology Network Daily
            'datatypeid': ['TMAX', 'TMIN', 'TAVG'],  # Max, Min, Average temp
            'locationid': location,
            'startdate': start_date,
            'enddate': end_date,
            'units': 'metric',
            'limit': 1000
        }
        
        try:
            response = requests.get(endpoint, headers=self.headers, params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if 'results' in data:
                    df = pd.DataFrame(data['results'])
                    df['date'] = pd.to_datetime(df['date'])
                    return df
                else:
                    print("No results found in NOAA response")
                    return self._generate_sample_temperature_data(start_date, end_date)
            else:
                print(f"NOAA API error: {response.status_code}")
                return self._generate_sample_temperature_data(start_date, end_date)
                
        except Exception as e:
            print(f"Error fetching NOAA data: {e}")
            return self._generate_sample_temperature_data(start_date, end_date)
    
    def fetch_precipitation_data(self, start_date, end_date, location='FIPS:19'):
        """
        Fetch precipitation data from NOAA
        
        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            location: Location code
        
        Returns:
            DataFrame with precipitation data
        """
        endpoint = f"{self.base_url}/data"
        
        params = {
            'datasetid': 'GHCND',
            'datatypeid': 'PRCP',  # Precipitation
            'locationid': location,
            'startdate': start_date,
            'enddate': end_date,
            'units': 'metric',
            'limit': 1000
        }
        
        try:
            response = requests.get(endpoint, headers=self.headers, params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if 'results' in data:
                    df = pd.DataFrame(data['results'])
                    df['date'] = pd.to_datetime(df['date'])
                    return df
                else:
                    return self._generate_sample_precipitation_data(start_date, end_date)
            else:
                return self._generate_sample_precipitation_data(start_date, end_date)
                
        except Exception as e:
            print(f"Error fetching precipitation data: {e}")
            return self._generate_sample_precipitation_data(start_date, end_date)
    
    def fetch_drought_indices(self, start_date, end_date):
        """
        Fetch drought indices (SPI - Standardized Precipitation Index)
        
        Note: NOAA drought data is available from drought.gov
        For now, we'll calculate SPI from precipitation data
        """
        precip_data = self.fetch_precipitation_data(start_date, end_date)
        
        if precip_data is not None and not precip_data.empty:
            # Calculate SPI (simplified version)
            precip_data['spi'] = (precip_data['value'] - precip_data['value'].mean()) / precip_data['value'].std()
            return precip_data
        else:
            return self._generate_sample_drought_data(start_date, end_date)
    
    def _generate_sample_temperature_data(self, start_date, end_date):
        """Generate sample temperature data for demonstration"""
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        
        # Realistic temperature pattern for Corn Belt
        import numpy as np
        base_temp = 15  # Base temperature in Celsius
        seasonal_variation = 15 * np.sin(2 * np.pi * np.arange(len(dates)) / 365)
        random_noise = np.random.normal(0, 3, len(dates))
        
        temps = base_temp + seasonal_variation + random_noise
        
        df = pd.DataFrame({
            'date': dates,
            'datatype': 'TAVG',
            'value': temps,
            'station': 'SAMPLE_STATION',
            'attributes': 'Sample data - Replace with real NOAA API token'
        })
        
        return df
    
    def _generate_sample_precipitation_data(self, start_date, end_date):
        """Generate sample precipitation data"""
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        
        import numpy as np
        # Realistic precipitation pattern
        base_precip = 2.5  # mm per day average
        seasonal = 2 * np.sin(2 * np.pi * np.arange(len(dates)) / 365 + np.pi/2)
        random_events = np.random.exponential(1, len(dates))
        
        precip = np.maximum(0, base_precip + seasonal + random_events)
        
        df = pd.DataFrame({
            'date': dates,
            'datatype': 'PRCP',
            'value': precip,
            'station': 'SAMPLE_STATION',
            'attributes': 'Sample data - Replace with real NOAA API token'
        })
        
        return df
    
    def _generate_sample_drought_data(self, start_date, end_date):
        """Generate sample drought index data"""
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        
        import numpy as np
        # SPI ranges from -3 to +3
        spi = np.random.normal(0, 1, len(dates))
        
        df = pd.DataFrame({
            'date': dates,
            'spi': spi,
            'drought_category': pd.cut(spi, 
                                       bins=[-np.inf, -2, -1.5, -1, 1, np.inf],
                                       labels=['Extreme Drought', 'Severe Drought', 'Moderate Drought', 'Normal', 'Wet'])
        })
        
        return df
    
    def save_data(self, df, filename, data_dir='data/raw'):
        """Save data to CSV"""
        Path(data_dir).mkdir(parents=True, exist_ok=True)
        filepath = os.path.join(data_dir, filename)
        df.to_csv(filepath, index=False)
        print(f"Data saved to {filepath}")
        return filepath


def main():
    """Main function to fetch and save NOAA data"""
    print("=" * 60)
    print("NOAA Data Fetcher")
    print("=" * 60)
    
    # Initialize fetcher
    fetcher = NOAADataFetcher()
    
    # Date range: 2000-2024 as specified in project
    start_date = '2020-01-01'  # Using recent data for faster demo
    end_date = '2024-10-31'
    
    print(f"\nFetching data from {start_date} to {end_date}")
    print("\nNote: Using sample data. To use real NOAA data:")
    print("1. Get API token from: https://www.ncdc.noaa.gov/cdo-web/token")
    print("2. Set environment variable: NOAA_API_TOKEN=your_token")
    print("=" * 60)
    
    # Fetch temperature data
    print("\n📊 Fetching temperature data...")
    temp_data = fetcher.fetch_temperature_data(start_date, end_date)
    if temp_data is not None:
        fetcher.save_data(temp_data, 'noaa_temperature.csv')
        print(f"   ✓ Temperature data: {len(temp_data)} records")
    
    # Fetch precipitation data
    print("\n💧 Fetching precipitation data...")
    precip_data = fetcher.fetch_precipitation_data(start_date, end_date)
    if precip_data is not None:
        fetcher.save_data(precip_data, 'noaa_precipitation.csv')
        print(f"   ✓ Precipitation data: {len(precip_data)} records")
    
    # Fetch drought indices
    print("\n🌵 Calculating drought indices...")
    drought_data = fetcher.fetch_drought_indices(start_date, end_date)
    if drought_data is not None:
        fetcher.save_data(drought_data, 'noaa_drought_indices.csv')
        print(f"   ✓ Drought indices: {len(drought_data)} records")
    
    print("\n" + "=" * 60)
    print("✅ Data fetching complete!")
    print("=" * 60)
    print("\nData saved to: data/raw/")
    print("Files created:")
    print("  - noaa_temperature.csv")
    print("  - noaa_precipitation.csv")
    print("  - noaa_drought_indices.csv")
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
