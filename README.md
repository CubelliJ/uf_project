# UF (Unidad de Fomento) Analysis Project

This project analyzes and forecasts the variation of UF (Unidad de Fomento) in Chile by examining inflation trends and seasonality.

## Project Structure

- `data/` - Raw and processed data files
- `scripts/` - Analysis and data collection scripts
- `notebooks/` - Jupyter notebooks for exploration
- `requirements.txt` - Python dependencies

## Getting Started

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Get Data

#### Option A: Using INE API (Recommended - Official Source)
The script automatically fetches real monthly CPI data from INE (Instituto Nacional de Estadísticas) Chile:

```bash
python scripts/fetch_data.py
```

This method:
- Uses INE's official public API (`api-calculadora.ine.cl`)
- Provides actual monthly CPI data from December 2009 to present
- Requires **no API key or registration**
- Is the official source for Chilean inflation data

#### Option B: Manual Data
If you prefer to manually download data from INE or if the API is unavailable:

1. Visit [INE - Índices de Precios](https://www.ine.cl/estadisticas/economia/indices-de-precios)
2. Download the monthly IPC (CPI) data
3. Save it as `data/chile_inflation.csv` with the following format:

```csv
date,cpi
2010-01-01,95.23
2010-02-01,95.67
2010-03-01,96.12
2010-04-01,96.45
```

**Required format:**
- Column 1: `date` - Date in YYYY-MM-DD format (first day of each month)
- Column 2: `cpi` - Consumer Price Index value (numeric)
- File must be saved as: `data/chile_inflation.csv`

The analysis script will automatically detect and use this file.

### 3. Run Analysis

```bash
python scripts/analyze.py
```

This will:
- Analyze trends in inflation data
- Detect seasonality patterns
- Generate visualizations
- Save plots to `data/inflation_analysis.png`

## Data Sources

✅ **Primary Source: INE API (Recommended)**

The script automatically fetches REAL monthly CPI data from INE (Instituto Nacional de Estadísticas) Chile using their public API (`api-calculadora.ine.cl`).

**What it provides:**
- Monthly CPI variations from official source
- Reconstructed CPI index series starting from December 2009 (base = 100)
- Calculated monthly inflation rates
- 192+ monthly observations (December 2009 to present)
- **No API key or registration required**

**Fallback options** (if INE API is unavailable):
1. **Manual Data** - Download from INE website and save as CSV (see format above)
2. **World Bank** - No key required, but only annual data (interpolated to monthly - not ideal)
3. **Sample Data** - `scripts/create_sample_data.py` generates synthetic data for testing (NOT real data)

