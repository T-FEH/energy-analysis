import os
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
import requests
import yaml
from dotenv import load_dotenv
import time
import argparse

# Configure logging
logging.basicConfig(
    filename="logs/pipeline.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

class DataFetcher:
    def __init__(self, config_path="config/config.yaml", env_path=".env"):
        """Initialize with config and .env file paths."""
        load_dotenv(env_path)
        self.noaa_token = os.getenv("NOAA_API_TOKEN")
        self.eia_key = os.getenv("EIA_API_KEY")
        
        with open(config_path, "r") as f:
            self.config = yaml.safe_load(f)
        
        self.cities = self.config["cities"]
        self.noaa_base_url = self.config["api"]["noaa_base_url"]
        self.eia_base_url = self.config["api"]["eia_base_url"]
        self.noaa_dataset = self.config["api"]["noaa_dataset"]
        self.noaa_datatypes = self.config["api"]["noaa_datatypes"].split(",")
        
        self.raw_data_dir = Path("data/raw")
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        
        if not os.access(self.raw_data_dir, os.W_OK):
            logger.error(f"No write permission for {self.raw_data_dir}")
            raise PermissionError(f"Cannot write to {self.raw_data_dir}")

    def fetch_noaa_data(self, station_id, start_date, end_date):
        """Fetch weather data from NOAA for a station and date range."""
        params = {
            "datasetid": self.noaa_dataset,
            "stationid": station_id,
            "startdate": start_date,
            "enddate": end_date,
            "datatypeid": self.noaa_datatypes,
            "units": "standard",
            "limit": 1000
        }
        headers = {"token": self.noaa_token}
        
        try:
            response = requests.get(self.noaa_base_url, params=params, headers=headers)
            response.raise_for_status()
            data = response.json()
            results = data.get("results", [])
            if not results:
                logger.warning(f"No NOAA data returned for {station_id} from {start_date} to {end_date}")
                return []
            logger.info(f"Fetched NOAA data for {station_id} from {start_date} to {end_date}")
            return results
        except requests.RequestException as e:
            logger.error(f"Failed to fetch NOAA data for {station_id}: {str(e)}")
            return []

    def fetch_eia_data(self, region_code, start_date, end_date):
        """Fetch energy data from EIA for a region and date range."""
        url = f"{self.eia_base_url}?api_key={self.eia_key}&frequency=daily&data[0]=value&facets[respondent][]={region_code}&start={start_date}&end={end_date}"
        
        try:
            response = requests.get(url)
            response.raise_for_status()
            data = response.json()
            results = data.get("response", {}).get("data", [])
            if not results:
                logger.warning(f"No EIA data returned for {region_code} from {start_date} to {end_date}")
                return []
            logger.info(f"Fetched EIA data for {region_code} from {start_date} to {end_date}")
            return results
        except requests.RequestException as e:
            logger.error(f"Failed to fetch EIA data for {region_code}: {str(e)}")
            return []

    def save_raw_data(self, data, source, city, date):
        """Save raw data as JSON with timestamp."""
        if not data:
            logger.warning(f"No data to save for {source} - {city} - {date}")
            return
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = self.raw_data_dir / f"{source}_{city}_{date}_{timestamp}.json"
        try:
            with open(filename, "w") as f:
                json.dump(data, f, indent=2)
            logger.info(f"Saved {source} data for {city} on {date} to {filename}")
        except Exception as e:
            logger.error(f"Failed to save {source} data for {city} to {filename}: {str(e)}")

    def fetch_daily_data(self, date=None):
        """Fetch and save data for a single day (default: today)."""
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        for city in self.cities:
            city_name = city["name"].replace(" ", "_")
            station_id = city["noaa_station_id"]
            region_code = city["eia_region_code"]
            
            # Fetch NOAA weather data
            noaa_data = self.fetch_noaa_data(station_id, date, date)
            self.save_raw_data(noaa_data, "noaa", city_name, date)
            
            # Fetch EIA energy data
            eia_data = self.fetch_eia_data(region_code, date, date)
            self.save_raw_data(eia_data, "eia", city_name, date)
            
            time.sleep(1)

    def fetch_historical_data(self, days=90, end_date=None):
        """Fetch historical data for all cities (default: 90 days ending today)."""
        if end_date is None:
            end_date = datetime.now().date()
        else:
            end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
        start_date = (end_date - timedelta(days=days)).strftime("%Y-%m-%d")
        end_date = end_date.strftime("%Y-%m-%d")
        
        for city in self.cities:
            city_name = city["name"].replace(" ", "_")
            station_id = city["noaa_station_id"]
            region_code = city["eia_region_code"]
            
            # Fetch NOAA historical data
            noaa_data = self.fetch_noaa_data(station_id, start_date, end_date)
            self.save_raw_data(noaa_data, "noaa_historical", city_name, f"{start_date}_{end_date}")
            
            # Fetch EIA historical data
            eia_data = self.fetch_eia_data(region_code, start_date, end_date)
            self.save_raw_data(eia_data, "eia_historical", city_name, f"{start_date}_{end_date}")
            
            time.sleep(1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch NOAA and EIA data")
    parser.add_argument("--date", default=datetime.now().strftime("%Y-%m-%d"), help="Date in YYYY-MM-DD")
    parser.add_argument("--days", type=int, default=90, help="Number of days for historical data")
    args = parser.parse_args()
    
    fetcher = DataFetcher()
    fetcher.fetch_daily_data(date=args.date)
    fetcher.fetch_historical_data(days=args.days, end_date=args.date)