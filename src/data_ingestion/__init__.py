"""Data ingestion modules for various data sources"""

from .base_fetcher import BaseFetcher
from .noaa_fetcher import NOAAFetcher
from .nasa_fetcher import NASAFetcher
from .usda_fetcher import USDAFetcher

__all__ = ['BaseFetcher', 'NOAAFetcher', 'NASAFetcher', 'USDAFetcher']
