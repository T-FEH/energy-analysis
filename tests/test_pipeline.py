import pytest
import pandas as pd
from pathlib import Path
from src.data_fetcher import DataFetcher
from src.data_processor import DataProcessor
from unittest.mock import patch, mock_open
import json

# Mock data
MOCK_NOAA_DATA = [
    {"date": "2023-08-12T00:00:00", "datatype": "TMAX", "value": "75.0"},
    {"date": "2023-08-12T00:00:00", "datatype": "TMIN", "value": "60.0"}
]
MOCK_EIA_DATA = [
    {"period": "2023-08-12", "respondent": "NYIS", "type": "D", "timezone": "Eastern", "value": "444920"}
]

@pytest.fixture
def fetcher(tmp_path):
    config_path = tmp_path / "config.yaml"
    config_path.write_text("""
cities:
  - name: New York
    noaa_station_id: GHCND:USW00094728
    eia_region_code: NYIS
api:
  noaa_base_url: https://www.ncdc.noaa.gov/cdo-web/api/v2/data
  eia_base_url: https://api.eia.gov/v2/electricity/rto/daily-region-data/data/
  noaa_dataset: GHCND
  noaa_datatypes: TMAX,TMIN
""")
    env_path = tmp_path / ".env"
    env_path.write_text("NOAA_API_TOKEN=test_noaa_token\nEIA_API_KEY=test_eia_key")
    return DataFetcher(config_path=str(config_path), env_path=str(env_path))

@pytest.fixture
def processor(tmp_path):
    raw_dir = tmp_path / "data/raw"
    processed_dir = tmp_path / "data/processed"
    raw_dir.mkdir(parents=True)
    processed_dir.mkdir(parents=True)
    return DataProcessor(raw_dir=str(raw_dir), processed_dir=str(processed_dir))

@patch("requests.get")
def test_fetch_noaa_data(mock_get, fetcher):
    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = {"results": MOCK_NOAA_DATA}
    
    data = fetcher.fetch_noaa_data("GHCND:USW00094728", "2023-08-12", "2023-08-12")
    assert len(data) == 2
    assert data[0]["datatype"] == "TMAX"
    assert data[0]["value"] == "75.0"

@patch("requests.get")
def test_fetch_eia_data(mock_get, fetcher):
    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = {"response": {"data": MOCK_EIA_DATA}}
    
    data = fetcher.fetch_eia_data("NYIS", "2023-08-12", "2023-08-12")
    assert len(data) == 1
    assert data[0]["value"] == "444920"
    assert data[0]["type"] == "D"

def test_process_noaa_data(processor, tmp_path):
    raw_file = tmp_path / "data/raw/noaa_New_York_2023-08-12_test.json"
    with open(raw_file, "w") as f:
        json.dump(MOCK_NOAA_DATA, f)
    
    df = processor.process_noaa_data("New_York", "2023-08-12")
    assert df is not None
    assert list(df.columns) == ["city", "date", "TMAX", "TMIN"]
    assert df.iloc[0]["city"] == "New York"
    assert df.iloc[0]["TMAX"] == "75.0"

def test_process_eia_data(processor, tmp_path):
    raw_file = tmp_path / "data/raw/eia_New_York_2023-08-12_test.json"
    with open(raw_file, "w") as f:
        json.dump(MOCK_EIA_DATA, f)
    
    df = processor.process_eia_data("New_York", "2023-08-12")
    assert df is not None
    assert list(df.columns) == ["city", "date", "demand"]
    assert df.iloc[0]["city"] == "New York"
    assert df.iloc[0]["demand"] == 444920.0

def test_check_data_quality(processor):
    df = pd.DataFrame({
        "city": ["New York"],
        "date": ["2023-08-12"],
        "demand": [444920.0]
    })
    report = processor.check_data_quality(df, source="eia")
    assert report["city"] == "New York"
    assert report["missing_values"] == {"demand": 0}
    assert report["outliers"] == []
    assert report["freshness"] is False