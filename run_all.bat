@echo off
echo ==========================================================
echo 🌽 Corn Yield Prediction System
echo ==========================================================
echo.
echo Starting API Server and Frontend...
echo.
echo API:      http://localhost:8000
echo Frontend: http://localhost:8501
echo.
echo Press Ctrl+C in windows to stop servers
echo ==========================================================
echo.

cd /d "%~dp0"

REM Start API server in a new window
start "API Server" cmd /k "conda activate tf_env && cd /d %~dp0 && python start_api.py"

REM Wait for API to start
timeout /t 5 /nobreak

REM Start Streamlit frontend in another window
start "Streamlit Frontend" cmd /k "conda activate tf_env && cd /d %~dp0\frontend && streamlit run app_final.py --server.port 8501"

echo.
echo ✅ Both API and Frontend are starting...
echo Check new windows for logs and status.
echo ==========================================================
pause
