import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
from datetime import datetime, timedelta
import folium
from streamlit_folium import st_folium
from scipy.stats import linregress

# Set page config
st.set_page_config(layout="wide", page_title="Energy Analysis Dashboard")

# Load data
@st.cache_data
def load_data():
    processed_dir = Path("data/processed")
    daily_noaa_files = list(processed_dir.glob("noaa_*_2023-08-12.csv"))
    daily_eia_files = list(processed_dir.glob("eia_*_2023-08-12.csv"))
    historical_noaa_files = list(processed_dir.glob("noaa_historical_*_2023-05-14_2023-08-12.csv"))
    historical_eia_files = list(processed_dir.glob("eia_historical_*_2023-05-14_2023-08-12.csv"))
    quality_files = list(processed_dir.glob("quality_report_*.csv"))
    
    daily_noaa = pd.concat([pd.read_csv(f) for f in daily_noaa_files], ignore_index=True) if daily_noaa_files else pd.DataFrame()
    daily_eia = pd.concat([pd.read_csv(f) for f in daily_eia_files], ignore_index=True) if daily_eia_files else pd.DataFrame()
    historical_noaa = pd.concat([pd.read_csv(f) for f in historical_noaa_files], ignore_index=True) if historical_noaa_files else pd.DataFrame()
    historical_eia = pd.concat([pd.read_csv(f) for f in historical_eia_files], ignore_index=True) if historical_eia_files else pd.DataFrame()
    quality_data = pd.concat([pd.read_csv(f) for f in quality_files], ignore_index=True) if quality_files else pd.DataFrame()
    
    return daily_noaa, daily_eia, historical_noaa, historical_eia, quality_data

# Sidebar
st.sidebar.title("Filters")
cities = ["New York", "Chicago", "Houston", "Phoenix", "Seattle"]
selected_cities = st.sidebar.multiselect("Select Cities", cities, default=cities)
date_range = st.sidebar.date_input(
    "Select Date Range",
    value=(datetime(2023, 5, 14), datetime(2023, 8, 12)),
    min_value=datetime(2023, 5, 14),
    max_value=datetime(2023, 8, 12)
)

# Load data
daily_noaa, daily_eia, historical_noaa, historical_eia, quality_data = load_data()

# Filter data
if not historical_noaa.empty:
    historical_noaa = historical_noaa[historical_noaa["city"].isin(selected_cities)]
    historical_noaa["date"] = pd.to_datetime(historical_noaa["date"])
    historical_noaa = historical_noaa[
        (historical_noaa["date"] >= pd.to_datetime(date_range[0])) &
        (historical_noaa["date"] <= pd.to_datetime(date_range[1]))
    ]
if not historical_eia.empty:
    historical_eia = historical_eia[historical_eia["city"].isin(selected_cities)]
    historical_eia["date"] = pd.to_datetime(historical_eia["date"])
    historical_eia = historical_eia[
        (historical_eia["date"] >= pd.to_datetime(date_range[0])) &
        (historical_eia["date"] <= pd.to_datetime(date_range[1]))
    ]

# Visualization 1: Geographic Overview
st.header("Geographic Overview")
st.write(f"Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if not daily_noaa.empty and not daily_eia.empty:
    daily_noaa["lat"] = daily_noaa["city"].map({
        "New York": 40.7128, "Chicago": 41.8781, "Houston": 29.7604,
        "Phoenix": 33.4484, "Seattle": 47.6062
    })
    daily_noaa["lon"] = daily_noaa["city"].map({
        "New York": -74.0060, "Chicago": -87.6298, "Houston": -95.3698,
        "Phoenix": -112.0740, "Seattle": -122.3321
    })
    
    # Load yesterday's EIA data
    yesterday = (datetime.strptime("2023-08-12", "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
    yesterday_files = list(Path("data/processed").glob(f"eia_*_{yesterday}.csv"))
    yesterday_eia = pd.concat([pd.read_csv(f) for f in yesterday_files], ignore_index=True) if yesterday_files else pd.DataFrame()
    
    daily_merged = daily_noaa.merge(daily_eia, on=["city", "date"], how="left")
    daily_merged["demand"] = daily_merged["demand"].fillna(0)
    
    # Calculate % change
    if not yesterday_eia.empty:
        daily_merged = daily_merged.merge(
            yesterday_eia[["city", "demand"]].rename(columns={"demand": "yesterday_demand"}),
            on="city",
            how="left"
        )
        daily_merged["yesterday_demand"] = daily_merged["yesterday_demand"].fillna(0)
        daily_merged["percent_change"] = (
            (daily_merged["demand"] - daily_merged["yesterday_demand"]) / daily_merged["yesterday_demand"] * 100
        ).round(2).replace([float("inf"), -float("inf")], 0)
    else:
        daily_merged["percent_change"] = 0
    
    max_demand = daily_merged["demand"].max()
    daily_merged["color"] = daily_merged["demand"].apply(
        lambda x: "red" if x > max_demand * 0.7 else "green"
    )
    
    m = folium.Map(location=[39.8283, -98.5795], zoom_start=4)
    for _, row in daily_merged.iterrows():
        folium.Marker(
            location=[row["lat"], row["lon"]],
            popup=f"{row['city']}<br>Temp: {row['TMAX']}°F<br>Energy: {row['demand']} MWh<br>% Change: {row['percent_change']}%",
            icon=folium.Icon(color=row["color"])
        ).add_to(m)
    
    st_folium(m, width=700, height=500)
else:
    st.write("No daily data available.")

# Visualization 2: Time Series Analysis
st.header("Time Series Analysis")
city_option = st.selectbox("Select City", ["All Cities"] + cities)

if not historical_noaa.empty:
    fig = go.Figure()
    plot_noaa = historical_noaa if city_option == "All Cities" else historical_noaa[historical_noaa["city"] == city_option]
    
    fig.add_trace(go.Scatter(
        x=plot_noaa["date"],
        y=plot_noaa["TMAX"],
        name="Max Temp (°F)",
        line=dict(color="red")
    ))
    
    if not historical_eia.empty:
        plot_eia = historical_eia if city_option == "All Cities" else historical_eia[historical_eia["city"] == city_option]
        fig.add_trace(go.Scatter(
            x=plot_eia["date"],
            y=plot_eia["demand"],
            name="Energy Demand (MWh)",
            line=dict(color="blue", dash="dot"),
            yaxis="y2"
        ))
        fig.update_layout(
            yaxis2=dict(title="Energy Demand (MWh)", overlaying="y", side="right")
        )
    
    start_date = plot_noaa["date"].min()
    end_date = plot_noaa["date"].max()
    current_date = start_date
    while current_date <= end_date:
        if current_date.weekday() >= 5:
            fig.add_vrect(
                x0=current_date,
                x1=current_date + timedelta(days=1),
                fillcolor="gray",
                opacity=0.2,
                layer="below"
            )
        current_date += timedelta(days=1)
    
    fig.update_layout(
        title="Temperature and Energy Demand Over Time",
        xaxis_title="Date",
        yaxis_title="Temperature (°F)",
        legend=dict(x=0, y=1),
        showlegend=True
    )
    
    st.plotly_chart(fig, use_container_width=True)
else:
    st.write("No historical data available.")

# Visualization 3: Correlation Analysis
st.header("Correlation Analysis")
if not historical_noaa.empty and not historical_eia.empty:
    merged_data = historical_noaa.merge(historical_eia, on=["city", "date"], how="inner")
    fig = px.scatter(
        merged_data,
        x="TMAX",
        y="demand",
        color="city",
        hover_data=["date"],
        title="Temperature vs. Energy Demand"
    )
    
    valid_data = merged_data.dropna(subset=["TMAX", "demand"])
    if not valid_data.empty:
        slope, intercept, r_value, _, _ = linregress(valid_data["TMAX"], valid_data["demand"])
        fig.add_trace(go.Scatter(
            x=valid_data["TMAX"],
            y=slope * valid_data["TMAX"] + intercept,
            mode="lines",
            name=f"Fit: y={slope:.2f}x+{intercept:.2f}, R²={r_value**2:.2f}"
        ))
        st.write(f"Correlation Coefficient: {r_value:.2f}")
    
    st.plotly_chart(fig, use_container_width=True)
else:
    st.write("Pending EIA data for correlation analysis.")

# Visualization 4: Usage Patterns Heatmap
st.header("Usage Patterns Heatmap")
if not historical_eia.empty:
    historical_eia["date"] = pd.to_datetime(historical_eia["date"])
    historical_eia["day_of_week"] = historical_eia["date"].dt.day_name()
    historical_eia["temp_range"] = pd.cut(
        historical_noaa["TMAX"],
        bins=[-float("inf"), 50, 60, 70, 80, 90, float("inf")],
        labels=["<50°F", "50-60°F", "60-70°F", "70-80°F", "80-90°F", ">90°F"]
    )
    
    heatmap_data = historical_eia.groupby(["temp_range", "day_of_week"], observed=False)["demand"].mean().unstack()
    fig = px.imshow(
        heatmap_data,
        labels=dict(x="Day of Week", y="Temperature Range", color="Energy Demand (MWh)"),
        title="Average Energy Demand by Temperature Range and Day of Week",
        color_continuous_scale="RdBu_r"
    )
    fig.update_traces(text=heatmap_data.values.round(0), texttemplate="%{text}")
    st.plotly_chart(fig, use_container_width=True)
else:
    st.write("Pending EIA data for heatmap.")

# Visualization 5: Data Quality Metrics
st.header("Data Quality Metrics")
if not quality_data.empty:
    quality_data["date"] = pd.to_datetime(quality_data["date"])
    st.write("Quality metrics over time (missing values, outliers, freshness):")
    st.dataframe(quality_data[["city", "date", "missing_values", "outliers", "freshness"]])
else:
    st.write("No quality data available.")