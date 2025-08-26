# Energy Analysis Dashboard

This project analyzes the relationship between weather (temperature) and energy demand in five U.S. cities (New York, Chicago, Houston, Phoenix, Seattle) using NOAA and EIA APIs. It features an automated data pipeline, a Streamlit dashboard with interactive visualizations, and unit tests to ensure reliability. The goal is to provide actionable insights for energy companies to optimize power generation by understanding weather-driven demand patterns.

## Business Context
Energy utilities lose millions due to inaccurate demand forecasting. By integrating NOAA weather data (daily high/low temperatures) and EIA energy data (daily demand in megawatthours), this project enables utilities to identify patterns, such as higher demand during temperature extremes, seasonal trends, and weekday-weekend differences. These insights help reduce waste and costs.

## Features
- **Data Pipeline**:
  - Fetches daily and historical (90-day) data from NOAA (GHCND dataset) and EIA (RTO daily data).
  - Processes data into CSVs with quality checks (missing values, outliers, freshness).
  - Logs errors to `logs/pipeline.log` for debugging.
- **Visualizations** (Streamlit dashboard):
  - **Geographic Overview**: Interactive map showing temperature, energy demand, and % change from yesterday for each city, color-coded (red for high demand, green for low).
  - **Time Series**: Dual-axis plot of temperature (left, solid) and demand (right, dotted) over 90 days, with city filter and weekend shading.
  - **Correlation Analysis**: Scatter plot of temperature vs. demand, color-coded by city, with regression line, R², and correlation coefficient.
  - **Usage Patterns Heatmap**: Average demand by temperature range (<50°F, 50-60°F, etc.) and day of week, with city filter and annotated values.
  - **Data Quality Metrics**: Table of missing values, outliers, and freshness over time.
- **Tests**: Unit tests for data fetching, processing, and quality checks using `pytest`.
- **Configuration**: `config.yaml` for easy city and API endpoint updates.

## Project Structure
- energy-analysis/
    ├── config/
    │   └── config.yaml        # API endpoints and city configurations
    ├── data/
    │   ├── raw/              # Raw JSON data from APIs
    │   └── processed/        # Processed CSV data and quality reports
    ├── dashboards/
    │   └── app.py            # Streamlit dashboard
    ├── logs/
    │   └── pipeline.log      # Pipeline logs
    ├── src/
    │   ├── data_fetcher.py   # Fetches NOAA and EIA data
    │   └── data_processor.py # Processes data into CSVs
    ├── tests/
    │   └── test_pipeline.py  # Unit tests (TBD)
    ├── .env                  # Environment variables (API keys)
    ├── requirements.txt      # Python dependencies
    ├── README.md             # This file
    └── AI_USAGE.md           # AI assistance documentation


## Prerequisites
- **System**: WSL with fish shell on Ubuntu (or similar Linux).
- **IDE**: VS Code.
- **Python**: 3.12.
- **API Keys**:
  - NOAA: Register at https://www.ncdc.noaa.gov/cdo-web/token.
  - EIA: Register at https://www.eia.gov/opendata/register.php.
- **Dependencies**: Managed via `pyproject.toml` with `uv`.

## Setup
1. **Clone Repository** (replace with your repo URL):
   ```bash
   git clone <your-repo-url>
   cd project1-energy-analysis

2. **Set up virtual environment (FISH)**:
    ```bash
    python -m venv .venv
    source .venv/bin/activate.fish

3. **Install dependencies**:
    ```bash
    uv sync

    Dependencies (pyproject.toml):
    toml
    [project]
    dependencies = [
        "requests==2.31.0",
        "pandas==2.2.2",
        "pyyaml==6.0.1",
        "python-dotenv==1.0.1",
        "streamlit==1.38.0",
        "plotly==5.22.0",
        "folium==0.17.0",
        "streamlit-folium==0.22.0",
        "scipy==1.14.0",
        "pytest==8.3.2",
        "pytest-mock==3.14.0",
        "pluggy==1.6.0",
        "iniconfig==2.0.0",
    ]

4. **Configure API keys**:
    Create .env:
    ```bash
    echo "NOAA_API_TOKEN=your_noaa_token" > .env
    echo "EIA_API_KEY=your_eia_key" >> .env

5. **Verify Configuration**:
    Check config/config.yaml:

    ```yaml
    cities:
  - name: New York
    noaa_station_id: GHCND:USW00094728
    eia_region_code: NYIS
  - name: Chicago
    noaa_station_id: GHCND:USW00094846
    eia_region_code: PJM
  - name: Houston
    noaa_station_id: GHCND:USW00012960
    eia_region_code: ERCO
  - name: Phoenix
    noaa_station_id: GHCND:USW00023183
    eia_region_code: AZPS
  - name: Seattle
    noaa_station_id: GHCND:USW00024233
    eia_region_code: SCL
    api:
    noaa_base_url: https://www.ncdc.noaa.gov/cdo-web/api/v2/data
    eia_base_url: https://api.eia.gov/v2/electricity/rto/daily-region-data/data/
    noaa_dataset: GHCND
    noaa_datatypes: TMAX,TMIN


## Usage

1. Fetch Data:
    ```bash
    uv run python src/data_fetcher.py
    Saves JSON to data/raw/ (e.g., eia_Chicago_2023-08-12.json).

2. Process Data:
    ```bash
    uv run python src/data_processor.py
    Generates CSVs in data/processed/ (e.g., eia_Chicago_2023-08-12.csv).

3. Run Dashboard:
    ```bash
    uv run streamlit run dashboards/app.py
    Opens at http://localhost:8501 with:

    - Map: Temperature, demand, % change.
    - Time Series: 90-day trends with city filter.
    - Correlation: Scatter with regression.
    - Heatmap: Demand patterns.
    - Quality Metrics: Table of data quality.


4. Run Tests:
    ```bash
    uv run pytest tests/test_pipeline.py -v

5. Automate Daily Runs:
    Run manually:
    ```bash
    ./run_pipeline.sh

    Or schedule via cron (1 AM daily):
    ```bash
    crontab -e

    Add:
    ```text
    0 1 * * * /home/tife/project1-energy-analysis/run_pipeline.sh >> /home/tife/project1-energy-analysis/logs/cron.log 2>&1


## Technical Details

- Data Sources:

    - NOAA: GHCND dataset, TMAX/TMIN in tenths of °C (converted to °F).
    - EIA: Daily demand (MWh) for regions (NYIS, PJM, ERCO, AZPS, SCL).


- Quality Checks:

    - Missing Values: Counts nulls in TMAX, TMIN, demand.
    - Outliers: Flags TMAX > 130°F or < -50°F, negative demand.
    - Freshness: Flags data older than 24 hours.


- Pipeline:

    - Handles API failures with try-except blocks.
    - Uses UTC for consistent timestamps.
    - Stores raw JSON and processed CSVs.


- Visualizations:

    - Built with Plotly and Folium for interactivity.
    - Sidebar filters for cities and date range.


- Tests: Cover fetching, processing, and quality checks.

## Troubleshooting

- API Errors:

    - Verify keys in **.env**.
    - Test with curl:
    ```bash
    curl "https://api.eia.gov/v2/electricity/rto/daily-region-data/data/?api_key=YOUR_EIA_KEY&frequency=daily&data[0]=value&facets[respondent][]=NYIS&start=2023-08-12&end=2023-08-12"



- No Data:

    - Check data/raw/ and logs/pipeline.log.
    - Ensure config.yaml matches city table.


- Dashboard:

    - Verify CSVs in data/processed/.
    - Check uv pip list for dependencies.


- Cron:

    - Check logs/cron.log for errors.
    - Ensure run_pipeline.sh has execute permissions:
    ```bash
    chmod +x run_pipeline.sh