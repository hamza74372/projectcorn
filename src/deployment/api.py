"""
FastAPI application for corn yield prediction service
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Dict, List, Optional
from datetime import date, datetime
import torch
import numpy as np
import logging

from ..utils.logger import setup_logger
from ..utils.config_loader import config_loader

# Initialize logger
logger = setup_logger("api", log_level="INFO")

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
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic models for request/response
class ForecastRequest(BaseModel):
    """Request model for hazard forecast"""
    location: str = Field(..., description="Geographic location (state or county)")
    start_date: date = Field(..., description="Start date for forecast")
    end_date: date = Field(..., description="End date for forecast")
    hazard_types: Optional[List[str]] = Field(
        default=["drought", "heatwave", "flood"],
        description="Types of hazards to forecast"
    )
    confidence_level: float = Field(
        default=0.95,
        ge=0.5,
        le=0.99,
        description="Confidence level for predictions"
    )


class YieldPredictionRequest(BaseModel):
    """Request model for yield prediction"""
    location: str = Field(..., description="Geographic location")
    date: date = Field(..., description="Prediction date")
    weather_conditions: Dict = Field(..., description="Weather conditions")
    crop_stage: str = Field(..., description="Current crop growth stage")
    historical_data: Optional[Dict] = Field(
        default=None,
        description="Optional historical data"
    )


class HazardPrediction(BaseModel):
    """Hazard prediction response"""
    hazard_type: str
    severity: str
    probability: float
    confidence_interval: Dict[str, float]


class ForecastResponse(BaseModel):
    """Response model for hazard forecast"""
    location: str
    forecast_date: datetime
    predictions: List[HazardPrediction]
    metadata: Dict


class YieldPredictionResponse(BaseModel):
    """Response model for yield prediction"""
    location: str
    prediction_date: datetime
    predicted_yield_loss: float
    confidence_interval: Dict[str, float]
    contributing_factors: Dict[str, float]
    metadata: Dict


# Global model cache
model_cache = {}


def load_model(model_name: str):
    """
    Load model from cache or disk
    
    Args:
        model_name: Name of the model to load
    
    Returns:
        Loaded model
    """
    if model_name not in model_cache:
        logger.info(f"Loading model: {model_name}")
        
        # In production, load from MLflow or S3
        # For now, this is a placeholder
        model_cache[model_name] = None
        
        logger.info(f"Model {model_name} loaded successfully")
    
    return model_cache[model_name]


@app.on_event("startup")
async def startup_event():
    """Initialize application on startup"""
    logger.info("Starting Corn Yield Prediction API")
    
    # Load configuration
    try:
        config = config_loader.load_config("model_config")
        logger.info("Configuration loaded successfully")
    except Exception as e:
        logger.error(f"Failed to load configuration: {str(e)}")
    
    # Pre-load models
    try:
        load_model("hazard_predictor")
        load_model("yield_predictor")
        logger.info("Models pre-loaded successfully")
    except Exception as e:
        logger.warning(f"Failed to pre-load models: {str(e)}")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down Corn Yield Prediction API")


@app.get("/", tags=["General"])
async def root():
    """Root endpoint"""
    return {
        "message": "Corn Yield Prediction API",
        "version": "1.0.0",
        "status": "operational"
    }


@app.get("/health", tags=["General"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post(
    "/api/v1/forecast",
    response_model=ForecastResponse,
    tags=["Prediction"]
)
async def forecast_hazards(request: ForecastRequest):
    """
    Forecast extreme weather hazards
    
    Args:
        request: Forecast request parameters
    
    Returns:
        Hazard forecast predictions
    """
    try:
        logger.info(
            f"Received forecast request for {request.location} "
            f"from {request.start_date} to {request.end_date}"
        )
        
        # Load model
        model = load_model("hazard_predictor")
        
        # In production, this would:
        # 1. Fetch recent weather data for the location
        # 2. Preprocess the data
        # 3. Run model inference
        # 4. Post-process predictions
        
        # Placeholder response
        predictions = []
        for hazard_type in request.hazard_types:
            predictions.append(HazardPrediction(
                hazard_type=hazard_type,
                severity="moderate",
                probability=0.65,
                confidence_interval={
                    "lower": 0.55,
                    "upper": 0.75
                }
            ))
        
        response = ForecastResponse(
            location=request.location,
            forecast_date=datetime.utcnow(),
            predictions=predictions,
            metadata={
                "model_version": "1.0.0",
                "confidence_level": request.confidence_level,
                "data_sources": ["NOAA", "NASA", "ECMWF"]
            }
        )
        
        logger.info(f"Forecast completed for {request.location}")
        
        return response
        
    except Exception as e:
        logger.error(f"Forecast failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Forecast failed: {str(e)}"
        )


@app.post(
    "/api/v1/predict-yield",
    response_model=YieldPredictionResponse,
    tags=["Prediction"]
)
async def predict_yield(request: YieldPredictionRequest):
    """
    Predict corn yield loss
    
    Args:
        request: Yield prediction request parameters
    
    Returns:
        Yield loss prediction
    """
    try:
        logger.info(
            f"Received yield prediction request for {request.location} "
            f"on {request.date}"
        )
        
        # Load model
        model = load_model("yield_predictor")
        
        # In production, this would:
        # 1. Validate and preprocess input data
        # 2. Run model inference
        # 3. Calculate confidence intervals
        # 4. Identify contributing factors using SHAP
        
        # Placeholder response
        response = YieldPredictionResponse(
            location=request.location,
            prediction_date=datetime.utcnow(),
            predicted_yield_loss=15.5,
            confidence_interval={
                "lower": 12.0,
                "upper": 19.0
            },
            contributing_factors={
                "drought_severity": 0.45,
                "heat_stress": 0.30,
                "soil_moisture": 0.15,
                "crop_stage": 0.10
            },
            metadata={
                "model_version": "1.0.0",
                "crop_stage": request.crop_stage,
                "prediction_method": "hybrid_lstm"
            }
        )
        
        logger.info(f"Yield prediction completed for {request.location}")
        
        return response
        
    except Exception as e:
        logger.error(f"Yield prediction failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Yield prediction failed: {str(e)}"
        )


@app.get("/api/v1/models", tags=["Model Management"])
async def list_models():
    """List available models"""
    return {
        "models": [
            {
                "name": "hazard_predictor",
                "version": "1.0.0",
                "type": "classification",
                "status": "active"
            },
            {
                "name": "yield_predictor",
                "version": "1.0.0",
                "type": "regression",
                "status": "active"
            }
        ]
    }


@app.get("/api/v1/locations", tags=["Data"])
async def list_locations():
    """List available locations"""
    config = config_loader.load_config("data_sources")
    regions = config.get("noaa", {}).get("regions", {}).get("corn_belt", {})
    states = regions.get("states", [])
    
    return {
        "locations": states,
        "region": "US Corn Belt"
    }


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Internal server error",
            "timestamp": datetime.utcnow().isoformat()
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
