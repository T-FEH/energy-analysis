# AI Usage Documentation

This project used Grok, created by xAI, to assist with development, debugging, and documentation of the Energy Analysis Dashboard. Below is a detailed summary of AI contributions, prompts, mistakes, time saved, and lessons learned.

## AI Tool Used
- **Grok** (xAI): Assisted with code generation, debugging, and documentation via interactive prompts in VS Code on WSL with fish shell.

## Effective Prompts
- "Generate a Python script to fetch NOAA and EIA API data for five cities."
- "Debug AttributeError: 'list' object has no attribute 'get' in data_fetcher.py."
- "Fix TypeError: '<' not supported between instances in data_processor.py."
- "Create a Streamlit dashboard with a map, time series, correlation plot, heatmap, and data quality table."
- "Fix missing New York marker in dashboard map for 2025-08-23."
- "Debug run_pipeline.sh error: data_processor.py: argument --date: expected one argument."
- "Set Streamlit dashboard default date to yesterday instead of 2025-08-13."

## AI Contributions
1. **Project Setup**:
   - Generated directory structure: `config/`, `src/`, `dashboards/`, `tests/`.
   - Created initial files: `config.yaml`, `data_fetcher.py`, `data_processor.py`, `app.py`, `run_pipeline.sh`.
   - Provided `pyproject.toml` with pinned dependencies, replacing `requirements.txt`.
2. **Data Fetching**:
   - Wrote `data_fetcher.py` for NOAA (GHCND) and EIA (RTO daily) API calls.
   - Debugged errors: incorrect EIA parameters (`data[0]=value`, `facets[respondent][]`), timezone mismatches.
3. **Data Processing**:
   - Structured `data_processor.py` for JSON-to-CSV conversion, quality checks (missing values, outliers, 2-day freshness).
   - Fixed errors: `AttributeError: 'list' object has no attribute 'get'`, `TypeError: '<' not supported`, EIA `demand` type conversion.
   - Ensured freshness logic (`(today - data_date).days <= 2`).
4. **Dashboard Development**:
   - Generated `app.py` with:
     - Folium map (Geographic Overview).
     - Plotly charts (Time Series, Correlation, Heatmap).
     - Data Quality Metrics table.
   - Fixed issues:
     - Missing New York marker (added logging, `how="outer"` merge).
     - Heatmap day-of-week order (`pd.Categorical` for Monday-Sunday).
     - “Squishy” quality table (added `padding: 5px`, `use_container_width=True`).
     - Hardcoded default date (changed to `datetime.now().date() - timedelta(days=1)`).
5. **Testing**:
   - Created `test_pipeline.py` with unit tests for fetching, processing, and quality checks.
   - Fixed `ModuleNotFoundError: No module named 'src'` by adding `pythonpath = [".", "src"]` to `pyproject.toml`.
6. **Documentation**:
   - Drafted `README.md` (setup, usage, troubleshooting).
   - Drafted `AI_USAGE.md` (this file).
   - Provided video script for `demo.mp4`.

## AI Mistakes and Fixes
1. **EIA API Parameter Error**:
   - **Issue**: Incorrect parameter syntax caused `curl` failures.
   - **Fix**: Updated `data[0]=value` and `facets[respondent][]` in `data_fetcher.py`.
   - **Learned**: Verify API documentation for exact parameter formats.
2. **TypeError in Data Processing**:
   - **Issue**: `TypeError: '<' not supported` due to non-numeric data comparison.
   - **Fix**: Converted EIA `demand` to float in `data_processor.py`.
   - **Learned**: Validate data types before comparisons.
3. **Dashboard Error**:
   - **Issue**: `TypeError: cut() got an unexpected keyword argument 'observed'` in heatmap.
   - **Fix**: Removed `observed` from `pd.cut`, applied to `groupby`.
   - **Learned**: Check `pandas` version compatibility.
4. **Pipeline Error**:
   - **Issue**: `data_processor.py: argument --date: expected one argument` due to typo (`RECENT_DAT`).
   - **Fix**: Corrected to `RECENT_DATE` in `run_pipeline.sh`.
   - **Learned**: Double-check variable names in shell scripts.
5. **Dashboard New York Issue**:
   - **Issue**: New York marker missing in Geographic Overview.
   - **Fix**: Added logging, ensured `how="outer"` merge in `app.py`.
   - **Learned**: Log data loading to diagnose missing cities.

## Human Contributions
- Provided API keys and `config.yaml` details.
- Ran pipeline and dashboard, shared logs (e.g., `pipeline.log`, `dashboard.log`).
- Reported errors (e.g., `AttributeError`, `TypeError`, missing New York marker).
- Validated dashboard functionality (e.g., New York marker, heatmap order, default date).
- Directed focus on specific fixes (e.g., generic default date, 2025-08-23 data).
- Adopted `pyproject.toml` with `uv` and removed `requirements.txt`.
- Confirmed final functionality.

## Time Saved Estimate
- **Setup and Coding**: ~10 hours saved by generating initial scripts and structure.
- **Debugging**: ~6 hours saved by diagnosing errors (e.g., API parameters, `pd.cut`, `run_pipeline.sh` typo, New York marker).
- **Documentation**: ~3 hours saved by drafting `README.md`, `AI_USAGE.md`, and video script.
- **Total**: ~19 hours, allowing focus on validation and refinement.

## Lessons Learned
- **API Handling**: Precise parameter and error handling are critical for robust pipelines.
- **Dependency Management**: `pyproject.toml` with `uv` simplifies environment setup.
- **Debugging**: Iterative testing with logs (`pipeline.log`, `dashboard.log`) is key.
- **Documentation**: Clear instructions are essential for junior developers.
- **Dashboard Design**: Logging and robust data handling (e.g., `how="outer"`) prevent visualization failures.

## Notes
- All AI-generated code was manually reviewed and tested in VS Code.
- Sensitive data (API keys) was managed in `.env` and redacted from outputs.
- Grok was used iteratively, refining code based on user feedback and logs.