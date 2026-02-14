# Predictive Modeling of Extreme Weather Events and Corn Yield

## Project Overview
AI-driven decision-support system that forecasts extreme weather events (droughts, heatwaves, floods) across the U.S. Corn Belt and quantifies their impacts on corn yield.

## Key Objectives
- Predict drought, heatwave, and flood events with ≥85% accuracy
- Estimate regional corn yield losses (±10% error margin)
- Deliver forecasts with confidence intervals and explainable reasoning
- Automate real-time data ingestion, model retraining, and cloud deployment
- Build an interactive platform for decision support

## Project Structure
```
corn-yield-prediction/
├── config/                 # Configuration files
├── data/                   # Data storage
│   ├── raw/               # Raw data from sources
│   ├── processed/         # Cleaned and processed data
│   └── features/          # Engineered features
├── src/
│   ├── data_ingestion/    # Data collection pipelines
│   ├── preprocessing/     # Data cleaning and preparation
│   ├── features/          # Feature engineering
│   ├── models/            # Model architectures
│   ├── training/          # Training scripts
│   ├── evaluation/        # Evaluation metrics
│   ├── deployment/        # API and deployment
│   └── utils/             # Utility functions
├── notebooks/             # Jupyter notebooks for exploration
├── tests/                 # Unit and integration tests
├── docker/                # Docker configurations
├── airflow/               # Airflow DAGs
├── monitoring/            # Monitoring and logging
├── docs/                  # Documentation
└── scripts/               # Utility scripts
```

## Technology Stack
- **Languages**: Python 3.10+
- **ML/DL Frameworks**: TensorFlow 2.15, PyTorch 2.0, Scikit-learn
- **Data Processing**: Apache Spark 3.x, Pandas, NumPy
- **Orchestration**: Apache Airflow 2.x
- **Storage**: AWS S3, PostgreSQL
- **Deployment**: Docker, Kubernetes (EKS)
- **API**: FastAPI
- **Monitoring**: AWS CloudWatch, MLflow
- **Frontend**: Streamlit, Plotly, React.js

## Data Sources
- **NOAA**: Temperature, precipitation, drought indices
- **NASA POWER/MODIS/Landsat**: Radiation, soil moisture, NDVI
- **USDA NASS**: Corn yield, crop growth stages
- **ECMWF ERA5**: Reanalysis and forecast data

## Installation

### Prerequisites
```bash
python >= 3.10
docker >= 20.10
docker-compose >= 2.0
```

### Setup
```bash
# Clone the repository
git clone <repository-url>
cd corn-yield-prediction

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install development dependencies
pip install -r requirements-dev.txt
```

## Quick Start

### 1. Data Ingestion
```bash
python src/data_ingestion/fetch_data.py --source noaa --start-date 2000-01-01 --end-date 2024-12-31
```

### 2. Data Preprocessing
```bash
python src/preprocessing/preprocess.py --input data/raw --output data/processed
```

### 3. Feature Engineering
```bash
python src/features/engineer_features.py --input data/processed --output data/features
```

### 4. Model Training
```bash
python src/training/train.py --config config/model_config.yaml
```

### 5. Model Evaluation
```bash
python src/evaluation/evaluate.py --model-path models/best_model.pth
```

### 6. Start API Server
```bash
# Simple startup
python start_api.py

# Or with uvicorn
uvicorn src.deployment.api:app --host 0.0.0.0 --port 8000
```

### 7. Start Frontend

#### Option A: New Professional React Frontend (Recommended)
```bash
# Windows
start_new_frontend.bat

# Or manually
cd frontend-new
npm install
npm run dev
```

#### Option B: Legacy Streamlit Frontend
```bash
streamlit run frontend/app.py
```

**Or run everything at once:**
```bash
# Windows
run_all.bat

# Linux/Mac
chmod +x run_all.sh && ./run_all.sh
```

### Access Points
- **API Server**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **New React Frontend**: http://localhost:3000 ⭐ **Recommended**
- **Legacy Streamlit Dashboard**: http://localhost:8501

> 💡 **New Professional Frontend Available!**  
> We've completely redesigned the frontend with a modern, professional UI featuring proper sections, clean design, and responsive layout. See `FRONTEND_SETUP_GUIDE.md` and `NEW_FRONTEND_OVERVIEW.md` for details.

## Docker Deployment
```bash
# Build image
docker build -t corn-yield-prediction:latest -f docker/Dockerfile .

# Run container
docker-compose up -d
```

## Model Architecture

### Multi-Hazard Prediction
- **Input**: Multi-variable climate and soil data (temperature, precipitation, NDVI, soil moisture)
- **Architecture**: Stacked LSTM / Transformer encoders
- **Output 1**: Hazard probability & severity (classification)
- **Output 2**: Yield loss percentage (regression)

### Training Strategy
- Split: 70% train / 20% validation / 10% test
- Cross-validation: 5-fold time-series split
- Hyperparameter tuning: GridSearch + Bayesian Optimization

### Evaluation Metrics
- **Hazards**: Precision, Recall, F1-score, ROC-AUC
- **Yield**: RMSE, MAE, R²
- **Uncertainty**: Calibration error

## API Endpoints

### Forecast Endpoint
```bash
POST /api/v1/forecast
{
  "location": "Iowa",
  "date_range": ["2024-06-01", "2024-09-30"],
  "hazard_types": ["drought", "heatwave", "flood"]
}
```

### Yield Prediction Endpoint
```bash
POST /api/v1/predict-yield
{
  "location": "Iowa",
  "weather_conditions": {...},
  "crop_stage": "flowering"
}
```

## Monitoring
- Model drift detection
- Performance metrics tracking
- Automated retraining triggers
- CloudWatch dashboards

## Project Timeline

| Phase | Duration | Deliverables |
|-------|----------|--------------|
| Data Collection | 1 month | Data Inventory |
| Data Preparation | 2 months | Clean Dataset |
| Model Development | 3 months | AI Prototypes |
| Evaluation | 2 months | Validation Report |
| Deployment | 2 months | Working System |
| Maintenance | Ongoing | Seasonal Updates |

## Contributors
CESAC Team

## License
[Specify License]

## Contact
[Contact Information]
