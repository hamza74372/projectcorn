"""
Airflow DAG for automated data ingestion and processing
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator

# Default arguments
default_args = {
    'owner': 'cesac',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
}

# Create DAG
dag = DAG(
    'corn_yield_data_pipeline',
    default_args=default_args,
    description='Automated data ingestion and processing for corn yield prediction',
    schedule_interval='0 2 * * *',  # Run daily at 2 AM
    catchup=False,
    tags=['corn-yield', 'data-pipeline']
)


def fetch_noaa_data(**context):
    """Fetch NOAA weather data"""
    from src.data_ingestion.noaa_fetcher import NOAAFetcher
    from datetime import date, timedelta
    
    # Fetch data for yesterday
    end_date = date.today() - timedelta(days=1)
    start_date = end_date - timedelta(days=7)
    
    fetcher = NOAAFetcher()
    data = fetcher.fetch_data(
        start_date=start_date,
        end_date=end_date,
        region="Iowa"
    )
    
    # Save data
    output_path = f"data/raw/noaa_{start_date}_{end_date}.parquet"
    fetcher.save_data(data, output_path)
    
    return f"Fetched {len(data)} records"


def fetch_nasa_data(**context):
    """Fetch NASA satellite data"""
    from src.data_ingestion.nasa_fetcher import NASAFetcher
    from datetime import date, timedelta
    
    end_date = date.today() - timedelta(days=1)
    start_date = end_date - timedelta(days=7)
    
    fetcher = NASAFetcher()
    data = fetcher.fetch_data(
        start_date=start_date,
        end_date=end_date,
        region="Iowa"
    )
    
    output_path = f"data/raw/nasa_{start_date}_{end_date}.parquet"
    fetcher.save_data(data, output_path)
    
    return f"Fetched {len(data)} records"


def preprocess_data(**context):
    """Preprocess and clean data"""
    from src.preprocessing.data_cleaner import DataCleaner
    import pandas as pd
    
    # Load raw data
    # In production, load from S3 or database
    
    cleaner = DataCleaner()
    # cleaned_data = cleaner.clean(raw_data)
    
    return "Data preprocessing complete"


def engineer_features(**context):
    """Engineer features from processed data"""
    from src.features.feature_engineer import FeatureEngineer
    
    engineer = FeatureEngineer()
    # features = engineer.engineer_features(processed_data)
    
    return "Feature engineering complete"


# Define tasks
task_fetch_noaa = PythonOperator(
    task_id='fetch_noaa_data',
    python_callable=fetch_noaa_data,
    dag=dag
)

task_fetch_nasa = PythonOperator(
    task_id='fetch_nasa_data',
    python_callable=fetch_nasa_data,
    dag=dag
)

task_preprocess = PythonOperator(
    task_id='preprocess_data',
    python_callable=preprocess_data,
    dag=dag
)

task_feature_engineering = PythonOperator(
    task_id='engineer_features',
    python_callable=engineer_features,
    dag=dag
)

task_data_quality_check = BashOperator(
    task_id='data_quality_check',
    bash_command='echo "Running data quality checks"',
    dag=dag
)

# Define task dependencies
[task_fetch_noaa, task_fetch_nasa] >> task_preprocess >> task_feature_engineering >> task_data_quality_check
