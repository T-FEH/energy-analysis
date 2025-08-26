import json
import logging
import os
from pathlib import Path
import pandas as pd
from datetime import datetime, timedelta
import argparse
import yaml

# Configure logging
logging.basicConfig(
    filename="logs/pipeline.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

class DataProcessor:
    def __init__(self, raw_dir="data/raw", processed_dir="data/processed", config_path="config/config.yaml"):
        """Initialize with directories for raw and processed data."""
        self.raw_dir = Path(raw_dir)
        self.processed_dir = Path(processed_dir)
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        
        with open(config_path, "r") as f:
            self.config = yaml.safe_load(f)
        self.cities = [city["name"].replace(" ", "_") for city in self.config["cities"]]
        
        if not os.access(self.processed_dir, os.W_OK):
            logger.error(f"No write permission for {self.processed_dir}")
            raise PermissionError(f"Cannot write to {self.processed_dir}")

    def process_noaa_data(self, city, date):
        """Process NOAA raw data for a city and date into a DataFrame."""
        files = list(self.raw_dir.glob(f"noaa_{city}_{date}_*.json"))
        if not files:
            logger.warning(f"No NOAA data file found for {city} on {date}")
            return None
        
        latest_file = max(files, key=lambda x: x.stat().st_mtime)
        logger.info(f"Processing NOAA file: {latest_file}")
        
        with open(latest_file, "r") as f:
            data = json.load(f)
        
        # Handle NOAA data (list or dict with 'results')
        records = data.get("results", data) if isinstance(data, dict) else data
        if not records:
            logger.warning(f"No valid NOAA data for {city} on {date}")
            return None
        
        # Create records with explicit city column
        processed_records = []
        for entry in records:
            if isinstance(entry, dict) and "datatype" in entry and "value" in entry:
                processed_records.append({
                    "city": city.replace("_", " "),
                    "date": entry.get("date", date).split("T")[0],
                    "datatype": entry["datatype"],
                    "value": entry["value"]
                })
        
        df = pd.DataFrame(processed_records)
        if df.empty:
            logger.warning(f"No valid NOAA data for {city} on {date}")
            return None
        
        try:
            df = df.pivot(index=["city", "date"], columns="datatype", values="value").reset_index()
            df.columns = ["city", "date", "TMAX", "TMIN"]
            df["TMAX"] = pd.to_numeric(df["TMAX"], errors="coerce") / 10  # Convert tenths of °C to °F
            df["TMIN"] = pd.to_numeric(df["TMIN"], errors="coerce") / 10
        except Exception as e:
            logger.error(f"Failed to pivot NOAA data for {city} on {date}: {str(e)}")
            return None
        
        return df

    def process_eia_data(self, city, date):
        """Process EIA raw data for a city and date into a DataFrame."""
        files = list(self.raw_dir.glob(f"eia_{city}_{date}_*.json"))
        if not files:
            logger.warning(f"No EIA data file found for {city} on {date}")
            return None
        
        latest_file = max(files, key=lambda x: x.stat().st_mtime)
        logger.info(f"Processing EIA file: {latest_file}")
        
        with open(latest_file, "r") as f:
            data = json.load(f)
        
        # Handle EIA data (list or dict with 'response' and 'data')
        records = data.get("response", {}).get("data", data) if isinstance(data, dict) else data
        if not records:
            logger.warning(f"No valid EIA data for {city} on {date}")
            return None
        
        processed_records = []
        for entry in records:
            if isinstance(entry, dict) and entry.get("type") == "D" and entry.get("timezone") == "Eastern":
                processed_records.append({
                    "city": city.replace("_", " "),
                    "date": entry.get("period"),
                    "demand": float(entry.get("value", None)) if entry.get("value") is not None else None
                })
        
        df = pd.DataFrame(processed_records)
        if df.empty:
            logger.warning(f"No valid EIA demand data for {city} on {date}")
            return None
        
        return df

    def check_data_quality(self, df, source="noaa"):
        """Perform quality checks on the DataFrame."""
        if df is None or df.empty:
            return {
                "missing_values": "All data missing",
                "outliers": [],
                "freshness": False
            }
        
        report = {"city": df["city"].iloc[0], "date": df["date"].iloc[0]}
        
        if source == "noaa":
            missing = df[["TMAX", "TMIN"]].isna().sum().to_dict()
            report["missing_values"] = missing
            outliers = []
            if not df["TMAX"].isna().all():
                tmax_outliers = df[(df["TMAX"] > 130) | (df["TMAX"] < -50)][["city", "date", "TMAX"]]
                outliers.extend(tmax_outliers.to_dict("records"))
            if not df["TMIN"].isna().all():
                tmin_outliers = df[(df["TMIN"] > 130) | (df["TMIN"] < -50)][["city", "date", "TMIN"]]
                outliers.extend(tmin_outliers.to_dict("records"))
            report["outliers"] = outliers
        else:  # eia
            missing = df[["demand"]].isna().sum().to_dict()
            report["missing_values"] = missing
            outliers = []
            if not df["demand"].isna().all():
                demand_outliers = df[df["demand"] < 0][["city", "date", "demand"]]
                outliers.extend(demand_outliers.to_dict("records"))
            report["outliers"] = outliers
        
        data_date = datetime.strptime(df["date"].iloc[0], "%Y-%m-%d").date()
        today = datetime.now().date()
        is_fresh = (today - data_date).days <= 2  # Within 2 days
        report["freshness"] = is_fresh
        
        return report

    def save_processed_data(self, df, source, city, date):
        """Save processed DataFrame as CSV."""
        if df is None or df.empty:
            logger.warning(f"No data to save for {source} - {city} - {date}")
            return
        filename = self.processed_dir / f"{source}_{city}_{date}.csv"
        df.to_csv(filename, index=False)
        logger.info(f"Saved processed {source} data for {city} on {date} to {filename}")

    def process_daily_data(self, date=None):
        """Process NOAA and EIA data for all cities for a given date."""
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        quality_reports = []
        
        for city in self.cities:
            noaa_df = self.process_noaa_data(city, date)
            if noaa_df is not None:
                self.save_processed_data(noaa_df, "noaa", city, date)
                quality_report = self.check_data_quality(noaa_df, source="noaa")
                quality_reports.append(quality_report)
            
            eia_df = self.process_eia_data(city, date)
            if eia_df is not None:
                self.save_processed_data(eia_df, "eia", city, date)
                quality_report = self.check_data_quality(eia_df, source="eia")
                quality_reports.append(quality_report)
        
        report_df = pd.DataFrame(quality_reports)
        if not report_df.empty:
            report_file = self.processed_dir / f"quality_report_{date}.csv"
            report_df.to_csv(report_file, index=False)
            logger.info(f"Saved quality report for {date} to {report_file}")

    def process_historical_data(self, start_date=None, end_date=None):
        """Process historical NOAA and EIA data for all cities."""
        if end_date is None:
            end_date = datetime.now().strftime("%Y-%m-%d")
        if start_date is None:
            start_date = (datetime.strptime(end_date, "%Y-%m-%d") - timedelta(days=90)).strftime("%Y-%m-%d")
        
        quality_reports = []
        
        for city in self.cities:
            files = list(self.raw_dir.glob(f"noaa_historical_{city}_{start_date}_{end_date}_*.json"))
            if files:
                latest_file = max(files, key=lambda x: x.stat().st_mtime)
                logger.info(f"Processing historical NOAA file: {latest_file}")
                
                with open(latest_file, "r") as f:
                    data = json.load(f)
                
                # Handle NOAA data (list or dict with 'results')
                records = data.get("results", data) if isinstance(data, dict) else data
                if not records:
                    logger.warning(f"No valid historical NOAA data for {city}")
                    continue
                
                processed_records = []
                for entry in records:
                    if isinstance(entry, dict) and "datatype" in entry and "value" in entry:
                        processed_records.append({
                            "city": city.replace("_", " "),
                            "date": entry.get("date", f"{start_date}").split("T")[0],
                            "datatype": entry["datatype"],
                            "value": entry["value"]
                        })
                
                df = pd.DataFrame(processed_records)
                if not df.empty:
                    try:
                        df = df.pivot(index=["city", "date"], columns="datatype", values="value").reset_index()
                        df.columns = ["city", "date", "TMAX", "TMIN"]
                        df["TMAX"] = pd.to_numeric(df["TMAX"], errors="coerce") / 10  # Convert to °F
                        df["TMIN"] = pd.to_numeric(df["TMIN"], errors="coerce") / 10
                        self.save_processed_data(df, "noaa_historical", city, f"{start_date}_{end_date}")
                        quality_report = self.check_data_quality(df, source="noaa")
                        quality_reports.append(quality_report)
                    except Exception as e:
                        logger.error(f"Failed to pivot historical NOAA data for {city}: {str(e)}")
                else:
                    logger.warning(f"No valid historical NOAA data for {city}")
            
            files = list(self.raw_dir.glob(f"eia_historical_{city}_{start_date}_{end_date}_*.json"))
            if files:
                latest_file = max(files, key=lambda x: x.stat().st_mtime)
                logger.info(f"Processing historical EIA file: {latest_file}")
                
                with open(latest_file, "r") as f:
                    data = json.load(f)
                
                # Handle EIA data (list or dict with 'response' and 'data')
                records = data.get("response", {}).get("data", data) if isinstance(data, dict) else data
                if not records:
                    logger.warning(f"No valid historical EIA data for {city}")
                    continue
                
                processed_records = []
                for entry in records:
                    if isinstance(entry, dict) and entry.get("type") == "D" and entry.get("timezone") == "Eastern":
                        processed_records.append({
                            "city": city.replace("_", " "),
                            "date": entry.get("period"),
                            "demand": float(entry.get("value", None)) if entry.get("value") is not None else None
                        })
                
                df = pd.DataFrame(processed_records)
                if not df.empty:
                    self.save_processed_data(df, "eia_historical", city, f"{start_date}_{end_date}")
                    quality_report = self.check_data_quality(df, source="eia")
                    quality_reports.append(quality_report)
                else:
                    logger.warning(f"No valid historical EIA demand data for {city}")
        
        report_df = pd.DataFrame(quality_reports)
        if not report_df.empty:
            report_file = self.processed_dir / f"quality_report_historical_{start_date}_{end_date}.csv"
            report_df.to_csv(report_file, index=False)
            logger.info(f"Saved historical quality report to {report_file}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Process NOAA and EIA data")
    parser.add_argument("--date", default=datetime.now().strftime("%Y-%m-%d"), help="Date in YYYY-MM-DD")
    args = parser.parse_args()
    
    processor = DataProcessor()
    processor.process_daily_data(date=args.date)
    processor.process_historical_data(end_date=args.date)