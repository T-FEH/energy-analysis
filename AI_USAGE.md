# AI Usage Documentation

This project used Grok, created by xAI, to assist with development. Below is a detailed summary of AI contributions, prompts, mistakes, time saved, and lessons learned.

## AI Tool Used
- **Grok** (xAI): Assisted with code generation, debugging, and documentation.

## Effective Prompts
- "Generate a Python script to fetch NOAA and EIA API data for five cities."
- "Debug this error: AttributeError: 'list' object has no attribute 'get' in data_fetcher.py."
- "Fix TypeError: '<' not supported between instances in data_processor.py."
- "Create a Streamlit dashboard with a map, time series, correlation plot, and heatmap."
- "Correct this dashboard error: TypeError: cut() got an unexpected keyword argument 'observed'."

## AI Contributions
1. **Project Setup**:
   - Generated directory structure: `config/`, `src/`, `dashboards/`, `tests/`.
   - Created initial files: `config.yaml`, `data_fetcher.py`, `data_processor.py`, `app.py`.
   - Provided `pyproject.toml` (replacing `requirements.txt`) with pinned dependencies.
2. **Data Fetching**:
   - Wrote `data_fetcher.py` for NOAA (GHCND) and EIA (RTO daily) API calls.
   - Debugged errors: `curl` bad range, EIA `data[0]=value`, `facets[respondent][]`, timezone issues.
3. **Data Processing**:
   - Structured `data_processor.py` for JSON-to-CSV conversion and quality checks.
   - Fixed errors: `AttributeError: 'list' object has no attribute 'get'`, `TypeError: '<' not supported`.
   - Ensured numeric conversion of EIA `demand` values.
4. **Dashboard Development**:
   - Generated `app.py` with Plotly (time series, correlation, heatmap) and Folium (map).
   - Fixed errors: `strchr:` typo in latitude mapping, `TypeError: cut() got an unexpected keyword argument 'observed'`.
5. **Testing**:
   - Created `test_pipeline.py` with unit tests for fetching, processing, and quality checks.
   - Debugged `ModuleNotFoundError: No module named 'src'` by adding `pythonpath` to `pyproject.toml`.
6. **Documentation**:
   - Drafted `README.md` with setup and usage instructions.
   - Created this `AI_USAGE.md`.

## AI Mistakes and Fixes
1. **EIA API Parameter Error**:
   - **Issue**: Incorrect parameter syntax caused `curl` failures.
   - **Fix**: Updated `data[0]=value` and `facets[respondent][]` in `data_fetcher.py`.
   - **Learned**: Always verify API documentation for exact parameter formats.
2. **TypeError in Data Processing**:
   - **Issue**: `TypeError: '<' not supported` due to non-numeric data comparison.
   - **Fix**: Converted EIA `demand` to float in `data_processor.py`.
   - **Learned**: Validate data types before comparisons.
3. **Dashboard Error**:
   - **Issue**: `TypeError: cut() got an unexpected keyword argument 'observed'` in heatmap.
   - **Fix**: Removed `observed` from `pd.cut` and applied to `groupby`.
   - **Learned**: Check `pandas` version compatibility for parameters.
4. **Test Import Error**:
   - **Issue**: `ModuleNotFoundError: No module named 'src'`.
   - **Fix**: Added `pythonpath = [".", "src"]` to `pyproject.toml`.
   - **Learned**: Configure `pytest` to include project root in `sys.path`.

## Human Contributions
- Provided API keys and `config.yaml` details.
- Ran scripts, shared logs, and reported errors (e.g., `AttributeError`, `TypeError`).
- Validated CSVs and dashboard visualizations.
- Directed focus on EIA API issues and dashboard fixes.
- Removed `requirements.txt` and adopted `pyproject.toml` with `uv`.

## Time Saved Estimate
- **Setup and Coding**: ~10 hours saved by generating initial scripts and structure.
- **Debugging**: ~5 hours saved by diagnosing errors (e.g., API parameters, `pd.cut`).
- **Documentation**: ~3 hours saved by drafting `README.md` and `AI_USAGE.md`.
- **Total**: ~18 hours, allowing focus on validation and refinement.

## Lessons Learned
- **API Handling**: Precise parameter and error handling are critical for robust pipelines.
- **Dependency Management**: Using `pyproject.toml` with `uv` simplifies environment setup.
- **Debugging**: Iterative testing with logs and outputs is key to identifying issues.
- **Documentation**: Clear, concise instructions are essential for junior developers.

## Notes
- All AI-generated code was manually reviewed and tested.
- Sensitive data (API keys) was managed in `.env` and redacted from outputs.
- Grok was used iteratively, refining code based on error logs and user feedback.