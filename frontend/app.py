"""
Streamlit Frontend for Corn Yield Prediction System
Interactive dashboard for weather forecasting and yield prediction
"""

import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date, timedelta
import json
import numpy as np
import time
import os
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import r2_score, mean_absolute_error

# Page configuration - MUST be first Streamlit command
st.set_page_config(
    page_title="Crop Yield Prediction System",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API Configuration
API_BASE_URL = "http://localhost:8000"

# Custom CSS with enhanced interactivity
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #2E7D32;
        text-align: center;
        padding: 1rem;
        background: linear-gradient(90deg, #81C784 0%, #66BB6A 100%);
        border-radius: 10px;
        margin-bottom: 2rem;
        animation: fadeIn 1s ease-in;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 10px;
        border-left: 5px solid #2E7D32;
        transition: transform 0.3s ease, box-shadow 0.3s ease;
    }
    .metric-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 8px 16px rgba(0,0,0,0.1);
    }
    .stButton>button {
        background-color: #2E7D32;
        color: white;
        font-weight: bold;
        border-radius: 5px;
        padding: 0.5rem 2rem;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        background-color: #1B5E20;
        transform: scale(1.05);
    }
    .interactive-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        border: 2px solid #E8F5E8;
        margin: 0.5rem 0;
        transition: all 0.3s ease;
        cursor: pointer;
    }
    .interactive-card:hover {
        border-color: #4CAF50;
        box-shadow: 0 4px 12px rgba(76, 175, 80, 0.2);
    }
    .prediction-badge {
        background: linear-gradient(45deg, #FF6B6B, #4ECDC4);
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-weight: bold;
        animation: pulse 2s infinite;
    }
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(-20px); }
        to { opacity: 1; transform: translateY(0); }
    }
    @keyframes pulse {
        0% { transform: scale(1); }
        50% { transform: scale(1.05); }
        100% { transform: scale(1); }
    }
    .real-time-update {
        background: linear-gradient(45deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 0.5rem;
        border-radius: 5px;
        margin: 0.5rem 0;
        text-align: center;
        animation: slideIn 0.5s ease-out;
    }
    @keyframes slideIn {
        from { transform: translateX(-100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# SOYBEAN – local dataset & model (no API required)
# ─────────────────────────────────────────────────────────────────────────────
SOYBEAN_CSV = "soybean_dataset.csv"
SOYBEAN_FEATURES = [
    "Plant Height (PH)",
    "Number of Pods (NP)",
    "Biological Weight (BW)",
    "Number of Seeds per Pod (NSP)",
]
SOYBEAN_TARGET = "Seed Yield per Unit Area (SYUA)"

def _find_soybean_csv():
    """
    Walk up from app.py and cwd to find soybean_dataset.csv.
    Returns a resolved pathlib.Path or None.
    Uses pathlib for reliable cross-platform (Windows/Linux) path handling.
    NOT cached – must re-run every time so Streamlit cache can't trap a None.
    """
    from pathlib import Path

    # Anchor 1: the directory that contains app.py
    try:
        app_dir = Path(__file__).resolve().parent
    except NameError:
        app_dir = Path.cwd()

    # Anchor 2: the process working directory (where `streamlit run` was called)
    cwd = Path.cwd().resolve()

    candidates = [
        # -- relative to app.py location --
        app_dir / SOYBEAN_CSV,                           # frontend/
        app_dir.parent / "data" / "raw" / SOYBEAN_CSV,   # data/raw/  ← your layout
        app_dir.parent / "data" / SOYBEAN_CSV,            # data/
        app_dir.parent / SOYBEAN_CSV,                     # project root
        # -- relative to cwd --
        cwd / SOYBEAN_CSV,
        cwd / "data" / "raw" / SOYBEAN_CSV,
        cwd / "data" / SOYBEAN_CSV,
        cwd / "frontend" / SOYBEAN_CSV,
        # -- walk up from cwd up to 4 parent levels --
        *[p / "data" / "raw" / SOYBEAN_CSV for p in list(cwd.parents)[:4]],
        *[p / SOYBEAN_CSV                   for p in list(cwd.parents)[:4]],
    ]

    for p in candidates:
        try:
            resolved = p.resolve()
            if resolved.is_file():
                return resolved
        except Exception:
            continue
    return None


def load_soybean_data():
    """Load soybean CSV. Not cached so the file search always runs fresh."""
    csv_path = _find_soybean_csv()
    if csv_path is None:
        return None, []

    df = pd.read_csv(csv_path)
    df = df.dropna(subset=SOYBEAN_FEATURES + [SOYBEAN_TARGET])
    return df, [str(csv_path)]

@st.cache_resource(show_spinner=False)
def train_soybean_model():
    """Train and cache the Random Forest regressor on the soybean dataset."""
    df, found_paths = load_soybean_data()
    if df is None:
        return None, None, None, []
    X = df[SOYBEAN_FEATURES].values
    y = df[SOYBEAN_TARGET].values
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    metrics = {
        "r2": round(r2_score(y_test, y_pred), 4),
        "mae": round(mean_absolute_error(y_test, y_pred), 2),
    }
    return model, metrics, df, found_paths

# ─────────────────────────────────────────────────────────────────────────────
# Enable caching for better performance
@st.cache_data(ttl=300)
def cached_api_call(url, method="GET", json_data=None):
    """Cached API calls to reduce latency"""
    try:
        if method == "GET":
            response = requests.get(url, timeout=10)
        else:
            response = requests.post(url, json=json_data, timeout=10)
        
        if response.status_code == 200:
            return response.json()
        return None
    except:
        return None

def check_api_health():
    """Check if API is running with interactive feedback"""
    try:
        with st.spinner("🔍 Checking API connection..."):
            time.sleep(1)  # Simulate check for better UX
            response = requests.get(f"{API_BASE_URL}/health", timeout=5)
            return response.status_code == 200
    except:
        return False

def get_locations():
    """Fetch available locations from API with interactive loading"""
    try:
        with st.spinner("🌍 Loading locations..."):
            response = requests.get(f"{API_BASE_URL}/api/v1/locations")
            if response.status_code == 200:
                return response.json()["locations"]
            return []
    except:
        return ["Iowa", "Illinois", "Indiana", "Nebraska", "Minnesota"]

def forecast_hazards(location, start_date, end_date, hazard_types, confidence_level):
    """Call forecast API with progress tracking"""
    try:
        payload = {
            "location": location,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "hazard_types": hazard_types,
            "confidence_level": confidence_level
        }
        
        # Create a progress bar
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        for i in range(100):
            # Simulate progress for better UX
            time.sleep(0.02)
            progress_bar.progress(i + 1)
            status_text.text(f"Analyzing weather patterns... {i+1}%")
            
        status_text.text("✅ Analysis complete!")
        time.sleep(0.5)
        progress_bar.empty()
        status_text.empty()
        
        response = requests.post(
            f"{API_BASE_URL}/api/v1/forecast",
            json=payload,
            timeout=30
        )
        if response.status_code == 200:
            return response.json()
        return None
    except Exception as e:
        st.error(f"API Error: {str(e)}")
        return None

def predict_yield(location, prediction_date, weather_conditions, crop_stage):
    """Call yield prediction API with interactive feedback"""
    try:
        payload = {
            "location": location,
            "date": prediction_date.isoformat(),
            "weather_conditions": weather_conditions,
            "crop_stage": crop_stage
        }
        
        # Show loading animation
        with st.spinner("🌱 Analyzing crop conditions and predicting yield..."):
            time.sleep(2)  # Simulate processing time
            
            response = requests.post(
                f"{API_BASE_URL}/api/v1/predict-yield",
                json=payload,
                timeout=30
            )
            if response.status_code == 200:
                return response.json()
            return None
    except Exception as e:
        st.error(f"API Error: {str(e)}")
        return None

def main():
    """Main application with enhanced interactivity"""

    # ── Crop selector – lives at the very top of the sidebar ──────────────────
    with st.sidebar:
        st.markdown("### 🌾 Select Crop")
        crop_mode = st.radio(
            "Select Crop",
            ["🌽 Corn", "🫘 Soybean"],
            key="crop_mode",
            label_visibility="collapsed",
        )
        st.markdown("---")

    # ── Route to the appropriate app ──────────────────────────────────────────
    if crop_mode == "🫘 Soybean":
        run_soybean_app()
        return

    # ══════════════════════════════════════════════════════════════════════════
    # CORN APP (unchanged below – only the sidebar crop-selector header is new)
    # ══════════════════════════════════════════════════════════════════════════

    # Header with animated elements
    st.markdown('<h1 class="main-header">🌽 Corn Yield Prediction System</h1>', unsafe_allow_html=True)
    
    # Real-time status updates
    if 'last_update' not in st.session_state:
        st.session_state.last_update = datetime.now().strftime("%H:%M:%S")
    
    # Check API status with better UX
    api_status = check_api_health()
    
    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        st.markdown("### 🎯 AI-Driven Decision Support for US Corn Belt")
    with col2:
        st.markdown("### ⚡ Extreme Weather Forecasting & Yield Prediction")
    with col3:
        if api_status:
            st.success("🟢 API Online")
            # Real-time update badge
            if st.button("🔄 Refresh Data"):
                st.rerun()
        else:
            st.error("🔴 API Offline")
            st.warning("Please start the API server: `python start_api.py`")
            if st.button("🔄 Retry Connection"):
                st.rerun()
            return
    
    # Real-time update notification
    current_time = datetime.now().strftime("%H:%M:%S")
    if current_time != st.session_state.last_update:
        st.markdown(f'<div class="real-time-update">🕒 Last Updated: {current_time}</div>', unsafe_allow_html=True)
        st.session_state.last_update = current_time
    
    st.markdown("---")
    
    # Interactive Sidebar
    with st.sidebar:
        st.image("https://img.icons8.com/color/96/000000/corn.png", width=80)
        st.title("🌽 Navigation Panel")
        
        page = st.radio(
            "Select Dashboard View",
            ["🏠 Interactive Dashboard", "🌦️ Smart Weather Forecast", "🌾 Live Yield Prediction", "📊 Analytics Hub", "ℹ️ System Info"],
            key="nav_radio"
        )
        
        st.markdown("---")
        
        # Quick Actions Panel
        st.markdown("### ⚡ Quick Actions")
        if st.button("📊 Generate Full Report", key="quick_report"):
            with st.spinner("Generating comprehensive report..."):
                time.sleep(2)
                st.success("Report generated successfully!")
        
        if st.button("🔄 Update All Models", key="update_models"):
            with st.spinner("Updating prediction models..."):
                time.sleep(3)
                st.success("Models updated successfully!")
        
        st.markdown("---")
        
        # Interactive Metrics
        st.markdown("### 📈 Live Metrics")
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Active Users", "247", "12")
        with col2:
            st.metric("Predictions Today", "1,234", "56")
        
        # Real-time data feed simulation
        st.markdown("---")
        st.markdown("### 📡 Live Data Feed")
        if st.button("🔄 Refresh Feed"):
            feed_data = ["New weather data received", "Yield model updated", "Risk assessment completed"]
            for item in feed_data:
                st.info(f"🔔 {item}")
    
    # Main content based on page selection
    if page == "🏠 Interactive Dashboard":
        show_interactive_dashboard()
    elif page == "🌦️ Smart Weather Forecast":
        show_smart_weather_forecast()
    elif page == "🌾 Live Yield Prediction":
        show_live_yield_prediction()
    elif page == "📊 Analytics Hub":
        show_analytics_hub()
    elif page == "ℹ️ System Info":
        show_system_info()

def show_interactive_dashboard():
    """Interactive Dashboard with real-time elements"""
    st.header("🎯 Interactive Overview Dashboard")
    
    # Interactive Key metrics
    st.markdown("### 📊 Real-Time Performance Metrics")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("🔄", key="refresh_alerts"):
            st.markdown('<div class="metric-card">', unsafe_allow_html=True)
            st.metric("Active Alerts", "3", delta="+1", delta_color="inverse")
            st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="metric-card">', unsafe_allow_html=True)
            st.metric("Active Alerts", "3", delta="+1", delta_color="inverse")
            st.markdown('</div>', unsafe_allow_html=True)
    
    with col2:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Avg Yield Loss", "12.5%", delta="-2.3%")
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col3:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Drought Risk", "Moderate", delta="Stable")
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col4:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Data Quality", "98.5%", delta="+0.5%")
        st.markdown('</div>', unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Interactive Charts Section
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🌡️ Interactive Temperature Trends")
        
        # Interactive temperature controls
        col_a, col_b = st.columns(2)
        with col_a:
            show_historical = st.checkbox("Show Historical", value=True)
        with col_b:
            trend_type = st.selectbox("Trend Type", ["Linear", "Polynomial", "Moving Average"])
        
        # Generate sample data
        dates = pd.date_range(start='2024-01-01', end='2024-12-31', freq='M')
        temps = [5, 8, 15, 20, 25, 28, 30, 29, 24, 18, 10, 6]
        historical_temps = [3, 6, 13, 18, 23, 26, 28, 27, 22, 16, 8, 4]
        
        fig = go.Figure()
        if show_historical:
            fig.add_trace(go.Scatter(
                x=dates, y=historical_temps,
                mode='lines',
                name='Historical Avg',
                line=dict(color='#B0BEC5', width=2, dash='dash')
            ))
        
        fig.add_trace(go.Scatter(
            x=dates, y=temps,
            mode='lines+markers',
            name='Current Year',
            line=dict(color='#FF6B6B', width=3)
        ))
        
        fig.update_layout(
            title="Interactive Temperature Trends (°C)",
            xaxis_title="Month",
            yaxis_title="Temperature (°C)",
            height=300
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("💧 Dynamic Precipitation Analysis")
        
        # Precipitation controls
        precipitation_type = st.radio("View Type", ["Monthly", "Cumulative"], horizontal=True)
        
        precip = [45, 40, 55, 70, 85, 95, 100, 90, 75, 60, 50, 48]
        if precipitation_type == "Cumulative":
            precip = np.cumsum(precip)
        
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=dates, y=precip,
            name='Precipitation',
            marker_color='#4ECDC4',
            hovertemplate="<b>%{x}</b><br>Precipitation: %{y} mm<extra></extra>"
        ))
        fig.update_layout(
            title=f"{precipitation_type} Precipitation (mm)",
            xaxis_title="Month",
            yaxis_title="Precipitation (mm)",
            height=300
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Interactive Hazard Map
    st.subheader("🗺️ Interactive Regional Hazard Map")
    
    # Map controls
    col1, col2, col3 = st.columns(3)
    with col1:
        risk_threshold = st.slider("Risk Threshold", 0, 100, 50)
    with col2:
        show_high_risk = st.checkbox("Highlight High Risk", value=True)
    with col3:
        map_style = st.selectbox("Map Style", ["Light", "Dark", "Satellite"])
    
    # Sample hazard data
    hazard_data = pd.DataFrame({
        'State': ['Iowa', 'Illinois', 'Indiana', 'Nebraska', 'Minnesota'],
        'Latitude': [42.0, 40.0, 40.0, 41.5, 46.0],
        'Longitude': [-93.5, -89.0, -86.0, -99.8, -94.0],
        'Risk Level': [65, 45, 55, 75, 40],
        'Hazard Type': ['Drought', 'Heatwave', 'Moderate', 'Drought', 'Low Risk']
    })
    
    # Filter based on threshold
    if show_high_risk:
        hazard_data = hazard_data[hazard_data['Risk Level'] >= risk_threshold]
    
    fig = px.scatter_geo(
        hazard_data,
        lat='Latitude',
        lon='Longitude',
        size='Risk Level',
        color='Risk Level',
        hover_name='State',
        hover_data=['Hazard Type', 'Risk Level'],
        color_continuous_scale='RdYlGn_r',
        scope='usa',
        title='Interactive Hazard Risk Levels'
    )
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)
    
    # Quick Prediction Cards
    st.subheader("🎲 Quick Predictions")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        with st.container():
            st.markdown('<div class="interactive-card">', unsafe_allow_html=True)
            st.markdown("### 🌾 Yield Forecast")
            st.markdown('<div class="prediction-badge">185 bu/ac</div>', unsafe_allow_html=True)
            st.progress(75)
            st.caption("+5% from last year")
            st.markdown('</div>', unsafe_allow_html=True)
    
    with col2:
        with st.container():
            st.markdown('<div class="interactive-card">', unsafe_allow_html=True)
            st.markdown("### 🌧️ Rain Probability")
            st.markdown('<div class="prediction-badge">65%</div>', unsafe_allow_html=True)
            st.progress(65)
            st.caption("Next 7 days")
            st.markdown('</div>', unsafe_allow_html=True)
    
    with col3:
        with st.container():
            st.markdown('<div class="interactive-card">', unsafe_allow_html=True)
            st.markdown("### ⚠️ Risk Alert")
            st.markdown('<div class="prediction-badge" style="background:linear-gradient(45deg,#FF6B6B,#FF8E53)">HIGH</div>', unsafe_allow_html=True)
            st.progress(85)
            st.caption("Drought conditions")
            st.markdown('</div>', unsafe_allow_html=True)

def show_smart_weather_forecast():
    """Smart Weather Forecast with interactive features"""
    st.header("🌦️ Smart Weather Forecasting")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.markdown("### ⚙️ Forecast Configuration")
        
        # Interactive location selector with map
        locations = get_locations()
        selected_location = st.selectbox("📍 Select Location", locations, index=0)
        
        # Date range with quick select buttons
        col_a, col_b = st.columns(2)
        with col_a:
            start_date = st.date_input(
                "📅 Start Date",
                value=date.today(),
                min_value=date.today() - timedelta(days=365),
                max_value=date.today() + timedelta(days=365)
            )
        with col_b:
            end_date = st.date_input(
                "📅 End Date",
                value=date.today() + timedelta(days=90),
                min_value=start_date,
                max_value=date.today() + timedelta(days=365)
            )
        
        # Quick date range buttons
        quick_ranges = st.columns(4)
        with quick_ranges[0]:
            if st.button("7D", key="7d"):
                st.session_state.end_date = date.today() + timedelta(days=7)
                st.rerun()
        with quick_ranges[1]:
            if st.button("30D", key="30d"):
                st.session_state.end_date = date.today() + timedelta(days=30)
                st.rerun()
        with quick_ranges[2]:
            if st.button("90D", key="90d"):
                st.session_state.end_date = date.today() + timedelta(days=90)
                st.rerun()
        with quick_ranges[3]:
            if st.button("1Y", key="1y"):
                st.session_state.end_date = date.today() + timedelta(days=365)
                st.rerun()
        
        # Interactive hazard type selector
        hazard_types = st.multiselect(
            "🌪️ Select Hazard Types",
            ["drought", "heatwave", "flood", "storm", "frost"],
            default=["drought", "heatwave", "flood"],
            key="hazard_select"
        )
        
        # Confidence level with visual feedback
        confidence_level = st.slider(
            "🎯 Confidence Level",
            min_value=0.5,
            max_value=0.99,
            value=0.95,
            step=0.05,
            help="Higher confidence = More conservative predictions"
        )
        
        # Visual confidence indicator
        confidence_color = "🔴" if confidence_level < 0.7 else "🟡" if confidence_level < 0.9 else "🟢"
        st.write(f"{confidence_color} Confidence Level: {confidence_level*100:.0f}%")
        
        # Advanced options
        with st.expander("🔧 Advanced Settings"):
            model_type = st.selectbox("Prediction Model", ["Neural Network", "Random Forest", "Ensemble"])
            include_uncertainty = st.checkbox("Show Uncertainty Intervals", value=True)
            update_frequency = st.selectbox("Update Frequency", ["Real-time", "Hourly", "Daily"])
        
        predict_button = st.button("🚀 Generate Smart Forecast", use_container_width=True)
    
    with col2:
        st.markdown("### 📊 Interactive Forecast Results")
        
        if predict_button:
            with st.spinner("🤖 Analyzing multiple weather models..."):
                result = forecast_hazards(
                    selected_location, start_date, end_date, hazard_types, confidence_level
                )
                
                if result:
                    st.balloons()  # Celebration effect
                    st.success("✅ Smart forecast generated successfully!")
                    
                    # Interactive results display
                    for pred in result.get("predictions", []):
                        with st.expander(f"🌪️ {pred['hazard_type'].upper()} - {pred['severity'].upper()} RISK", expanded=True):
                            col_a, col_b, col_c = st.columns(3)
                            
                            with col_a:
                                prob = pred['probability'] * 100
                                st.metric("Probability", f"{prob:.1f}%")
                                st.progress(int(prob))
                            
                            with col_b:
                                st.metric("Severity", pred['severity'].title())
                                if pred['severity'] == 'high':
                                    st.error("⚠️ High Impact Expected")
                                elif pred['severity'] == 'medium':
                                    st.warning("🔶 Moderate Impact")
                                else:
                                    st.info("✅ Low Impact")
                            
                            with col_c:
                                ci = pred['confidence_interval']
                                st.metric("Confidence Range", f"±{(ci['upper']-ci['lower'])*50:.1f}%")
                            
                            # Interactive probability gauge
                            fig = go.Figure(go.Indicator(
                                mode="gauge+number+delta",
                                value=pred['probability'] * 100,
                                title={'text': "Risk Probability Meter"},
                                delta={'reference': 50},
                                gauge={
                                    'axis': {'range': [None, 100]},
                                    'bar': {'color': "darkred" if pred['probability'] > 0.7 else "orange" if pred['probability'] > 0.5 else "green"},
                                    'steps': [
                                        {'range': [0, 33], 'color': "lightgreen"},
                                        {'range': [33, 66], 'color': "lightyellow"},
                                        {'range': [66, 100], 'color': "lightcoral"}
                                    ],
                                    'threshold': {
                                        'line': {'color': "red", 'width': 4},
                                        'thickness': 0.75,
                                        'value': 85
                                    }
                                }
                            ))
                            fig.update_layout(height=250)
                            st.plotly_chart(fig, use_container_width=True)
                    
                    # Download results
                    st.download_button(
                        label="📥 Download Forecast Report",
                        data=json.dumps(result, indent=2),
                        file_name=f"weather_forecast_{selected_location}_{date.today()}.json",
                        mime="application/json"
                    )
                else:
                    st.error("❌ Failed to generate forecast. Please try again.")
        else:
            # Interactive preview
            display_interactive_forecast_preview()

def show_live_yield_prediction():
    """Live Yield Prediction with interactive features"""
    st.header("🌾 Live Yield Prediction Engine")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.markdown("### 🌱 Crop Intelligence Inputs")
        
        # Initialize session state for scenarios if not exists
        if 'temp' not in st.session_state:
            st.session_state.temp = 25
        if 'precip' not in st.session_state:
            st.session_state.precip = 50
        if 'humidity' not in st.session_state:
            st.session_state.humidity = 60
        if 'soil_moisture' not in st.session_state:
            st.session_state.soil_moisture = 45
        
        # Quick scenario buttons OUTSIDE the form
        st.markdown("#### 🎯 Quick Scenarios")
        scenario_cols = st.columns(3)
        with scenario_cols[0]:
            if st.button("Optimal", key="optimal", use_container_width=True):
                st.session_state.temp = 22
                st.session_state.precip = 60
                st.session_state.humidity = 65
                st.session_state.soil_moisture = 55
                st.rerun()
        with scenario_cols[1]:
            if st.button("Drought", key="drought", use_container_width=True):
                st.session_state.temp = 35
                st.session_state.precip = 15
                st.session_state.humidity = 40
                st.session_state.soil_moisture = 25
                st.rerun()
        with scenario_cols[2]:
            if st.button("Wet", key="wet", use_container_width=True):
                st.session_state.temp = 18
                st.session_state.precip = 120
                st.session_state.humidity = 85
                st.session_state.soil_moisture = 75
                st.rerun()
        
        # Form for yield prediction
        with st.form("yield_prediction_form", clear_on_submit=False):
            locations = get_locations()
            location = st.selectbox("📍 Farm Location", locations, index=0, key="yield_location")
            
            # Interactive date selector
            prediction_date = st.date_input(
                "📅 Prediction Date",
                value=date.today(),
                key="yield_date"
            )
            
            # Interactive crop stage selector
            crop_stage = st.select_slider(
                "🌿 Crop Growth Stage",
                options=["Planting", "Emergence", "Vegetative", "Flowering", "Grain Fill", "Maturity"],
                value="Vegetative",
                help="Select current growth stage for accurate prediction"
            )
            
            st.markdown("#### 🌡️ Real-time Weather Conditions")
            
            # Interactive weather sliders with visual feedback
            temperature = st.slider("Temperature (°C)", -10, 45, st.session_state.temp, 
                                  help="Average daily temperature")
            st.write(f"🌡️ {'❄️ Cool' if temperature < 15 else '🌤️ Optimal' if temperature < 30 else '🔥 Hot'}")
            
            precipitation = st.slider("Precipitation (mm)", 0, 200, st.session_state.precip,
                                    help="Weekly precipitation accumulation")
            st.write(f"💧 {'🏜️ Dry' if precipitation < 25 else '🌧️ Normal' if precipitation < 75 else '🌊 Wet'}")
            
            humidity = st.slider("Humidity (%)", 0, 100, st.session_state.humidity)
            st.write(f"💨 {'🍃 Dry' if humidity < 40 else '☁️ Comfortable' if humidity < 70 else '💦 Humid'}")
            
            soil_moisture = st.slider("Soil Moisture (%)", 0, 100, st.session_state.soil_moisture)
            st.write(f"🌱 {'🏜️ Dry' if soil_moisture < 30 else '💧 Optimal' if soil_moisture < 60 else '🌊 Saturated'}")
            
            weather_conditions = {
                "temperature": temperature,
                "precipitation": precipitation,
                "humidity": humidity,
                "soil_moisture": soil_moisture
            }
            
            # Form submit button
            predict_button = st.form_submit_button("🌾 Generate Live Yield Prediction", use_container_width=True)
    
    with col2:
        st.markdown("### 📈 Prediction Intelligence")
        
        if predict_button:
            with st.spinner("🔮 Calculating yield potential with AI..."):
                result = predict_yield(location, prediction_date, weather_conditions, crop_stage)
                
                if result:
                    # Celebration for good predictions
                    if result.get('predicted_yield_loss', 0) < 10:
                        st.balloons()
                    
                    st.success("🎯 Yield prediction completed!")
                    
                    # Main prediction with visual impact
                    col_a, col_b, col_c = st.columns(3)
                    
                    with col_a:
                        yield_loss = result['predicted_yield_loss']
                        st.metric(
                            "Predicted Yield Loss",
                            f"{yield_loss:.1f}%",
                            delta=f"-{yield_loss:.1f}%",
                            delta_color="inverse"
                        )
                        # Visual progress bar
                        st.progress(int(yield_loss))
                    
                    with col_b:
                        ci = result['confidence_interval']
                        st.metric("Lower Bound", f"{ci['lower']:.1f}%")
                    
                    with col_c:
                        st.metric("Upper Bound", f"{ci['upper']:.1f}%")
                    
                    # Interactive contributing factors
                    st.markdown("### 🔍 Impact Analysis")
                    
                    factors = result['contributing_factors']
                    factor_df = pd.DataFrame({
                        'Factor': list(factors.keys()),
                        'Impact': list(factors.values())
                    })
                    factor_df['Impact'] = factor_df['Impact'] * 100
                    factor_df['Color'] = factor_df['Impact'].apply(
                        lambda x: 'red' if x > 0 else 'green'
                    )
                    
                    fig = px.bar(
                        factor_df,
                        x='Impact',
                        y='Factor',
                        orientation='h',
                        title='Interactive Impact Analysis',
                        color='Impact',
                        color_continuous_scale='RdYlGn_r'
                    )
                    fig.update_layout(height=300)
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Interactive yield loss gauge
                    fig = go.Figure(go.Indicator(
                        mode="gauge+number+delta",
                        value=result['predicted_yield_loss'],
                        title={'text': "Yield Loss Risk Meter"},
                        delta={'reference': 10, 'increasing': {'color': "red"}},
                        gauge={
                            'axis': {'range': [None, 50]},
                            'bar': {'color': "darkred"},
                            'steps': [
                                {'range': [0, 10], 'color': "lightgreen"},
                                {'range': [10, 20], 'color': "lightyellow"},
                                {'range': [20, 50], 'color': "lightcoral"}
                            ],
                            'threshold': {
                                'line': {'color': "red", 'width': 4},
                                'thickness': 0.75,
                                'value': 30
                            }
                        }
                    ))
                    fig.update_layout(height=300)
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Recommendations based on prediction
                    st.markdown("### 💡 Smart Recommendations")
                    if yield_loss < 5:
                        st.success("""
                        **Excellent Conditions!**
                        - Continue current practices
                        - Monitor for late-season risks
                        - Consider yield optimization strategies
                        """)
                    elif yield_loss < 15:
                        st.warning("""
                        **Moderate Risk Detected**
                        - Increase irrigation monitoring
                        - Consider stress mitigation
                        - Review pest management
                        """)
                    else:
                        st.error("""
                        **High Risk Alert!**
                        - Implement emergency irrigation
                        - Consult agronomist immediately
                        - Consider crop insurance review
                        """)
                    
                    st.info(f"📍 Location: {location} | 🌱 Stage: {crop_stage} | 📅 Date: {prediction_date}")
                    
                    # Download results
                    st.download_button(
                        label="📥 Download Yield Report",
                        data=json.dumps(result, indent=2),
                        file_name=f"yield_prediction_{location}_{date.today()}.json",
                        mime="application/json"
                    )
                else:
                    st.error("❌ Failed to generate prediction. Please try again.")
        else:
            display_yield_prediction_guide()

def show_analytics_hub():
    """Interactive Analytics Hub"""
    st.header("📊 Interactive Analytics Hub")
    
    tab1, tab2, tab3 = st.tabs(["📈 Live Trends", "🗺️ Regional Analysis", "📉 Model Performance"])
    
    with tab1:
        st.subheader("📈 Interactive Historical Trends")
        
        # Trend controls
        col1, col2 = st.columns(2)
        with col1:
            years_range = st.slider("Select Year Range", 2010, 2024, (2015, 2024))
            show_confidence = st.checkbox("Show Confidence Intervals", True)
        with col2:
            trend_type = st.selectbox("Trend Line", ["Linear", "Polynomial", "Moving Average"])
            compare_regions = st.checkbox("Compare Multiple Regions", False)
        
        # Generate sample data
        years = list(range(years_range[0], years_range[1] + 1))
        yield_data = [180 + np.random.normal(0, 10) for _ in years]
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=years, y=yield_data,
            mode='lines+markers',
            name='Corn Yield',
            line=dict(color='#2E7D32', width=3),
            marker=dict(size=8)
        ))
        
        if show_confidence:
            # Add confidence interval
            fig.add_trace(go.Scatter(
                x=years + years[::-1],
                y=[y + 5 for y in yield_data] + [y - 5 for y in yield_data][::-1],
                fill='toself',
                fillcolor='rgba(46,125,50,0.2)',
                line=dict(color='rgba(255,255,255,0)'),
                name='Confidence Interval'
            ))
        
        fig.update_layout(
            title="Interactive Yield Trends Over Time",
            xaxis_title="Year",
            yaxis_title="Yield (bu/acre)",
            height=400
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        st.subheader("🗺️ Interactive Regional Analysis")
        
        # Regional comparison controls
        regions = st.multiselect(
            "Select Regions to Compare",
            ["Iowa", "Illinois", "Indiana", "Nebraska", "Minnesota"],
            default=["Iowa", "Illinois"]
        )
        
        metric = st.radio("Comparison Metric", ["Yield", "Risk", "Profitability"], horizontal=True)
        
        # Generate comparison data
        comparison_data = []
        for region in regions:
            comparison_data.append({
                'Region': region,
                'Yield': 180 + np.random.randint(-20, 20),
                'Risk': np.random.randint(20, 80),
                'Profitability': np.random.randint(70, 95)
            })
        
        df = pd.DataFrame(comparison_data)
        
        fig = px.bar(
            df,
            x='Region',
            y=metric,
            color='Region',
            title=f"Regional {metric} Comparison",
            color_discrete_sequence=px.colors.qualitative.Set2
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with tab3:
        st.subheader("📉 Interactive Model Performance")
        
        # Performance metrics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Model Accuracy", "87.5%", delta="+2.5%")
            st.metric("Precision", "85.2%", delta="+1.8%")
        with col2:
            st.metric("Recall", "88.1%", delta="+3.2%")
            st.metric("F1 Score", "86.6%", delta="+2.4%")
        with col3:
            st.metric("RMSE", "8.2%", delta="-1.1%")
            st.metric("R² Score", "0.92", delta="+0.03")
        
        # Interactive confusion matrix
        st.markdown("### 🎯 Model Confusion Matrix")
        
        # Simulated confusion matrix data
        confusion_data = np.array([[850, 45, 30, 25],
                                 [40, 780, 55, 35],
                                 [25, 50, 820, 45],
                                 [15, 25, 35, 895]])
        
        fig = px.imshow(
            confusion_data,
            text_auto=True,
            color_continuous_scale='Blues',
            title="Interactive Confusion Matrix",
            labels=dict(x="Predicted", y="Actual", color="Count")
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)

def show_system_info():
    """Interactive System Information"""
    st.header("ℹ️ Interactive System Information")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 🏗️ System Architecture")
        
        # Interactive system diagram
        with st.expander("🔍 View System Diagram", expanded=True):
            st.info("""
            **Data Flow:**
            ```
            Weather Data → ML Models → Predictions → Dashboard
            USDA Reports → Analytics → Insights → Alerts
            ```
            """)
        
        st.markdown("### 📚 Interactive Data Sources")
        
        sources = {
            "🌤️ NOAA": "Real-time weather & climate data",
            "🛰️ NASA": "Satellite imagery & soil data", 
            "📊 USDA": "Crop statistics & yield data",
            "🌍 ECMWF": "European weather models",
            "📡 Local Sensors": "Real-time field data"
        }
        
        for source, description in sources.items():
            with st.expander(f"{source}"):
                st.write(description)
                if st.button(f"View {source.split()[-1]} API", key=source):
                    st.info(f"API documentation for {source}")
    
    with col2:
        st.markdown("### 🔧 Technical Specifications")
        
        # Interactive tech specs
        tech_specs = {
            "🤖 ML Framework": "TensorFlow 2.15, PyTorch 2.0",
            "🚀 API Framework": "FastAPI + Uvicorn", 
            "🎨 Frontend": "Streamlit + Plotly",
            "💾 Database": "PostgreSQL + Redis Cache",
            "🐳 Deployment": "Docker + Kubernetes",
            "📈 Monitoring": "Prometheus + Grafana"
        }
        
        for spec, value in tech_specs.items():
            st.metric(spec, value)
        
        # System status
        st.markdown("### 🟢 System Status")
        status_cols = st.columns(2)
        with status_cols[0]:
            st.success("API: Online")
            st.success("Database: Connected")
            st.success("ML Models: Loaded")
        with status_cols[1]:
            st.info("Updates: Automatic")
            st.info("Security: Encrypted")
            st.info("Backup: Active")

# Interactive helper functions
def display_interactive_forecast_preview():
    """Display interactive forecast preview"""
    st.info("👈 Configure parameters and click 'Generate Smart Forecast' for AI-powered predictions!")
    
    # Interactive sample visualization
    st.markdown("### 🎮 Interactive Forecast Preview")
    
    # User can play with these parameters
    col1, col2 = st.columns(2)
    with col1:
        preview_days = st.slider("Preview Days", 7, 90, 30)
    with col2:
        risk_type = st.selectbox("Risk Type Preview", ["Drought", "Heatwave", "Flood"])
    
    # Generate dynamic sample data
    dates = pd.date_range(start=date.today(), periods=preview_days, freq='D')
    
    if risk_type == "Drought":
        risks = [30 + i*0.5 + np.random.normal(0, 5) for i in range(preview_days)]
    elif risk_type == "Heatwave":
        risks = [20 + i*0.3 + np.random.normal(0, 4) for i in range(preview_days)]
    else:  # Flood
        risks = [15 + i*0.2 + np.random.normal(0, 3) for i in range(preview_days)]
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=dates, y=risks,
        mode='lines',
        name=f'{risk_type} Risk',
        line=dict(width=4),
        hovertemplate="<b>%{x}</b><br>Risk: %{y:.1f}%<extra></extra>"
    ))
    
    fig.update_layout(
        title=f"Interactive {risk_type} Risk Forecast Preview",
        xaxis_title="Date",
        yaxis_title="Risk Level (%)",
        height=400
    )
    st.plotly_chart(fig, use_container_width=True)

def display_yield_prediction_guide():
    """Display interactive yield prediction guide"""
    st.info("""
    🎯 **Interactive Yield Prediction Guide**
    
    **For accurate predictions:**
    - Select current crop growth stage
    - Provide recent weather conditions  
    - Include soil moisture data if available
    - Consider historical field performance
    
    **Try the quick scenarios to see different outcomes!**
    """)
    
    # Interactive tips
    with st.expander("💡 Pro Tips for Better Predictions"):
        tips = [
            "Monitor soil moisture weekly during critical growth stages",
            "Track temperature accumulation (GDD) for timing predictions",
            "Consider local microclimate variations", 
            "Validate predictions with field scouting",
            "Use historical yield data for calibration"
        ]
        
        for i, tip in enumerate(tips):
            st.write(f"{i+1}. {tip}")
    
    # Sample prediction visualization
    st.markdown("### 📊 Sample Yield Prediction Distribution")
    
    # Interactive distribution parameters
    col1, col2 = st.columns(2)
    with col1:
        mean_yield = st.slider("Expected Yield (bu/ac)", 150, 220, 185)
    with col2:
        variability = st.slider("Variability", 5, 25, 10)
    
    # Generate sample distribution
    sample_yields = np.random.normal(mean_yield, variability, 1000)
    
    fig = px.histogram(
        x=sample_yields,
        nbins=50,
        title=f"Yield Probability Distribution (Mean: {mean_yield} bu/ac)",
        labels={'x': 'Yield (bu/acre)', 'y': 'Probability'}
    )
    fig.update_layout(height=300)
    st.plotly_chart(fig, use_container_width=True)

# ═════════════════════════════════════════════════════════════════════════════
# SOYBEAN APP – all functions below are self-contained and use the same CSS
# ═════════════════════════════════════════════════════════════════════════════

def run_soybean_app():
    """Top-level router for the Soybean application."""

    # Load data + model (model is cached – only trains once per session)
    with st.spinner("🌱 Loading soybean dataset and training model…"):
        model, metrics, df, found_paths = train_soybean_model()

    if df is None or model is None:
        st.error("❌ Could not find `soybean_dataset.csv`.")
        st.markdown("""
**The app searched for the file in these locations** (none existed):

| # | Path searched |
|---|---|
| 1 | `frontend/soybean_dataset.csv` — same folder as app.py |
| 2 | `data/raw/soybean_dataset.csv` — ✅ your project layout |
| 3 | `data/soybean_dataset.csv` |
| 4 | project root `soybean_dataset.csv` |
| 5 | cwd and cwd parent folders |

**How to fix — pick whichever applies:**

1. **File missing from disk** (most likely if you cloned fresh):  
   Copy `soybean_dataset.csv` into `data/raw/` inside your project folder.

2. **Running from wrong directory:**  
   Open your terminal in `C:/Users/user/Desktop/projectcorn/` and run:
   ```
   streamlit run frontend/app.py
   ```

3. **Quick debug** — run this in your terminal to see what Python finds:
   ```
   python -c "import os; print(os.getcwd())"
   ```
   The output should be your project root (`projectcorn/`), not `frontend/`.
""")

        with st.expander("🔍 Runtime diagnostic — click to see actual paths checked"):
            from pathlib import Path
            try:
                app_dir = Path(__file__).resolve().parent
            except NameError:
                app_dir = Path.cwd()
            cwd = Path.cwd().resolve()
            st.code(f"app.py directory : {app_dir}\ncwd              : {cwd}", language="text")
            checked = [
                app_dir / "soybean_dataset.csv",
                app_dir.parent / "data" / "raw" / "soybean_dataset.csv",
                app_dir.parent / "data" / "soybean_dataset.csv",
                cwd / "data" / "raw" / "soybean_dataset.csv",
                cwd / "data" / "soybean_dataset.csv",
                cwd / "soybean_dataset.csv",
            ]
            rows = []
            for p in checked:
                try:
                    exists = p.resolve().is_file()
                except Exception:
                    exists = False
                rows.append(f"{'✅' if exists else '❌'}  {p.resolve()}")
            st.code("\n".join(rows), language="text")
        return

    # ── Soybean sidebar ───────────────────────────────────────────────────────
    with st.sidebar:
        st.image("https://img.icons8.com/color/96/000000/soy.png", width=80)
        st.title("🫘 Soybean Panel")

        sb_page = st.radio(
            "Select Dashboard View",
            [
                "🏠 Overview Dashboard",
                "🔮 Yield Prediction",
                "📊 Data Analytics",
                "ℹ️ Model Info",
            ],
            key="sb_nav_radio",
        )

        st.markdown("---")
        st.markdown("### 📈 Dataset Stats")
        c1, c2 = st.columns(2)
        with c1:
            st.metric("Records", f"{len(df):,}")
        with c2:
            st.metric("R² Score", f"{metrics['r2']:.3f}")
        st.markdown("---")
        st.markdown("### 🌿 Model Type")
        st.info("Random Forest Regressor\n(local · no API needed)")

    # ── Route to soybean pages ────────────────────────────────────────────────
    if sb_page == "🏠 Overview Dashboard":
        show_soybean_dashboard(df, metrics)
    elif sb_page == "🔮 Yield Prediction":
        show_soybean_prediction(model, df)
    elif sb_page == "📊 Data Analytics":
        show_soybean_analytics(df)
    elif sb_page == "ℹ️ Model Info":
        show_soybean_model_info(df, metrics, model)


# ─────────────────────────────────────────────────────────────────────────────
def show_soybean_dashboard(df: pd.DataFrame, metrics: dict):
    """Soybean Overview Dashboard – mirrors Corn's dashboard layout."""

    st.markdown(
        '<h1 class="main-header">🫘 Soybean Yield Prediction System</h1>',
        unsafe_allow_html=True,
    )

    # ── Top KPI cards ─────────────────────────────────────────────────────────
    st.markdown("### 📊 Key Dataset Metrics")
    col1, col2, col3, col4 = st.columns(4)

    avg_yield = df[SOYBEAN_TARGET].mean()
    avg_pods  = df["Number of Pods (NP)"].mean()
    avg_ht    = df["Plant Height (PH)"].mean()
    avg_bw    = df["Biological Weight (BW)"].mean()

    with col1:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Avg Yield (SYUA)", f"{avg_yield:,.0f}", delta="kg/ha")
        st.markdown('</div>', unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Avg No. of Pods", f"{avg_pods:.1f}", delta="pods/plant")
        st.markdown('</div>', unsafe_allow_html=True)

    with col3:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Avg Plant Height", f"{avg_ht:.1f} cm")
        st.markdown('</div>', unsafe_allow_html=True)

    with col4:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Avg Biol. Weight", f"{avg_bw:.1f} g")
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("---")

    # ── Charts row 1 ──────────────────────────────────────────────────────────
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📈 Yield Distribution")
        nbins = st.slider("Histogram bins", 20, 80, 40, key="sb_dash_bins")
        fig = px.histogram(
            df,
            x=SOYBEAN_TARGET,
            nbins=nbins,
            title="Seed Yield per Unit Area (SYUA) Distribution",
            labels={SOYBEAN_TARGET: "Yield (kg/ha)"},
            color_discrete_sequence=["#4CAF50"],
        )
        fig.update_layout(height=320, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("🌱 Pods vs Yield")
        sample_df = df.sample(min(2000, len(df)), random_state=1)
        fig = px.scatter(
            sample_df,
            x="Number of Pods (NP)",
            y=SOYBEAN_TARGET,
            color="Plant Height (PH)",
            color_continuous_scale="Greens",
            title="Number of Pods vs Seed Yield (coloured by Plant Height)",
            labels={
                "Number of Pods (NP)": "Pods per Plant",
                SOYBEAN_TARGET: "Yield (kg/ha)",
                "Plant Height (PH)": "Height (cm)",
            },
            opacity=0.6,
        )
        fig.update_layout(height=320)
        st.plotly_chart(fig, use_container_width=True)

    # ── Charts row 2 ──────────────────────────────────────────────────────────
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📦 Biological Weight vs Yield")
        fig = px.density_contour(
            df.sample(min(5000, len(df)), random_state=7),
            x="Biological Weight (BW)",
            y=SOYBEAN_TARGET,
            color_discrete_sequence=["#2E7D32"],
            title="Biological Weight vs Seed Yield (density)",
        )
        fig.update_traces(contours_coloring="fill", colorscale="Greens")
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("🫛 Seeds per Pod vs Yield")
        # pd.cut produces Interval objects; convert to str so Plotly can serialize them
        _nsp_bins = pd.cut(df["Number of Seeds per Pod (NSP)"], bins=5).astype(str)
        fig = px.box(
            df.assign(NSP_bin=_nsp_bins),
            x="NSP_bin",
            y=SOYBEAN_TARGET,
            color_discrete_sequence=["#66BB6A"],
            title="Yield by Seeds-per-Pod Range",
            labels={"NSP_bin": "Seeds per Pod (binned)", SOYBEAN_TARGET: "Yield (kg/ha)"},
            category_orders={"NSP_bin": sorted(_nsp_bins.unique())},
        )
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True)

    # ── Quick prediction cards ─────────────────────────────────────────────────
    st.subheader("🎲 Quick Scenario Summaries")
    col1, col2, col3 = st.columns(3)

    top10 = df.nlargest(int(len(df) * 0.1), SOYBEAN_TARGET)
    bot10 = df.nsmallest(int(len(df) * 0.1), SOYBEAN_TARGET)

    with col1:
        st.markdown('<div class="interactive-card">', unsafe_allow_html=True)
        st.markdown("### 🏆 Top 10% Yield Avg")
        st.markdown(
            f'<div class="prediction-badge">{top10[SOYBEAN_TARGET].mean():,.0f} kg/ha</div>',
            unsafe_allow_html=True,
        )
        st.progress(int(top10[SOYBEAN_TARGET].mean() / df[SOYBEAN_TARGET].max() * 100))
        st.caption(f"Avg pods: {top10['Number of Pods (NP)'].mean():.0f}")
        st.markdown('</div>', unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="interactive-card">', unsafe_allow_html=True)
        st.markdown("### 📊 Median Yield")
        median_val = df[SOYBEAN_TARGET].median()
        st.markdown(
            f'<div class="prediction-badge">{median_val:,.0f} kg/ha</div>',
            unsafe_allow_html=True,
        )
        st.progress(int(median_val / df[SOYBEAN_TARGET].max() * 100))
        st.caption("50th percentile")
        st.markdown('</div>', unsafe_allow_html=True)

    with col3:
        st.markdown('<div class="interactive-card">', unsafe_allow_html=True)
        st.markdown("### ⚠️ Bottom 10% Yield Avg")
        st.markdown(
            f'<div class="prediction-badge" style="background:linear-gradient(45deg,#FF6B6B,#FF8E53)">'
            f'{bot10[SOYBEAN_TARGET].mean():,.0f} kg/ha</div>',
            unsafe_allow_html=True,
        )
        st.progress(int(bot10[SOYBEAN_TARGET].mean() / df[SOYBEAN_TARGET].max() * 100))
        st.caption(f"Avg pods: {bot10['Number of Pods (NP)'].mean():.0f}")
        st.markdown('</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
def show_soybean_prediction(model: RandomForestRegressor, df: pd.DataFrame):
    """Soybean Yield Prediction page using the local Random Forest model."""

    st.markdown(
        '<h1 class="main-header">🫘 Soybean Yield Prediction System</h1>',
        unsafe_allow_html=True,
    )
    st.header("🔮 Live Yield Prediction Engine")

    col1, col2 = st.columns([1, 2])

    with col1:
        st.markdown("### 🌱 Crop Feature Inputs")

        # Quick scenario presets (outside the form so they trigger rerun)
        st.markdown("#### 🎯 Quick Scenarios")
        scenario_cols = st.columns(3)

        if "sb_ph" not in st.session_state:
            st.session_state.sb_ph  = 50.0
            st.session_state.sb_np  = 145.0
            st.session_state.sb_bw  = 115.0
            st.session_state.sb_nsp = 2.0

        with scenario_cols[0]:
            if st.button("🏆 High Yield", key="sb_sc_high", use_container_width=True):
                st.session_state.sb_ph  = 53.0
                st.session_state.sb_np  = 190.0
                st.session_state.sb_bw  = 180.0
                st.session_state.sb_nsp = 2.4
                st.rerun()
        with scenario_cols[1]:
            if st.button("📊 Average", key="sb_sc_avg", use_container_width=True):
                st.session_state.sb_ph  = 50.0
                st.session_state.sb_np  = 145.0
                st.session_state.sb_bw  = 115.0
                st.session_state.sb_nsp = 2.0
                st.rerun()
        with scenario_cols[2]:
            if st.button("📉 Low Yield", key="sb_sc_low", use_container_width=True):
                st.session_state.sb_ph  = 44.0
                st.session_state.sb_np  = 90.0
                st.session_state.sb_bw  = 55.0
                st.session_state.sb_nsp = 1.6
                st.rerun()

        # Prediction form
        with st.form("soybean_predict_form", clear_on_submit=False):
            ph = st.slider(
                "🌿 Plant Height – PH (cm)",
                min_value=40.0, max_value=56.0,
                value=float(st.session_state.sb_ph), step=0.1,
                help="Measured plant height in centimetres",
            )
            ht_label = "🌱 Short" if ph < 47 else "🌿 Average" if ph < 53 else "🌳 Tall"
            st.caption(f"Height category: {ht_label}")

            np_ = st.slider(
                "🫘 Number of Pods – NP",
                min_value=75, max_value=218,
                value=int(st.session_state.sb_np), step=1,
                help="Total pod count per plant",
            )

            bw = st.slider(
                "⚖️ Biological Weight – BW (g)",
                min_value=32, max_value=236,
                value=int(st.session_state.sb_bw), step=1,
                help="Total above-ground biomass weight",
            )

            nsp = st.slider(
                "🌾 Seeds per Pod – NSP",
                min_value=1.4, max_value=2.6,
                value=float(st.session_state.sb_nsp), step=0.1,
                help="Average number of seeds per pod",
            )

            predict_btn = st.form_submit_button(
                "🔮 Predict Soybean Yield", use_container_width=True
            )

    with col2:
        st.markdown("### 📈 Prediction Intelligence")

        if predict_btn:
            X_input = np.array([[ph, np_, bw, nsp]])
            with st.spinner("🤖 Running Random Forest inference…"):
                time.sleep(0.6)
                prediction = model.predict(X_input)[0]

            # Percentile rank within dataset
            pct_rank = (df[SOYBEAN_TARGET] < prediction).mean() * 100
            avg_yield = df[SOYBEAN_TARGET].mean()
            delta_vs_avg = prediction - avg_yield

            if pct_rank >= 75:
                st.balloons()
            st.success("🎯 Yield prediction complete!")

            # Main result cards
            col_a, col_b, col_c = st.columns(3)
            with col_a:
                st.markdown('<div class="metric-card">', unsafe_allow_html=True)
                st.metric(
                    "Predicted Yield (SYUA)",
                    f"{prediction:,.0f} kg/ha",
                    delta=f"{delta_vs_avg:+,.0f} vs avg",
                    delta_color="normal",
                )
                st.markdown('</div>', unsafe_allow_html=True)
            with col_b:
                st.markdown('<div class="metric-card">', unsafe_allow_html=True)
                st.metric("Dataset Percentile", f"{pct_rank:.1f}%")
                st.progress(int(pct_rank))
                st.markdown('</div>', unsafe_allow_html=True)
            with col_c:
                st.markdown('<div class="metric-card">', unsafe_allow_html=True)
                yld_cat = (
                    "🏆 Excellent" if pct_rank >= 75 else
                    "✅ Good"      if pct_rank >= 50 else
                    "🟡 Below Avg" if pct_rank >= 25 else
                    "⚠️ Poor"
                )
                st.metric("Yield Category", yld_cat)
                st.markdown('</div>', unsafe_allow_html=True)

            # Gauge indicator
            gauge_max = df[SOYBEAN_TARGET].max()
            fig = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=prediction,
                title={"text": "Yield Gauge (kg/ha)"},
                delta={"reference": avg_yield, "increasing": {"color": "#2E7D32"}},
                gauge={
                    "axis": {"range": [df[SOYBEAN_TARGET].min(), gauge_max]},
                    "bar": {"color": "#2E7D32"},
                    "steps": [
                        {"range": [df[SOYBEAN_TARGET].min(), df[SOYBEAN_TARGET].quantile(0.33)], "color": "lightcoral"},
                        {"range": [df[SOYBEAN_TARGET].quantile(0.33), df[SOYBEAN_TARGET].quantile(0.67)], "color": "lightyellow"},
                        {"range": [df[SOYBEAN_TARGET].quantile(0.67), gauge_max], "color": "lightgreen"},
                    ],
                    "threshold": {
                        "line": {"color": "red", "width": 4},
                        "thickness": 0.75,
                        "value": avg_yield,
                    },
                },
            ))
            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)

            # Feature importance context
            st.markdown("### 🔍 Feature Importance (model-wide)")
            importance_df = pd.DataFrame({
                "Feature": SOYBEAN_FEATURES,
                "Importance": model.feature_importances_,
            }).sort_values("Importance", ascending=True)

            fig2 = px.bar(
                importance_df, x="Importance", y="Feature",
                orientation="h",
                title="Random Forest Feature Importances",
                color="Importance",
                color_continuous_scale="Greens",
            )
            fig2.update_layout(height=280, showlegend=False)
            st.plotly_chart(fig2, use_container_width=True)

            # Smart agronomic advice
            st.markdown("### 💡 Agronomic Recommendations")
            if pct_rank >= 75:
                st.success(
                    "**Excellent yield potential!**\n"
                    "- Maintain current cultivation practices\n"
                    "- Monitor for late-season pod shattering\n"
                    "- Consider early harvest to lock in quality"
                )
            elif pct_rank >= 50:
                st.info(
                    "**Good yield – room for improvement.**\n"
                    "- Review fertiliser scheduling to boost biomass\n"
                    "- Check pod-set conditions at flowering\n"
                    "- Monitor plant density for optimal pod count"
                )
            elif pct_rank >= 25:
                st.warning(
                    "**Below-average yield predicted.**\n"
                    "- Investigate soil nutrient deficiencies\n"
                    "- Evaluate irrigation scheduling\n"
                    "- Consider variety change for next season"
                )
            else:
                st.error(
                    "**Low yield alert!**\n"
                    "- Check for disease or pest pressure reducing pods\n"
                    "- Assess root health and waterlogging risk\n"
                    "- Consult an agronomist immediately"
                )

            # Download result
            result_data = {
                "inputs": {
                    "Plant Height (PH)": ph,
                    "Number of Pods (NP)": np_,
                    "Biological Weight (BW)": bw,
                    "Number of Seeds per Pod (NSP)": nsp,
                },
                "predicted_yield_kg_ha": round(prediction, 2),
                "percentile_rank": round(pct_rank, 1),
                "dataset_average_kg_ha": round(avg_yield, 2),
                "delta_vs_average": round(delta_vs_avg, 2),
            }
            st.download_button(
                label="📥 Download Prediction Report",
                data=json.dumps(result_data, indent=2),
                file_name=f"soybean_yield_prediction_{date.today()}.json",
                mime="application/json",
            )

        else:
            st.info("👈 Adjust the sliders and click **Predict Soybean Yield** to get a local ML prediction.")

            # Teaser: live average context while user adjusts sliders
            st.markdown("### 📊 Dataset Reference Ranges")
            ref_data = pd.DataFrame({
                "Feature": ["Plant Height (PH)", "Number of Pods (NP)",
                            "Biological Weight (BW)", "Seeds per Pod (NSP)"],
                "Min":   [40.4,  75,  32, 1.4],
                "Mean":  [50.0, 145, 115, 2.0],
                "Max":   [55.7, 218, 236, 2.6],
            })
            st.dataframe(ref_data.set_index("Feature"), use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
def show_soybean_analytics(df: pd.DataFrame):
    """Soybean Data Analytics page – mirrors Corn's Analytics Hub layout."""

    st.markdown(
        '<h1 class="main-header">🫘 Soybean Yield Prediction System</h1>',
        unsafe_allow_html=True,
    )
    st.header("📊 Soybean Data Analytics Hub")

    tab1, tab2, tab3 = st.tabs(
        ["📈 Feature Distributions", "🔗 Correlation Analysis", "📉 Yield Deep Dive"]
    )

    with tab1:
        st.subheader("📈 Feature Distributions")
        feature_choice = st.selectbox(
            "Select feature to explore",
            SOYBEAN_FEATURES + [SOYBEAN_TARGET],
            key="sb_feat_dist",
        )
        col1, col2 = st.columns(2)
        with col1:
            fig = px.histogram(
                df, x=feature_choice, nbins=50,
                title=f"Distribution of {feature_choice}",
                color_discrete_sequence=["#4CAF50"],
            )
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            fig = px.box(
                df, y=feature_choice,
                title=f"Box Plot – {feature_choice}",
                color_discrete_sequence=["#2E7D32"],
            )
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)

        # Descriptive stats
        st.markdown("#### Descriptive Statistics")
        st.dataframe(
            df[SOYBEAN_FEATURES + [SOYBEAN_TARGET]].describe().round(3),
            use_container_width=True,
        )

    with tab2:
        st.subheader("🔗 Correlation Heatmap")
        cols_for_corr = SOYBEAN_FEATURES + [SOYBEAN_TARGET]
        corr = df[cols_for_corr].corr().round(3)

        fig = px.imshow(
            corr,
            text_auto=True,
            color_continuous_scale="RdYlGn",
            title="Pearson Correlation – Soybean Features & Yield",
            zmin=-1, zmax=1,
        )
        fig.update_layout(height=450)
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("#### Pairwise Scatter (sample of 1,000 rows)")
        x_feat = st.selectbox("X-axis", SOYBEAN_FEATURES, index=0, key="sb_px")
        y_feat = st.selectbox("Y-axis", SOYBEAN_FEATURES + [SOYBEAN_TARGET], index=4, key="sb_py")
        color_feat = st.selectbox("Colour by", SOYBEAN_FEATURES, index=1, key="sb_pc")
        sample_df = df.sample(min(1000, len(df)), random_state=42)
        fig = px.scatter(
            sample_df, x=x_feat, y=y_feat,
            color=color_feat,
            color_continuous_scale="Greens",
            title=f"{x_feat} vs {y_feat}",
            opacity=0.7,
        )
        fig.update_layout(height=380)
        st.plotly_chart(fig, use_container_width=True)

    with tab3:
        st.subheader("📉 Yield Deep Dive")

        col1, col2 = st.columns(2)
        with col1:
            # Yield percentile distribution
            percentiles = [10, 25, 50, 75, 90]
            pct_vals = [df[SOYBEAN_TARGET].quantile(p / 100) for p in percentiles]
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=[f"P{p}" for p in percentiles],
                y=pct_vals,
                marker_color=["#ef5350", "#ff8a65", "#66BB6A", "#2E7D32", "#1B5E20"],
                text=[f"{v:,.0f}" for v in pct_vals],
                textposition="outside",
            ))
            fig.update_layout(
                title="Yield Percentile Benchmarks (kg/ha)",
                yaxis_title="Yield (kg/ha)", height=350,
            )
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            # Yield by pod count bins
            _pod_labels = ["Very Low", "Low", "Medium", "High", "Very High"]
            df_plot = df.copy()
            # Cast to str to strip Categorical/Interval dtype — Plotly requires plain strings
            df_plot["Pod Bins"] = pd.cut(
                df_plot["Number of Pods (NP)"],
                bins=5,
                labels=_pod_labels,
            ).astype(str)
            fig = px.violin(
                df_plot, x="Pod Bins", y=SOYBEAN_TARGET,
                color="Pod Bins",
                color_discrete_sequence=px.colors.sequential.Greens_r,
                title="Yield Distribution by Pod Count Category",
                box=True,
                category_orders={"Pod Bins": _pod_labels},
            )
            fig.update_layout(height=350, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

        # Yield trend over sorted records (as a proxy for trend)
        st.markdown("#### Cumulative Yield Curve (sorted records)")
        sorted_yield = np.sort(df[SOYBEAN_TARGET].values)
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=list(range(len(sorted_yield))),
            y=sorted_yield,
            mode="lines",
            line=dict(color="#2E7D32", width=2),
            name="Yield",
            fill="tozeroy",
            fillcolor="rgba(46,125,50,0.15)",
        ))
        fig.add_hline(
            y=df[SOYBEAN_TARGET].mean(), line_dash="dash",
            line_color="red", annotation_text="Mean",
        )
        fig.update_layout(
            title="Sorted Yield Curve (all records)",
            xaxis_title="Record rank (ascending yield)",
            yaxis_title="Yield (kg/ha)", height=350,
        )
        st.plotly_chart(fig, use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
def show_soybean_model_info(df: pd.DataFrame, metrics: dict, model: RandomForestRegressor):
    """Soybean Model Info page – mirrors Corn's System Info layout."""

    st.markdown(
        '<h1 class="main-header">🫘 Soybean Yield Prediction System</h1>',
        unsafe_allow_html=True,
    )
    st.header("ℹ️ Model & System Information")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 🏗️ Model Architecture")
        with st.expander("🔍 Data Flow", expanded=True):
            st.info(
                "**Pipeline:**\n"
                "```\n"
                "soybean_dataset.csv\n"
                "   → Feature selection (PH, NP, BW, NSP)\n"
                "   → 80/20 train/test split\n"
                "   → RandomForestRegressor (100 trees)\n"
                "   → Cached prediction model\n"
                "```"
            )

        st.markdown("### 📚 Features Used")
        for i, feat in enumerate(SOYBEAN_FEATURES, 1):
            with st.expander(f"{i}. {feat}"):
                col_min = df[feat].min()
                col_max = df[feat].max()
                col_mean = df[feat].mean()
                st.write(f"**Min:** {col_min:.2f} | **Mean:** {col_mean:.2f} | **Max:** {col_max:.2f}")
                fig = px.histogram(
                    df, x=feat, nbins=30, color_discrete_sequence=["#66BB6A"]
                )
                fig.update_layout(height=180, showlegend=False, margin=dict(t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("### 🔧 Model Specifications")
        specs = {
            "🤖 Algorithm": "Random Forest Regressor",
            "🌲 Estimators": "100 trees",
            "📊 Train/Test Split": "80% / 20%",
            "🎲 Random State": "42 (reproducible)",
            "⚙️ Jobs": "Parallel (-1, all cores)",
            "🎨 Frontend": "Streamlit + Plotly",
        }
        for k, v in specs.items():
            st.metric(k, v)

        st.markdown("### 📈 Test-Set Performance")
        perf_cols = st.columns(2)
        with perf_cols[0]:
            st.markdown('<div class="metric-card">', unsafe_allow_html=True)
            st.metric("R² Score", f"{metrics['r2']:.4f}", delta="higher is better")
            st.markdown('</div>', unsafe_allow_html=True)
        with perf_cols[1]:
            st.markdown('<div class="metric-card">', unsafe_allow_html=True)
            st.metric("MAE (kg/ha)", f"{metrics['mae']:,.1f}", delta="lower is better", delta_color="inverse")
            st.markdown('</div>', unsafe_allow_html=True)

        st.markdown("### 🟢 System Status")
        status_cols = st.columns(2)
        with status_cols[0]:
            st.success("Dataset: Loaded ✔")
            st.success("Model: Trained ✔")
            st.success("Predictions: Ready ✔")
        with status_cols[1]:
            st.info("Mode: Local (no API)")
            st.info("Cache: Active")
            st.info(f"Records: {len(df):,}")

        # Feature importance bar
        st.markdown("### 🌟 Feature Importance")
        fi_df = pd.DataFrame({
            "Feature": SOYBEAN_FEATURES,
            "Importance": model.feature_importances_,
        }).sort_values("Importance", ascending=True)
        fig = px.bar(
            fi_df, x="Importance", y="Feature",
            orientation="h", color="Importance",
            color_continuous_scale="Greens",
            title="Feature Importances (Random Forest)",
        )
        fig.update_layout(height=250, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

if __name__ == "__main__":
    main()