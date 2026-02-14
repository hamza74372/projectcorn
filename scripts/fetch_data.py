"""
Script to fetch data from various sources
"""

import argparse
import sys
from pathlib import Path
from datetime import datetime, date

# Add src to path
sys.path.append(str(Path(__file__).parent.parent))

from src.data_ingestion.noaa_fetcher import NOAAFetcher
from src.data_ingestion.nasa_fetcher import NASAFetcher
from src.data_ingestion.usda_fetcher import USDAFetcher
from src.utils.logger import setup_logger


def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="Fetch data from various sources"
    )
    
    parser.add_argument(
        "--source",
        type=str,
        required=True,
        choices=["noaa", "nasa", "usda", "all"],
        help="Data source to fetch from"
    )
    
    parser.add_argument(
        "--start-date",
        type=str,
        required=True,
        help="Start date (YYYY-MM-DD)"
    )
    
    parser.add_argument(
        "--end-date",
        type=str,
        required=True,
        help="End date (YYYY-MM-DD)"
    )
    
    parser.add_argument(
        "--region",
        type=str,
        default="Iowa",
        help="Geographic region"
    )
    
    parser.add_argument(
        "--output-dir",
        type=str,
        default="data/raw",
        help="Output directory for fetched data"
    )
    
    return parser.parse_args()


def fetch_noaa_data(start_date, end_date, region, output_dir, logger):
    """Fetch NOAA data"""
    logger.info("Fetching NOAA data")
    
    fetcher = NOAAFetcher()
    data = fetcher.fetch_data(
        start_date=start_date,
        end_date=end_date,
        region=region
    )
    
    if not data.empty:
        output_path = output_dir / f"noaa_{region}_{start_date}_{end_date}.parquet"
        fetcher.save_data(data, output_path)
        logger.info(f"NOAA data saved: {len(data)} records")
    else:
        logger.warning("No NOAA data fetched")


def fetch_nasa_data(start_date, end_date, region, output_dir, logger):
    """Fetch NASA data"""
    logger.info("Fetching NASA data")
    
    fetcher = NASAFetcher()
    data = fetcher.fetch_data(
        start_date=start_date,
        end_date=end_date,
        region=region
    )
    
    if not data.empty:
        output_path = output_dir / f"nasa_{region}_{start_date}_{end_date}.parquet"
        fetcher.save_data(data, output_path)
        logger.info(f"NASA data saved: {len(data)} records")
    else:
        logger.warning("No NASA data fetched")


def fetch_usda_data(start_date, end_date, region, output_dir, logger):
    """Fetch USDA data"""
    logger.info("Fetching USDA data")
    
    fetcher = USDAFetcher()
    
    # Fetch yield data
    yield_data = fetcher.fetch_yield_data(
        start_date=start_date,
        end_date=end_date,
        region=region
    )
    
    if not yield_data.empty:
        output_path = output_dir / f"usda_yield_{region}_{start_date}_{end_date}.parquet"
        fetcher.save_data(yield_data, output_path)
        logger.info(f"USDA yield data saved: {len(yield_data)} records")
    
    # Fetch crop progress data
    progress_data = fetcher.fetch_crop_progress(
        start_date=start_date,
        end_date=end_date,
        region=region
    )
    
    if not progress_data.empty:
        output_path = output_dir / f"usda_progress_{region}_{start_date}_{end_date}.parquet"
        fetcher.save_data(progress_data, output_path)
        logger.info(f"USDA progress data saved: {len(progress_data)} records")


def main():
    """Main function"""
    args = parse_args()
    
    # Setup logger
    logger = setup_logger("fetch_data", log_level="INFO")
    logger.info("Starting data fetch")
    
    # Parse dates
    start_date = datetime.strptime(args.start_date, "%Y-%m-%d").date()
    end_date = datetime.strptime(args.end_date, "%Y-%m-%d").date()
    
    # Create output directory
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Fetch data based on source
    if args.source == "noaa" or args.source == "all":
        fetch_noaa_data(start_date, end_date, args.region, output_dir, logger)
    
    if args.source == "nasa" or args.source == "all":
        fetch_nasa_data(start_date, end_date, args.region, output_dir, logger)
    
    if args.source == "usda" or args.source == "all":
        fetch_usda_data(start_date, end_date, args.region, output_dir, logger)
    
    logger.info("Data fetch complete")


if __name__ == "__main__":
    main()
