import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
from datetime import datetime, timedelta
import folium
from streamlit_folium import st_folium
from scipy.stats import linregress
import logging

# Configure logging
logging.basicConfig(
    filename="logs/dashboard.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Set page config
st.set_page_config(layout="wide", page_title="Energy Analysis Dashboard")

# City coordinates
CITY_COORDS = {
    "New York": (40.7128, -74.0060),
    "Chicago": (41.8781, -87.6298),
    "Houston": (29.7604, -95.3698),
    "Phoenix": (33.4484, -112.0740),
    "Seattle": (47.6062, -122.3321)
}

# Load data
@st.cache_data
def load_data(date, data_type="daily"):
    processed_dir = Path("data/processed")
    noaa_dfs = []
    eia_dfs = []
    
    for city in CITY_COORDS.keys():
        city_underscore = city.replace(" ", "_")
        if data_type == "daily":
            noaa_file = processed_dir / f"noaa_{city_underscore}_{date}.csv"
            eia_file = processed_dir / f"eia_{city_underscore}_{date}.csv"
            if noaa_file.exists():
                noaa_df = pd.read_csv(noaa_file)
                noaa_dfs.append(noaa_df)
                logger.info(f"Loaded NOAA data for {city} on {date}: {noaa_file}")
            else:
                logger.warning(f"No NOAA data file found for {city} on {date}: {noaa_file}")
            if eia_file.exists():
                eia_df = pd.read_csv(eia_file)
                eia_dfs.append(eia_df)
                logger.info(f"Loaded EIA data for {city} on {date}: {eia_file}")
            else:
                logger.warning(f"No EIA data file found for {city} on {date}: {eia_file}")
        else:  # historical
            noaa_files = list(processed_dir.glob(f"noaa_historical_{city_underscore}_*.csv"))
            eia_files = list(processed_dir.glob(f"eia_historical_{city_underscore}_*.csv"))
            if noaa_files:
                noaa_df = pd.read_csv(max(noaa_files, key=lambda x: x.stat().st_mtime))
                noaa_df["date"] = pd.to_datetime(noaa_df["date"]).dt.strftime("%Y-%m-%d")
                filtered_noaa = noaa_df[noaa_df["date"] == date]
                if not filtered_noaa.empty:
                    noaa_dfs.append(filtered_noaa)
                    logger.info(f"Loaded historical NOAA data for {city} on {date}")
                else:
                    logger.warning(f"No historical NOAA data for {city} on {date}")
            if eia_files:
                eia_df = pd.read_csv(max(eia_files, key=lambda x: x.stat().st_mtime))
                eia_df["date"] = pd.to_datetime(eia_df["date"]).dt.strftime("%Y-%m-%d")
                filtered_eia = eia_df[eia_df["date"] == date]
                if not filtered_eia.empty:
                    eia_dfs.append(filtered_eia)
                    logger.info(f"Loaded historical EIA data for {city} on {date}")
                else:
                    logger.warning(f"No historical EIA data for {city} on {date}")
    
    noaa_df = pd.concat(noaa_dfs, ignore_index=True) if noaa_dfs else pd.DataFrame(columns=["city", "date", "TMAX", "TMIN"])
    eia_df = pd.concat(eia_dfs, ignore_index=True) if eia_dfs else pd.DataFrame(columns=["city", "date", "demand"])
    logger.info(f"Loaded data for {date} ({data_type}): NOAA rows={len(noaa_df)}, EIA rows={len(eia_df)}")
    return noaa_df, eia_df

# Sidebar
st.sidebar.title("Filters")
cities = list(CITY_COORDS.keys())
selected_cities = st.sidebar.multiselect("Select Cities", cities, default=cities)
default_date = datetime.now().date() - timedelta(days=1)  # Yesterday
date_input = st.sidebar.date_input(
    "Select Date",
    value=default_date,
    min_value=datetime(2025, 4, 2).date(),
    max_value=datetime.now().date()
)
selected_date = date_input.strftime("%Y-%m-%d")

# Load quality data
quality_files = list(Path("data/processed").glob("quality_report_*.csv"))
quality_data = pd.concat([pd.read_csv(f) for f in quality_files], ignore_index=True) if quality_files else pd.DataFrame(columns=["city", "date", "missing_values", "outliers", "freshness"])
logger.info(f"Loaded {len(quality_files)} quality report files")

# Visualization 1: Geographic Overview
st.header("Geographic Overview")
st.write(f"Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

noaa_df, eia_df = load_data(selected_date, "daily")
if noaa_df.empty and eia_df.empty:
    noaa_df, eia_df = load_data(selected_date, "historical")
    if noaa_df.empty and eia_df.empty:
        st.error(f"No data available for {selected_date}. Try another date.")
        logger.error(f"No data (daily or historical) for {selected_date}")
    else:
        st.warning(f"No daily data for {selected_date}. Using historical data.")
        logger.info(f"Using historical data for {selected_date}")

if not noaa_df.empty or not eia_df.empty:
    daily_merged = noaa_df.merge(eia_df, on=["city", "date"], how="outer")
    daily_merged["demand"] = daily_merged["demand"].fillna(0)
    
    yesterday = (datetime.strptime(selected_date, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
    _, yesterday_eia = load_data(yesterday, "daily")
    if yesterday_eia.empty:
        _, yesterday_eia = load_data(yesterday, "historical")
    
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
        logger.warning(f"No yesterday data for {yesterday}")
    
    demands = daily_merged["demand"].dropna()
    low_threshold = demands.quantile(0.25) if not demands.empty else 0
    high_threshold = demands.quantile(0.75) if not demands.empty else float("inf")
    
    def get_color(demand):
        if pd.isna(demand) or demand == 0:
            return "gray"
        if demand >= high_threshold:
            return "red"
        elif demand <= low_threshold:
            return "green"
        return "yellow"
    
    daily_merged["color"] = daily_merged["demand"].apply(get_color)
    
    m = folium.Map(location=[39.8283, -98.5795], zoom_start=4)
    for _, row in daily_merged.iterrows():
        if row["city"] in selected_cities:
            lat, lon = CITY_COORDS[row["city"]]
            popup_text = (
                f"<b>{row['city']}</b><br>"
                f"Temp: {row['TMAX']:.1f}°F{' (N/A)' if pd.isna(row['TMAX']) else ''}<br>"
                f"Energy: {row['demand']:.0f} MWh{' (N/A)' if pd.isna(row['demand']) else ''}<br>"
                f"% Change: {row['percent_change']:.2f}%{' (N/A)' if pd.isna(row['percent_change']) else ''}"
            )
            folium.CircleMarker(
                location=[lat, lon],
                radius=10,
                popup=popup_text,
                color=row["color"],
                fill=True,
                fill_color=row["color"]
            ).add_to(m)
            logger.info(f"Added marker for {row['city']} on {selected_date}")
    
    st_folium(m, width=725, height=500)
else:
    st.error("No data available for the selected date.")
    logger.error(f"No data available for {selected_date}")

# Visualization 2: Time Series Analysis
st.header("Time Series Analysis")
city_option = st.selectbox("Select City", ["All Cities"] + cities)

historical_noaa_files = list(Path("data/processed").glob("noaa_historical_*.csv"))
historical_eia_files = list(Path("data/processed").glob("eia_historical_*.csv"))
historical_noaa = pd.concat([pd.read_csv(f) for f in historical_noaa_files], ignore_index=True) if historical_noaa_files else pd.DataFrame(columns=["city", "date", "TMAX", "TMIN"])
historical_eia = pd.concat([pd.read_csv(f) for f in historical_eia_files], ignore_index=True) if historical_eia_files else pd.DataFrame(columns=["city", "date", "demand"])

if not historical_noaa.empty:
    historical_noaa["date"] = pd.to_datetime(historical_noaa["date"])
    historical_noaa = historical_noaa[historical_noaa["city"].isin(selected_cities)]
    
    fig = go.Figure()
    plot_noaa = historical_noaa if city_option == "All Cities" else historical_noaa[historical_noaa["city"] == city_option]
    
    fig.add_trace(go.Scatter(
        x=plot_noaa["date"],
        y=plot_noaa["TMAX"],
        name="Max Temp (°F)",
        line=dict(color="red")
    ))
    
    if not historical_eia.empty:
        historical_eia["date"] = pd.to_datetime(historical_eia["date"])
        historical_eia = historical_eia[historical_eia["city"].isin(selected_cities)]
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
    logger.warning("No historical NOAA data available")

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
    st.write("No data for correlation analysis.")
    logger.warning("No data for correlation analysis")

# Visualization 4: Usage Patterns Heatmap
st.header("Usage Patterns Heatmap")
if not historical_eia.empty and not historical_noaa.empty:
    historical_eia["date"] = pd.to_datetime(historical_eia["date"])
    historical_eia["day_of_week"] = pd.Categorical(
        historical_eia["date"].dt.day_name(),
        categories=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
        ordered=True
    )
    # Merge to align temperature and demand data
    merged_data = historical_eia.merge(historical_noaa[["city", "date", "TMAX"]], on=["city", "date"], how="inner")
    merged_data["temp_range"] = pd.cut(
        merged_data["TMAX"],
        bins=[-float("inf"), 50, 60, 70, 80, 90, float("inf")],
        labels=["<50°F", "50-60°F", "60-70°F", "70-80°F", "80-90°F", ">90°F"],
        include_lowest=True
    )
    
    heatmap_data = merged_data.groupby(["temp_range", "day_of_week"], observed=True)["demand"].mean().unstack()
    fig = px.imshow(
        heatmap_data,
        labels=dict(x="Day of Week", y="Temperature Range", color="Energy Demand (MWh)"),
        title="Average Energy Demand by Temperature Range and Day of Week",
        color_continuous_scale="RdBu_r"
    )
    fig.update_traces(text=heatmap_data.values.round(0), texttemplate="%{text}")
    st.plotly_chart(fig, use_container_width=True)
else:
    st.write("No data for heatmap.")
    logger.warning("No data for heatmap")

# Visualization 5: Data Quality Metrics
st.header("Data Quality Metrics")
if not quality_data.empty:
    quality_data["date"] = pd.to_datetime(quality_data["date"])
    quality_data = quality_data[quality_data["city"].isin(selected_cities)]
    st.write("Quality metrics over time (missing values, outliers, freshness):")
    st.dataframe(
        quality_data[["city", "date", "missing_values", "outliers", "freshness"]].style.set_properties(**{
            'text-align': 'left',
            'font-size': '12pt',
            'border': '1px solid #ddd',
            'padding': '5px'
        }).set_table_styles([
            {'selector': 'th', 'props': [('text-align', 'left'), ('font-size', '12pt'), ('border', '1px solid #ddd'), ('padding', '5px')]}
        ]),
        use_container_width=True
    )
else:
    st.write("No quality data available.")
    logger.warning("No quality data available")