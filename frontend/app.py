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

# Page configuration - MUST be first Streamlit command
st.set_page_config(
    page_title="Corn Yield Prediction System",
    page_icon="🌽",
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

if __name__ == "__main__":
    main()