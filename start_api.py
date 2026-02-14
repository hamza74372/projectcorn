"""
Simple script to start the API server
This version works without heavy ML dependencies for initial testing
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, List, Optional
from datetime import date, datetime
import uvicorn

# Initialize FastAPI app
app = FastAPI(
    title="Corn Yield Prediction API",
    description="AI-driven decision-support system for extreme weather forecasting and yield prediction",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response Models
class ForecastRequest(BaseModel):
    location: str
    start_date: date
    end_date: date
    hazard_types: Optional[List[str]] = ["drought", "heatwave", "flood"]
    confidence_level: float = 0.95


class YieldPredictionRequest(BaseModel):
    location: str
    date: date
    weather_conditions: Dict
    crop_stage: str


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Corn Yield Prediction API",
        "version": "1.0.0",
        "status": "operational",
        "documentation": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "corn-yield-prediction"
    }


@app.post("/api/v1/forecast")
async def forecast_hazards(request: ForecastRequest):
    """Forecast extreme weather hazards"""
    return {
        "location": request.location,
        "forecast_date": datetime.utcnow().isoformat(),
        "predictions": [
            {
                "hazard_type": "drought",
                "severity": "moderate",
                "probability": 0.65,
                "confidence_interval": {"lower": 0.55, "upper": 0.75}
            },
            {
                "hazard_type": "heatwave",
                "severity": "mild",
                "probability": 0.45,
                "confidence_interval": {"lower": 0.35, "upper": 0.55}
            }
        ],
        "metadata": {
            "model_version": "1.0.0",
            "confidence_level": request.confidence_level,
            "note": "Demo mode - models not yet loaded"
        }
    }


@app.post("/api/v1/predict-yield")
async def predict_yield(request: YieldPredictionRequest):
    """Predict corn yield loss"""
    return {
        "location": request.location,
        "prediction_date": datetime.utcnow().isoformat(),
        "predicted_yield_loss": 15.5,
        "confidence_interval": {"lower": 12.0, "upper": 19.0},
        "contributing_factors": {
            "drought_severity": 0.45,
            "heat_stress": 0.30,
            "soil_moisture": 0.15,
            "crop_stage": 0.10
        },
        "metadata": {
            "model_version": "1.0.0",
            "crop_stage": request.crop_stage,
            "note": "Demo mode - models not yet loaded"
        }
    }


@app.get("/api/v1/locations")
async def list_locations():
    """List available locations"""
    return {
        "locations": [
            "Illinois", "Iowa", "Indiana", "Nebraska", "Minnesota",
            "South Dakota", "Kansas", "Missouri", "Ohio", "Wisconsin"
        ],
        "region": "US Corn Belt"
    }


@app.get("/api/v1/models")
async def list_models():
    """List available models"""
    return {
        "models": [
            {
                "name": "hazard_predictor",
                "version": "1.0.0",
                "type": "classification",
                "status": "demo"
            },
            {
                "name": "yield_predictor",
                "version": "1.0.0",
                "type": "regression",
                "status": "demo"
            }
        ]
    }


if __name__ == "__main__":
    print("=" * 60)
    print("🌽 Corn Yield Prediction API Server")
    print("=" * 60)
    print("Starting server on http://localhost:8000")
    print("API Documentation: http://localhost:8000/docs")
    print("Health Check: http://localhost:8000/health")
    print("=" * 60)
    
    uvicorn.run(
        "start_api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
