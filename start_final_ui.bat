@echo off
cls
echo ============================================
echo   PRODUCTION SYSTEM - Real Data & Models
echo   CornYield AI Platform
echo ============================================
echo.
echo Starting Production Dashboard...
echo.
echo URL: http://localhost:8506
echo.
echo Features:
echo  - Uses real NOAA and USDA datasets
echo  - Trained Random Forest models
echo  - Actual predictions and forecasts
echo  - Real analytics from data
echo  - No configuration needed
echo.
echo Press Ctrl+C to stop
echo ============================================
echo.

cd /d "%~dp0"
call venv\Scripts\activate.bat
streamlit run frontend\app_final.py --server.port 8506

pause
