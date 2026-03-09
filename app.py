"""
🚂 Railway Resource Planning System
A simple app to help plan better train schedules and allocations

Author: Railway Planning Team
Made to be easy to understand and modify
"""

import streamlit as st
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# SETTINGS - Easy to change
# ============================================================================

# How many seats in each coach (local trains: 100-120)
SEATS_PER_COACH = 100

# If more than 85% coaches are full, it's overcrowded
OVERCROWDING_THRESHOLD = 0.85

# If more than 75% coaches are full, it's getting full
HIGH_OCCUPANCY_THRESHOLD = 0.75

# How many days to forecast ahead (we predict 7 days)
FORECAST_DAYS = 7

# Sample data location
SAMPLE_DATA_FILE = "sample_data.csv"

# ============================================================================
# PAGE SETUP - Configure the web app
# ============================================================================

st.set_page_config(
    page_title="Railway Planning",
    page_icon="🚂",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Add some styling
st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        margin: 10px 0;
    }
    .warning-box {
        background-color: #fff3cd;
        border-left: 4px solid #ffc107;
        padding: 15px;
        margin: 10px 0;
    }
    .success-box {
        background-color: #d4edda;
        border-left: 4px solid #28a745;
        padding: 15px;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# HELPER FUNCTIONS - Do common tasks
# ============================================================================

def load_or_generate_data():
    """
    Load data from CSV file or create sample data if file doesn't exist
    This helps users get started quickly
    """
    try:
        # Try to load existing sample data
        df = pd.read_csv(SAMPLE_DATA_FILE)
        st.sidebar.success(f"✅ Loaded {len(df)} records from {SAMPLE_DATA_FILE}")
    except FileNotFoundError:
        # Create sample data if file doesn't exist
        st.sidebar.info("Creating sample data...")
        df = create_sample_data()
        df.to_csv(SAMPLE_DATA_FILE, index=False)
        st.sidebar.success("✅ Created sample data")
    
    return df

def create_sample_data():
    """
    Create realistic sample railway data for testing
    This lets users understand the format and test features
    """
    np.random.seed(42)
    
    dates = pd.date_range('2024-01-01', periods=180, freq='D')
    trains = ['TR001', 'TR002', 'TR003', 'TR004', 'TR005']
    routes = ['Mumbai-Delhi', 'Delhi-Bangalore', 'Bangalore-Chennai', 'Chennai-Mumbai']
    
    data = []
    for date in dates:
        for train in trains:
            for _ in range(3):  # Multiple journeys per train per day
                hour = np.random.randint(6, 22)
                
                # Peak hours have more passengers
                if hour in [7, 8, 9, 12, 13, 17, 18, 19]:
                    base_passengers = np.random.randint(350, 450)
                else:
                    base_passengers = np.random.randint(150, 300)
                
                # Add some randomness
                passenger_count = max(100, base_passengers + np.random.randint(-50, 50))
                num_coaches = np.random.randint(3, 6)
                
                data.append({
                    'train_id': train,
                    'route': np.random.choice(routes),
                    'datetime': datetime(date.year, date.month, date.day, hour),
                    'passenger_count': int(passenger_count),
                    'num_coaches': num_coaches,
                })
    
    df = pd.DataFrame(data)
    df['datetime'] = pd.to_datetime(df['datetime'])
    
    return df.sort_values('datetime').reset_index(drop=True)

def prepare_data(df):
    """
    Clean and prepare data for analysis
    Adds helpful columns like hour, day, occupancy_rate
    """
    df = df.copy()
    
    # Convert to datetime if it's a string
    df['datetime'] = pd.to_datetime(df['datetime'])
    
    # Extract useful information
    df['date'] = df['datetime'].dt.date
    df['hour'] = df['datetime'].dt.hour
    df['day_of_week'] = df['datetime'].dt.day_name()
    df['is_weekend'] = (df['datetime'].dt.weekday >= 5).astype(int)
    
    # Calculate how full the train is (0 to 1)
    max_seats = df['num_coaches'] * SEATS_PER_COACH
    df['occupancy_rate'] = df['passenger_count'] / max_seats
    
    return df

def get_summary_stats(df):
    """
    Show quick overview statistics
    Useful to understand the dataset at a glance
    """
    return {
        'total_journeys': len(df),
        'date_range': f"{df['date'].min()} to {df['date'].max()}",
        'unique_routes': df['route'].nunique(),
        'total_passengers': df['passenger_count'].sum(),
        'avg_passengers': int(df['passenger_count'].mean()),
        'max_passengers': df['passenger_count'].max(),
        'avg_occupancy': f"{df['occupancy_rate'].mean()*100:.1f}%",
    }

def analyze_by_hour(df):
    """
    Find which hours are busiest
    Helps schedule more trains during peak hours
    """
    hourly = df.groupby('hour').agg({
        'passenger_count': ['mean', 'max'],
        'occupancy_rate': 'mean',
        'train_id': 'count'
    }).round(2)
    
    hourly.columns = ['avg_passengers', 'max_passengers', 'avg_occupancy', 'journeys']
    return hourly.reset_index()

def analyze_by_route(df):
    """
    Compare demand across different routes
    Helps identify which routes need more resources
    """
    route_stats = df.groupby('route').agg({
        'passenger_count': ['mean', 'max', 'min'],
        'occupancy_rate': 'mean',
        'train_id': 'count'
    }).round(2)
    
    route_stats.columns = ['avg_passengers', 'max_passengers', 'min_passengers', 
                           'avg_occupancy', 'total_journeys']
    return route_stats.reset_index()

def identify_overcrowded_routes(df):
    """
    Find routes that are too crowded
    These routes need immediate attention (more coaches)
    """
    overcrowded = df[df['occupancy_rate'] > OVERCROWDING_THRESHOLD]
    
    if len(overcrowded) == 0:
        return None
    
    # Group by route to see which are most problematic
    route_crowding = overcrowded.groupby('route').size()
    
    return route_crowding.sort_values(ascending=False)

def forecast_demand(df, route=None, days=FORECAST_DAYS):
    """
    Predict passenger demand for next N days
    Uses simple linear regression (easier to understand than complex models)
    
    How it works:
    1. Convert dates to numbers (day 1, day 2, day 3, etc.)
    2. Draw a trend line through past data
    3. Extend that line into the future
    """
    
    if route:
        df = df[df['route'] == route]
    
    if len(df) < 7:
        return None  # Need at least a week of data
    
    # Daily totals
    daily = df.groupby('date')['passenger_count'].sum().reset_index()
    daily.columns = ['date', 'passengers']
    daily['date'] = pd.to_datetime(daily['date'])
    daily = daily.sort_values('date')
    
    if len(daily) < 3:
        return None  # Need at least 3 days
    
    # Convert dates to numbers for the model
    # Day 0, Day 1, Day 2, etc.
    daily['day_number'] = (daily['date'] - daily['date'].min()).dt.days
    
    # Train a simple line through the data
    X = daily[['day_number']].values
    y = daily['passengers'].values
    
    model = LinearRegression()
    model.fit(X, y)
    
    # Predict next N days
    last_day = daily['day_number'].max()
    future_days = np.array([[last_day + i] for i in range(1, days + 1)])
    future_passengers = model.predict(future_days)
    
    # Make sure predictions are positive
    future_passengers = np.maximum(future_passengers, 50)
    
    # Create result dataframe
    last_date = daily['date'].max()
    future_dates = [last_date + timedelta(days=i) for i in range(1, days + 1)]
    
    forecast = pd.DataFrame({
        'date': future_dates,
        'predicted_passengers': future_passengers.astype(int)
    })
    
    return forecast

def recommend_coaches(df):
    """
    Suggest how many coaches are needed
    
    Logic:
    - Look at current average and peak passengers
    - Calculate coaches needed to keep occupancy below 85%
    - Compare with current allocation
    """
    
    recommendations = []
    
    for route in df['route'].unique():
        route_data = df[df['route'] == route]
        
        # Current situation
        avg_passengers = route_data['passenger_count'].mean()
        max_passengers = route_data['passenger_count'].max()
        current_coaches = int(route_data['num_coaches'].mode()[0])
        avg_occupancy = route_data['occupancy_rate'].mean()
        
        # What we need: coaches to keep occupancy reasonable
        coaches_for_avg = int(np.ceil(avg_passengers / SEATS_PER_COACH))
        coaches_for_peak = int(np.ceil(max_passengers / SEATS_PER_COACH))
        coaches_for_comfort = int(np.ceil(max_passengers / (SEATS_PER_COACH * 0.75)))
        
        # Recommendation
        if avg_occupancy > OVERCROWDING_THRESHOLD:
            recommended = coaches_for_comfort
            status = "🔴 URGENT - Too crowded"
            reason = f"Occupancy {avg_occupancy*100:.0f}% (should be < 85%)"
        elif avg_occupancy > HIGH_OCCUPANCY_THRESHOLD:
            recommended = coaches_for_peak
            status = "🟡 MEDIUM - Getting crowded"
            reason = f"Occupancy {avg_occupancy*100:.0f}% (should be < 75%)"
        else:
            recommended = current_coaches
            status = "🟢 OK - Adequate"
            reason = f"Occupancy {avg_occupancy*100:.0f}% is good"
        
        change = recommended - current_coaches
        
        recommendations.append({
            'route': route,
            'current_coaches': current_coaches,
            'recommended_coaches': recommended,
            'change': change,
            'avg_passengers': int(avg_passengers),
            'peak_passengers': int(max_passengers),
            'status': status,
            'reason': reason
        })
    
    return pd.DataFrame(recommendations)

# ============================================================================
# MAIN APP - Web interface
# ============================================================================

def main():
    """Main app flow"""
    
    # Header
    st.markdown("# 🚂 Railway Resource Planning System")
    st.markdown("Making train scheduling and allocation decisions with data")
    
    # Load data
    df = load_or_generate_data()
    
    # Prepare data
    df = prepare_data(df)
    
    # Sidebar for navigation and file upload
    st.sidebar.markdown("## 📁 Data Management")
    
    # Option to upload custom data
    uploaded_file = st.sidebar.file_uploader(
        "Upload your CSV file",
        type=['csv']
    )
    
    if uploaded_file:
        try:
            df = pd.read_csv(uploaded_file)
            df = prepare_data(df)
            st.sidebar.success("✅ Data loaded!")
        except Exception as e:
            st.sidebar.error(f"Error loading file: {e}")
    
    # Navigation tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Overview",
        "📈 Analysis", 
        "🔮 Forecast",
        "🎯 Recommendations"
    ])
    
    # ========================================================================
    # TAB 1: OVERVIEW
    # ========================================================================
    with tab1:
        st.subheader("📊 Quick Overview")
        
        # Get stats
        stats = get_summary_stats(df)
        
        # Show key metrics in columns
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Journeys", stats['total_journeys'])
        
        with col2:
            st.metric("Routes", stats['unique_routes'])
        
        with col3:
            st.metric("Avg Passengers", stats['avg_passengers'])
        
        with col4:
            st.metric("Avg Occupancy", stats['avg_occupancy'])
        
        # Show date range
        st.info(f"📅 Data from {stats['date_range']}")
        
        # Quick insights
        st.subheader("🔍 Key Insights")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Find peak hour
            hourly = analyze_by_hour(df)
            peak_hour = hourly.loc[hourly['avg_passengers'].idxmax()]
            st.write(f"⏰ **Peak Hour**: {int(peak_hour['hour'])}:00 - {int(peak_hour['avg_passengers'])} passengers")
        
        with col2:
            # Find busiest route
            route_stats = analyze_by_route(df)
            busiest_route = route_stats.loc[route_stats['avg_passengers'].idxmax()]
            st.write(f"🚂 **Busiest Route**: {busiest_route['route']} - {int(busiest_route['avg_passengers'])} passengers")
        
        # Overcrowding alert
        overcrowded = identify_overcrowded_routes(df)
        if overcrowded is not None:
            st.markdown('<div class="warning-box">', unsafe_allow_html=True)
            st.warning(f"⚠️ **Overcrowding Alert**: {overcrowded.index[0]} has {overcrowded.iloc[0]} overcrowded journeys")
            st.markdown('</div>', unsafe_allow_html=True)
    
    # ========================================================================
    # TAB 2: ANALYSIS
    # ========================================================================
    with tab2:
        st.subheader("📈 Detailed Analysis")
        
        analysis_col1, analysis_col2 = st.columns(2)
        
        with analysis_col1:
            st.write("### Hourly Demand Pattern")
            hourly = analyze_by_hour(df)
            
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=hourly['hour'],
                y=hourly['avg_passengers'],
                name='Average Passengers',
                marker_color='#636EFA'
            ))
            fig.update_layout(
                xaxis_title="Hour of Day",
                yaxis_title="Passengers",
                height=400,
                showlegend=False
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with analysis_col2:
            st.write("### Route-wise Demand")
            route_stats = analyze_by_route(df)
            
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=route_stats['route'],
                y=route_stats['avg_passengers'],
                name='Average Passengers',
                marker_color='#EF553B'
            ))
            fig.update_layout(
                xaxis_title="Route",
                yaxis_title="Passengers",
                height=400,
                showlegend=False
            )
            st.plotly_chart(fig, use_container_width=True)
        
        # Occupancy by route
        st.write("### Occupancy Rate by Route")
        route_stats = analyze_by_route(df)
        route_stats['occupancy_pct'] = (route_stats['avg_occupancy'] * 100).round(1)
        
        # Color code occupancy
        def occupancy_color(occ):
            if occ > OVERCROWDING_THRESHOLD:
                return "🔴"
            elif occ > HIGH_OCCUPANCY_THRESHOLD:
                return "🟡"
            else:
                return "🟢"
        
        route_stats['indicator'] = route_stats['avg_occupancy'].apply(occupancy_color)
        
        display_df = route_stats[['indicator', 'route', 'occupancy_pct', 'avg_passengers', 'total_journeys']]
        display_df.columns = ['Status', 'Route', 'Occupancy %', 'Avg Passengers', 'Journeys']
        
        st.dataframe(display_df, use_container_width=True, hide_index=True)
    
    # ========================================================================
    # TAB 3: FORECAST
    # ========================================================================
    with tab3:
        st.subheader("🔮 Passenger Demand Forecast")
        
        # Let user select a route or see all
        forecast_routes = ['All Routes'] + sorted(df['route'].unique().tolist())
        selected_route = st.selectbox("Select Route to Forecast", forecast_routes)
        
        route_param = None if selected_route == 'All Routes' else selected_route
        
        # Generate forecast
        forecast = forecast_demand(df, route=route_param, days=FORECAST_DAYS)
        
        if forecast is not None:
            # Show forecast table
            st.write("### Next 7 Days Prediction")
            forecast['date'] = forecast['date'].dt.strftime('%Y-%m-%d')
            st.dataframe(forecast, use_container_width=True, hide_index=True)
            
            # Show chart
            st.write("### Forecast Chart")
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=forecast['date'],
                y=forecast['predicted_passengers'],
                mode='lines+markers',
                name='Predicted Passengers',
                line=dict(color='#00CC96', width=3),
                marker=dict(size=8)
            ))
            fig.update_layout(
                xaxis_title="Date",
                yaxis_title="Passengers",
                height=400,
                hovermode='x unified'
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Insight
            avg_predicted = forecast['predicted_passengers'].mean()
            st.info(f"📊 Average predicted passengers: **{int(avg_predicted)}** over next {FORECAST_DAYS} days")
        else:
            st.warning("⚠️ Not enough data to forecast (need at least 7 days)")
    
    # ========================================================================
    # TAB 4: RECOMMENDATIONS
    # ========================================================================
    with tab4:
        st.subheader("🎯 Resource Recommendations")
        
        recommendations = recommend_coaches(df)
        
        # Summary
        st.write("### Summary")
        routes_ok = (recommendations['change'] == 0).sum()
        routes_add = (recommendations['change'] > 0).sum()
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Routes", len(recommendations))
        with col2:
            st.metric("Routes OK", routes_ok)
        with col3:
            st.metric("Need More Coaches", routes_add)
        
        # Detailed recommendations
        st.write("### Detailed Recommendations by Route")
        
        for idx, row in recommendations.iterrows():
            with st.expander(f"{row['status']} {row['route']}"):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.write(f"**Current**: {row['current_coaches']} coaches")
                    st.write(f"**Recommended**: {row['recommended_coaches']} coaches")
                    st.write(f"**Change**: {row['change']:+d} coach(es)")
                
                with col2:
                    st.write(f"**Avg Passengers**: {row['avg_passengers']}")
                    st.write(f"**Peak Passengers**: {row['peak_passengers']}")
                    st.write(f"**Current Occupancy**: ~{row['avg_passengers']//(row['current_coaches']*SEATS_PER_COACH//100)}%")
                
                with col3:
                    st.write("**Action**:")
                    st.write(row['reason'])
        
        # Overall statistics
        st.divider()
        st.write("### Overall Fleet Statistics")
        
        total_current = recommendations['current_coaches'].sum()
        total_recommended = recommendations['recommended_coaches'].sum()
        total_add = total_recommended - total_current
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.write(f"**Current Total Coaches**: {total_current}")
        with col2:
            st.write(f"**Recommended Total**: {total_recommended}")
        with col3:
            if total_add > 0:
                st.write(f"**Coaches to Add**: {total_add} ➕")
            else:
                st.write(f"**Coaches Adequate** ✅")

# ============================================================================
# RUN THE APP
# ============================================================================

if __name__ == "__main__":
    main()
