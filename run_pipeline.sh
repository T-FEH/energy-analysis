#!/bin/bash
source /home/tife/project1-energy-analysis/.venv/bin/activate
uv run python /home/tife/project1-energy-analysis/src/data_fetcher.py
uv run python /home/tife/project1-energy-analysis/src/data_processor.py

