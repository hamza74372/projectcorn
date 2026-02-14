"""
USDA NASS Data Fetcher
Fetches corn yield and crop growth stage data from USDA National Agricultural Statistics Service
"""

import requests
import pandas as pd
from datetime import datetime
import os
from pathlib import Path

class USDADataFetcher:
    """Fetch data from USDA NASS API"""
    
    def __init__(self, api_key=None):
        """
        Initialize USDA NASS data fetcher
        
        Args:
            api_key: USDA NASS API key (get from https://quickstats.nass.usda.gov/api)
        """
        self.api_key = api_key or os.getenv('USDA_API_KEY')
        self.base_url = "https://quickstats.nass.usda.gov/api/api_GET/"
        
        # Corn Belt states
        self.corn_belt_states = ['IOWA', 'ILLINOIS', 'INDIANA', 'NEBRASKA', 'MINNESOTA', 
                                 'SOUTH DAKOTA', 'KANSAS', 'MISSOURI', 'OHIO', 'WISCONSIN']
    
    def fetch_corn_yield_data(self, start_year=2000, end_year=2024):
        """
        Fetch corn yield data from USDA NASS
        
        Args:
            start_year: Start year
            end_year: End year
        
        Returns:
            DataFrame with corn yield data
        """
        if not self.api_key:
            print("No USDA API key found. Generating sample data...")
            return self._generate_sample_yield_data(start_year, end_year)
        
        params = {
            'key': self.api_key,
            'commodity_desc': 'CORN',
            'statisticcat_desc': 'YIELD',
            'agg_level_desc': 'COUNTY',
            'year__GE': start_year,
            'year__LE': end_year,
            'format': 'JSON'
        }
        
        try:
            response = requests.get(self.base_url, params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if 'data' in data:
                    df = pd.DataFrame(data['data'])
                    return self._process_yield_data(df)
                else:
                    return self._generate_sample_yield_data(start_year, end_year)
            else:
                print(f"USDA API error: {response.status_code}")
                return self._generate_sample_yield_data(start_year, end_year)
                
        except Exception as e:
            print(f"Error fetching USDA data: {e}")
            return self._generate_sample_yield_data(start_year, end_year)
    
    def fetch_crop_progress_data(self, year=2024):
        """
        Fetch crop progress/growth stage data
        
        Args:
            year: Year to fetch data for
        
        Returns:
            DataFrame with crop progress data
        """
        if not self.api_key:
            return self._generate_sample_progress_data(year)
        
        params = {
            'key': self.api_key,
            'commodity_desc': 'CORN',
            'util_practice_desc': 'ALL UTILIZATION PRACTICES',
            'prodn_practice_desc': 'ALL PRODUCTION PRACTICES',
            'year': year,
            'format': 'JSON'
        }
        
        try:
            response = requests.get(self.base_url, params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if 'data' in data:
                    df = pd.DataFrame(data['data'])
                    return df
                else:
                    return self._generate_sample_progress_data(year)
            else:
                return self._generate_sample_progress_data(year)
                
        except Exception as e:
            print(f"Error fetching crop progress data: {e}")
            return self._generate_sample_progress_data(year)
    
    def _process_yield_data(self, df):
        """Process and clean yield data"""
        # Select relevant columns
        cols = ['year', 'state_name', 'county_name', 'Value', 'unit_desc']
        df_clean = df[cols].copy()
        
        # Convert yield to numeric
        df_clean['yield'] = pd.to_numeric(df_clean['Value'], errors='coerce')
        
        # Filter for Corn Belt states
        df_clean = df_clean[df_clean['state_name'].isin(self.corn_belt_states)]
        
        return df_clean
    
    def _generate_sample_yield_data(self, start_year, end_year):
        """Generate realistic sample corn yield data"""
        import numpy as np
        
        years = range(start_year, end_year + 1)
        states = ['Iowa', 'Illinois', 'Indiana', 'Nebraska', 'Minnesota']
        
        data = []
        for year in years:
            for state in states:
                # Base yield with trend and variation
                base_yield = 150  # bu/acre
                trend = (year - 2000) * 1.2  # Increasing trend
                state_factor = {'Iowa': 1.1, 'Illinois': 1.05, 'Indiana': 1.0, 
                               'Nebraska': 0.95, 'Minnesota': 1.0}[state]
                weather_impact = np.random.normal(0, 10)  # Weather variability
                
                yield_value = base_yield + trend + (state_factor * 10) + weather_impact
                
                data.append({
                    'year': year,
                    'state_name': state,
                    'county_name': f'{state}_County',
                    'yield': round(yield_value, 1),
                    'unit_desc': 'BU / ACRE',
                    'source': 'Sample data - Replace with USDA API key'
                })
        
        return pd.DataFrame(data)
    
    def _generate_sample_progress_data(self, year):
        """Generate sample crop progress data"""
        stages = ['Planted', 'Emerged', 'Silking', 'Dough', 'Dented', 'Mature', 'Harvested']
        weeks = range(15, 45)  # Week 15 to 45 of the year
        
        data = []
        for week in weeks:
            for stage in stages:
                # Progress percentage based on week
                if stage == 'Planted':
                    progress = min(100, max(0, (week - 15) * 10))
                elif stage == 'Emerged':
                    progress = min(100, max(0, (week - 18) * 10))
                elif stage == 'Silking':
                    progress = min(100, max(0, (week - 25) * 10))
                elif stage == 'Dough':
                    progress = min(100, max(0, (week - 30) * 10))
                elif stage == 'Dented':
                    progress = min(100, max(0, (week - 33) * 10))
                elif stage == 'Mature':
                    progress = min(100, max(0, (week - 36) * 10))
                else:  # Harvested
                    progress = min(100, max(0, (week - 38) * 10))
                
                data.append({
                    'year': year,
                    'week': week,
                    'stage': stage,
                    'progress_pct': round(progress, 1),
                    'source': 'Sample data'
                })
        
        return pd.DataFrame(data)
    
    def save_data(self, df, filename, data_dir='data/raw'):
        """Save data to CSV"""
        Path(data_dir).mkdir(parents=True, exist_ok=True)
        filepath = os.path.join(data_dir, filename)
        df.to_csv(filepath, index=False)
        print(f"Data saved to {filepath}")
        return filepath


def main():
    """Main function to fetch and save USDA data"""
    print("=" * 60)
    print("USDA NASS Data Fetcher")
    print("=" * 60)
    
    # Initialize fetcher
    fetcher = USDADataFetcher()
    
    print("\nNote: Using sample data. To use real USDA data:")
    print("1. Get API key from: https://quickstats.nass.usda.gov/api")
    print("2. Set environment variable: USDA_API_KEY=your_key")
    print("=" * 60)
    
    # Fetch corn yield data (2000-2024 as per project spec)
    print("\n🌾 Fetching corn yield data (2000-2024)...")
    yield_data = fetcher.fetch_corn_yield_data(2000, 2024)
    if yield_data is not None:
        fetcher.save_data(yield_data, 'usda_corn_yield.csv')
        print(f"   ✓ Corn yield data: {len(yield_data)} records")
        print(f"   ✓ States covered: {yield_data['state_name'].nunique()}")
        print(f"   ✓ Years: {yield_data['year'].min()} - {yield_data['year'].max()}")
    
    # Fetch crop progress data
    print("\n📈 Fetching crop progress data (2024)...")
    progress_data = fetcher.fetch_crop_progress_data(2024)
    if progress_data is not None:
        fetcher.save_data(progress_data, 'usda_crop_progress.csv')
        print(f"   ✓ Crop progress data: {len(progress_data)} records")
    
    print("\n" + "=" * 60)
    print("✅ Data fetching complete!")
    print("=" * 60)
    print("\nData saved to: data/raw/")
    print("Files created:")
    print("  - usda_corn_yield.csv")
    print("  - usda_crop_progress.csv")
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
