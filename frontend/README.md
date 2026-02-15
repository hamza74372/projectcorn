# AgriYield AI - Frontend Dashboard

Interactive multi-crop prediction dashboard for the Corn & Soybean Yield Prediction System.

## Features

### 🌾 Multi-Crop Support
- **Unified Interface**: Seamlessly toggle between **Corn** and **Soybean** modes via the sidebar.
- **Dynamic Dashboards**: Context-aware metrics, visualizations, and color themes for each crop type.

### 🌽 Corn Mode (API Connected)
- **Dashboard**: Real-time overview with key metrics and visualizations.
- **Weather Forecast**: Predict extreme weather events (drought, heatwave, flood) using live API data.
- **Yield Prediction**: Estimate corn yield losses based on environmental conditions (Temperature, Precipitation, Soil Moisture).
- **Analytics**: Historical trends, model performance, and risk analysis for the US Corn Belt.

### 🫘 Soybean Mode (Local ML)
- **Trait-Based Prediction**: Predict yield based on biological traits (Plant Height, Pods, Biological Weight, Seeds per Pod).
- **Offline Capability**: Uses a local Random Forest model trained on the `Advanced Soybean Agricultural Dataset`.
- **Deep Analytics**: Explore feature correlations, yield distributions, and trait impact analysis.
- **System Info**: Model specifications and dataset statistics.

## Installation

1. Navigate to the project root:
   ```bash
   cd ..
Install dependencies:

Bash
pip install -r requirements.txt
Data Requirement: Ensure soybean_dataset.csv (or Advanced Soybean Agricultural Dataset.csv) is present in the data/raw/ folder or the project root.

Running the Application
This system supports a hybrid mode. The Corn module requires the backend API, while the Soybean module works independently.

Option 1: Quick Start (Windows Recommended)
Run the startup script from the project root to launch both the API and Frontend:

Bash
.\start_streamlit.bat
Option 2: Manual Start
Start the API Server (Required for Corn data):

Bash
python start_api.py
Start the Frontend (In a new terminal):

Bash
cd frontend
streamlit run app.py
The application will open in your browser at http://localhost:8501.

Usage Guide

1. Select Crop
Use the radio button at the top of the Navigation Panel (Sidebar) to switch modes:

Corn: Focuses on weather patterns and regional yield data.

Soybean: Focuses on plant biology and local dataset analysis.

2. Dashboard
View overview metrics and trends specific to the selected crop.

3. Weather Forecast (Corn)
Select location and date range.

Choose hazard types to forecast.

Adjust confidence level and click "Generate Forecast".

4. Yield Prediction
Corn: Select location, crop stage, and input weather conditions to predict yield loss.

Soybean: Adjust sliders for Plant Height, Number of Pods, and Biological Weight to predict yield in kg/ha.

5. Analytics
Explore historical data, feature distributions, and model performance metrics.

Configuration
Corn API: The frontend connects to http://localhost:8000 by default. To change this, edit the API_BASE_URL variable in app.py.

Soybean Data: The app automatically searches for the soybean CSV file in data/raw/, data/, or the current directory.

Screenshots
The dashboard includes:

🗺️ Interactive Maps (Corn Risk Analysis)
📈 Real-time Predictions (Yield & Weather)
📉 Feature Importance (Soybean Traits)
📊 Historical Trends (Yield Data)
🟢 Confidence Intervals (Model reliability metrics)