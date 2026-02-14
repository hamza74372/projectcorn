# 🚀 Quick Start Guide - Corn Yield Prediction System

## ✅ Current Status

Your system is **RUNNING** with:
- ✅ API Server: http://localhost:8000
- ✅ Streamlit Frontend: http://localhost:8501

## 🎯 What You Have

### 1. **Backend API (FastAPI)**
- RESTful API for predictions
- Interactive documentation at `/docs`
- Health monitoring endpoints
- Demo mode with mock predictions

### 2. **Frontend Dashboard (Streamlit)**
- 🏠 **Dashboard**: Overview with metrics and visualizations
- 🌦️ **Weather Forecast**: Predict extreme weather events
- 🌾 **Yield Prediction**: Estimate corn yield losses
- 📊 **Analytics**: Historical trends and performance
- ℹ️ **About**: System documentation

## 🎮 How to Use

### Access the Dashboard

1. **Open your browser** to: http://localhost:8501
2. **Or click** the browser preview button above

### Make a Weather Forecast

1. Navigate to **🌦️ Weather Forecast** page
2. Select a location (e.g., Iowa)
3. Choose date range
4. Select hazard types (drought, heatwave, flood)
5. Click **"🔮 Generate Forecast"**
6. View predictions with confidence intervals

### Predict Yield Loss

1. Navigate to **🌾 Yield Prediction** page
2. Select location and crop stage
3. Input weather conditions:
   - Temperature
   - Precipitation
   - Humidity
   - Soil moisture
4. Click **"🌾 Predict Yield"**
5. See yield loss estimate and contributing factors

## 📊 API Testing

### Using the Interactive Docs

Visit http://localhost:8000/docs and try:

1. **GET /health** - Check API status
2. **GET /api/v1/locations** - List available locations
3. **POST /api/v1/forecast** - Generate weather forecast
4. **POST /api/v1/predict-yield** - Predict yield loss

### Using curl

```bash
# Health check
curl http://localhost:8000/health

# Get locations
curl http://localhost:8000/api/v1/locations

# Weather forecast
curl -X POST http://localhost:8000/api/v1/forecast \
  -H "Content-Type: application/json" \
  -d '{
    "location": "Iowa",
    "start_date": "2024-06-01",
    "end_date": "2024-09-30",
    "hazard_types": ["drought", "heatwave"],
    "confidence_level": 0.95
  }'

# Yield prediction
curl -X POST http://localhost:8000/api/v1/predict-yield \
  -H "Content-Type: application/json" \
  -d '{
    "location": "Iowa",
    "date": "2024-08-15",
    "weather_conditions": {
      "temperature": 28,
      "precipitation": 45,
      "humidity": 65,
      "soil_moisture": 50
    },
    "crop_stage": "Flowering"
  }'
```

## 🔄 Restart Servers

If you need to restart:

```bash
# Stop current servers (Ctrl+C in terminals)

# Restart API
python start_api.py

# Restart Frontend (in new terminal)
streamlit run frontend/app.py
```

## 📁 Project Structure

```
d:/FreeLancing/DataScience/
├── frontend/              # Streamlit dashboard
│   ├── app.py            # Main dashboard application
│   └── requirements.txt  # Frontend dependencies
├── src/                   # Source code
│   ├── data_ingestion/   # Data fetchers (NOAA, NASA, USDA)
│   ├── models/           # ML models (LSTM, Transformer)
│   ├── deployment/       # API deployment
│   └── ...
├── config/               # Configuration files
├── scripts/              # Utility scripts
├── start_api.py          # Simple API starter
├── run_all.bat           # Start everything (Windows)
└── DEPLOYMENT_GUIDE.md   # Full deployment guide
```

## 🎨 Dashboard Features

### Dashboard Page
- Key metrics cards
- Temperature and precipitation trends
- Regional hazard map

### Weather Forecast
- Multi-location support
- Date range selection
- Hazard type filtering
- Probability gauges
- Confidence intervals

### Yield Prediction
- Interactive weather inputs
- Crop stage selection
- Contributing factors analysis
- Visual risk indicators

### Analytics
- Historical trends (2015-2024)
- Hazard frequency charts
- Regional comparisons
- Model performance metrics

## 🔧 Common Tasks

### Change API Port
Edit `start_api.py`:
```python
uvicorn.run(app, host="0.0.0.0", port=8001)  # Change 8000 to 8001
```

### Change Frontend Port
```bash
streamlit run frontend/app.py --server.port 8502
```

### Add API Keys
Edit `.env` file:
```env
NOAA_API_KEY=your_key_here
NASA_API_KEY=your_key_here
USDA_API_KEY=your_key_here
```

### Install Additional Packages
```bash
# Activate virtual environment first
.\venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# Install package
pip install package_name
```

## 📚 Documentation

- **Full Deployment Guide**: [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)
- **API Documentation**: http://localhost:8000/docs
- **Frontend README**: [frontend/README.md](frontend/README.md)
- **Main README**: [README.md](README.md)

## 🆘 Troubleshooting

### API Not Responding
```bash
# Check if running
curl http://localhost:8000/health

# Restart
python start_api.py
```

### Frontend Not Loading
```bash
# Clear Streamlit cache
streamlit cache clear

# Restart
streamlit run frontend/app.py
```

### Port Already in Use
```bash
# Windows - Find process
netstat -ano | findstr :8000

# Kill process
taskkill /PID <process_id> /F
```

## 🎯 Next Steps

1. **Explore the Dashboard** - Try all features
2. **Test API Endpoints** - Use the interactive docs
3. **Add Real Data** - Configure API keys in `.env`
4. **Train Models** - Run training scripts
5. **Deploy to Cloud** - Use Docker deployment

## 💡 Tips

- Use **Ctrl+C** to stop servers
- Streamlit auto-reloads on code changes
- API has auto-reload enabled in dev mode
- Check browser console for errors
- Use `/docs` for API testing

## 📞 Support

- Check [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) for detailed help
- Review error messages in terminal
- Check API logs for debugging

---

**🌽 Happy Predicting!**

*Built for sustainable agriculture and climate resilience*
