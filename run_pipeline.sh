#!/bin/bash
source /home/tife/project1-energy-analysis/.venv/bin/activate
RECENT_DATE="2025-08-24"
# PAST_DATE="2025-07-01"
uv run python /home/tife/project1-energy-analysis/src/data_fetcher.py --date $RECENT_DATE
uv run python /home/tife/project1-energy-analysis/src/data_processor.py --date $RECENT_DATE
# uv run python /home/tife/project1-energy-analysis/src/data_fetcher.py --date $PAST_DATE
# uv run python /home/tife/project1-energy-analysis/src/data_processor.py --date $PAST_DATE