import pytest
import json
from pathlib import Path
from src.data_processor import DataProcessor
from src.data_fetcher import DataFetcher

MOCK_NOAA_DATA = [
    {
        "date": "2023-08-12T00:00:00",
        "datatype": "TMAX",
        "station": "GHCND:USW00094728",
        "value": 750,
        "city": "New York"
    },
    {
        "date": "2023-08-12T00:00:00",
        "datatype": "TMIN",
        "station": "GHCND:USW00094728",
        "value": 650,
        "city": "New York"
    }
]

MOCK_EIA_DATA = [
    {
        "period": "2023-08-12",
        "respondent": "NYIS",
        "type": "D",
        "timezone": "Eastern",
        "value": 10000
    }
]

@pytest.fixture
def processor(tmp_path):
    return DataProcessor(raw_dir=tmp_path / "data/raw", processed_dir=tmp_path / "data/processed")

@pytest.fixture
def fetcher():
    return DataFetcher()

def test_fetch_noaa_data(fetcher, mocker):
    mocker.patch("requests.get", return_value=mocker.Mock(status_code=200, json=lambda: {"results": MOCK_NOAA_DATA}))
    data = fetcher.fetch_noaa_data("GHCND:USW00094728", "2023-08-12", "2023-08-12")
    assert data == MOCK_NOAA_DATA

def test_fetch_eia_data(fetcher, mocker):
    mocker.patch("requests.get", return_value=mocker.Mock(status_code=200, json=lambda: {"response": {"data": MOCK_EIA_DATA}}))
    data = fetcher.fetch_eia_data("NYIS", "2023-08-12", "2023-08-12")
    assert data == MOCK_EIA_DATA

def test_process_noaa_data(processor, tmp_path):
    raw_file = tmp_path / "data/raw/noaa_New_York_2023-08-12_test.json"
    raw_file.parent.mkdir(parents=True)
    with open(raw_file, "w") as f:
        json.dump(MOCK_NOAA_DATA, f)

    df = processor.process_noaa_data("New_York", "2023-08-12")
    assert df is not None
    assert list(df.columns) == ["city", "date", "TMAX", "TMIN"]
    assert df.iloc[0]["city"] == "New York"
    assert df.iloc[0]["TMAX"] == 75.0
    assert df.iloc[0]["TMIN"] == 65.0

def test_process_eia_data(processor, tmp_path):
    raw_file = tmp_path / "data/raw/eia_New_York_2023-08-12_test.json"
    raw_file.parent.mkdir(parents=True)
    with open(raw_file, "w") as f:
        json.dump(MOCK_EIA_DATA, f)

    df = processor.process_eia_data("New_York", "2023-08-12")
    assert df is not None
    assert list(df.columns) == ["city", "date", "demand"]
    assert df.iloc[0]["city"] == "New York"
    assert df.iloc[0]["demand"] == 10000.0

def test_check_data_quality(processor, tmp_path):
    raw_file = tmp_path / "data/raw/noaa_New_York_2023-08-12_test.json"
    raw_file.parent.mkdir(parents=True)
    with open(raw_file, "w") as f:
        json.dump(MOCK_NOAA_DATA, f)

    df = processor.process_noaa_data("New_York", "2023-08-12")
    report = processor.check_data_quality(df, source="noaa")
    assert report["city"] == "New York"
    assert report["missing_values"] == {"TMAX": 0, "TMIN": 0}
    assert report["outliers"] == []