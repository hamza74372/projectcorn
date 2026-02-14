@echo off
cls
echo ============================================
echo   Corn Yield Prediction - Streamlit UI
echo ============================================
echo.
echo Starting Streamlit Dashboard...
echo.
echo URL: http://localhost:8501
echo.
echo Press Ctrl+C to stop
echo ============================================
echo.

cd /d "%~dp0"
call venv\Scripts\activate.bat
streamlit run frontend\app.py

pause
