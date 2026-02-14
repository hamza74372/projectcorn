"""
Master Data Fetcher
Fetches all required datasets for the Corn Yield Prediction System
Data Sources: NOAA, USDA NASS, NASA (simulated), ECMWF (simulated)
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.data_ingestion.fetch_noaa_data import NOAADataFetcher
from src.data_ingestion.fetch_usda_data import USDADataFetcher
import pandas as pd
from pathlib import Path

def main():
    """Fetch all datasets"""
    print("\n" + "=" * 70)
    print(" " * 15 + "CORN YIELD PREDICTION SYSTEM")
    print(" " * 20 + "Data Fetcher")
    print("=" * 70)
    
    print("\n📋 Project Specifications:")
    print("   • Time Range: 2000-2024")
    print("   • Spatial Resolution: County-level")
    print("   • Target: U.S. Corn Belt (IA, IL, IN, NE, MN, SD, KS, MO, OH, WI)")
    print("   • Data Volume: ~1-2 TB historical + 10-50 GB/month updates")
    
    print("\n📊 Data Sources:")
    print("   1. NOAA - Temperature, precipitation, drought indices")
    print("   2. NASA POWER/MODIS - Radiation, soil moisture, NDVI")
    print("   3. USDA NASS - Corn yield, crop growth stages")
    print("   4. ECMWF ERA5 - Reanalysis and forecast data")
    
    print("\n" + "=" * 70)
    
    # Create data directory
    Path('data/raw').mkdir(parents=True, exist_ok=True)
    
    # 1. Fetch NOAA Data
    print("\n" + "=" * 70)
    print("1️⃣  FETCHING NOAA DATA")
    print("=" * 70)
    
    noaa_fetcher = NOAADataFetcher()
    
    print("\n📊 Temperature Data...")
    temp_data = noaa_fetcher.fetch_temperature_data('2020-01-01', '2024-10-31')
    if temp_data is not None:
        noaa_fetcher.save_data(temp_data, 'noaa_temperature.csv')
        print(f"   ✓ Records: {len(temp_data)}")
        print(f"   ✓ Date range: {temp_data['date'].min()} to {temp_data['date'].max()}")
    
    print("\n💧 Precipitation Data...")
    precip_data = noaa_fetcher.fetch_precipitation_data('2020-01-01', '2024-10-31')
    if precip_data is not None:
        noaa_fetcher.save_data(precip_data, 'noaa_precipitation.csv')
        print(f"   ✓ Records: {len(precip_data)}")
    
    print("\n🌵 Drought Indices...")
    drought_data = noaa_fetcher.fetch_drought_indices('2020-01-01', '2024-10-31')
    if drought_data is not None:
        noaa_fetcher.save_data(drought_data, 'noaa_drought_indices.csv')
        print(f"   ✓ Records: {len(drought_data)}")
    
    # 2. Fetch USDA Data
    print("\n" + "=" * 70)
    print("2️⃣  FETCHING USDA NASS DATA")
    print("=" * 70)
    
    usda_fetcher = USDADataFetcher()
    
    print("\n🌾 Corn Yield Data (2000-2024)...")
    yield_data = usda_fetcher.fetch_corn_yield_data(2000, 2024)
    if yield_data is not None:
        usda_fetcher.save_data(yield_data, 'usda_corn_yield.csv')
        print(f"   ✓ Records: {len(yield_data)}")
        print(f"   ✓ States: {yield_data['state_name'].nunique()}")
        print(f"   ✓ Years: {yield_data['year'].min()} - {yield_data['year'].max()}")
        print(f"   ✓ Avg Yield: {yield_data['yield'].mean():.1f} bu/acre")
    
    print("\n📈 Crop Progress Data...")
    progress_data = usda_fetcher.fetch_crop_progress_data(2024)
    if progress_data is not None:
        usda_fetcher.save_data(progress_data, 'usda_crop_progress.csv')
        print(f"   ✓ Records: {len(progress_data)}")
    
    # 3. Generate NASA Data (Simulated)
    print("\n" + "=" * 70)
    print("3️⃣  GENERATING NASA DATA (Simulated)")
    print("=" * 70)
    print("\n🛰️  NASA POWER/MODIS/Landsat data...")
    print("   Note: Real NASA data requires NASA POWER API")
    print("   Generating sample data for: Radiation, Soil Moisture, NDVI")
    
    # Generate sample NASA data
    dates = pd.date_range('2020-01-01', '2024-10-31', freq='D')
    import numpy as np
    
    nasa_data = pd.DataFrame({
        'date': dates,
        'solar_radiation': np.random.uniform(10, 30, len(dates)),  # MJ/m²/day
        'soil_moisture': np.random.uniform(0.2, 0.5, len(dates)),  # m³/m³
        'ndvi': np.random.uniform(0.3, 0.9, len(dates)),  # Normalized Difference Vegetation Index
        'source': 'Sample data - Replace with NASA POWER API'
    })
    
    nasa_data.to_csv('data/raw/nasa_satellite_data.csv', index=False)
    print(f"   ✓ Records: {len(nasa_data)}")
    print(f"   ✓ Saved to: data/raw/nasa_satellite_data.csv")
    
    # 4. Generate ECMWF Data (Simulated)
    print("\n" + "=" * 70)
    print("4️⃣  GENERATING ECMWF ERA5 DATA (Simulated)")
    print("=" * 70)
    print("\n🌍 ECMWF ERA5 reanalysis data...")
    print("   Note: Real ECMWF data requires CDS API access")
    print("   Generating sample forecast data")
    
    ecmwf_data = pd.DataFrame({
        'date': dates,
        'temperature_2m': np.random.uniform(5, 30, len(dates)),  # °C
        'precipitation_sum': np.random.exponential(2, len(dates)),  # mm
        'wind_speed_10m': np.random.uniform(2, 15, len(dates)),  # m/s
        'relative_humidity': np.random.uniform(40, 90, len(dates)),  # %
        'source': 'Sample data - Replace with ECMWF CDS API'
    })
    
    ecmwf_data.to_csv('data/raw/ecmwf_era5_data.csv', index=False)
    print(f"   ✓ Records: {len(ecmwf_data)}")
    print(f"   ✓ Saved to: data/raw/ecmwf_era5_data.csv")
    
    # Summary
    print("\n" + "=" * 70)
    print("✅ DATA FETCHING COMPLETE!")
    print("=" * 70)
    
    print("\n📁 Files Created in data/raw/:")
    print("   1. noaa_temperature.csv")
    print("   2. noaa_precipitation.csv")
    print("   3. noaa_drought_indices.csv")
    print("   4. usda_corn_yield.csv")
    print("   5. usda_crop_progress.csv")
    print("   6. nasa_satellite_data.csv")
    print("   7. ecmwf_era5_data.csv")
    
    print("\n📊 Data Summary:")
    print(f"   • Temperature records: {len(temp_data) if temp_data is not None else 0}")
    print(f"   • Precipitation records: {len(precip_data) if precip_data is not None else 0}")
    print(f"   • Yield records: {len(yield_data) if yield_data is not None else 0}")
    print(f"   • Total data points: ~{(len(temp_data) if temp_data is not None else 0) + (len(precip_data) if precip_data is not None else 0) + (len(yield_data) if yield_data is not None else 0) + len(nasa_data) + len(ecmwf_data):,}")
    
    print("\n🔑 To Use Real APIs:")
    print("   • NOAA: https://www.ncdc.noaa.gov/cdo-web/token")
    print("   • USDA: https://quickstats.nass.usda.gov/api")
    print("   • NASA: https://power.larc.nasa.gov/api/")
    print("   • ECMWF: https://cds.climate.copernicus.eu/api-how-to")
    
    print("\n" + "=" * 70)
    print("🚀 Ready to train models with this data!")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
