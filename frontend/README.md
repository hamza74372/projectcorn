# Corn Yield Prediction - Streamlit Frontend

Interactive dashboard for the Corn Yield Prediction System.

## Features

- 🏠 **Dashboard**: Overview with key metrics and visualizations
- 🌦️ **Weather Forecast**: Predict extreme weather events (drought, heatwave, flood)
- 🌾 **Yield Prediction**: Estimate corn yield losses based on conditions
- 📊 **Analytics**: Historical trends and model performance
- ℹ️ **About**: System information and documentation

## Installation

```bash
# Install dependencies
pip install -r requirements.txt
```

## Running the Application

```bash
# Make sure the API server is running first
cd ..
python start_api.py

# In a new terminal, start the Streamlit app
cd frontend
streamlit run app.py
```

The application will open in your browser at `http://localhost:8501`

## Usage

1. **Dashboard**: View overview metrics and trends
2. **Weather Forecast**: 
   - Select location and date range
   - Choose hazard types to forecast
   - Adjust confidence level
   - Click "Generate Forecast"
3. **Yield Prediction**:
   - Select location and crop stage
   - Input weather conditions
   - Click "Predict Yield"
4. **Analytics**: Explore historical data and model performance

## Configuration

The frontend connects to the API at `http://localhost:8000` by default.
To change this, edit the `API_BASE_URL` variable in `app.py`.

## Screenshots

The dashboard includes:
- Interactive maps
- Real-time predictions
- Confidence intervals
- Contributing factor analysis
- Historical trends
