# Getting Real Monthly Chilean Inflation Data

## ✅ Current Status

**The script now automatically fetches REAL monthly CPI data from INE (Instituto Nacional de Estadísticas) Chile!**

The script uses the INE's public API (`api-calculadora.ine.cl`) to reconstruct monthly CPI indices from official monthly variations. This provides actual monthly data, not interpolated annual data.

## Best Options for Real Monthly Data

### Option 1: FRED API (Recommended - FREE)
### Option 1: INE API (Recommended - Official Source, FREE, No Registration)

**This is the preferred method and works automatically!**

INE (Instituto Nacional de Estadísticas) is Chile's official statistics agency and provides the authoritative source for CPI data.

**Steps:**
1. Simply run the fetch script:
   ```bash
   python scripts/fetch_data.py
   ```

**What it does:**
- Fetches monthly CPI variations from INE's public API (`api-calculadora.ine.cl`)
- Reconstructs the complete CPI index series from December 2009 (base = 100)
- Calculates monthly inflation rates
- Provides 192+ monthly observations
- **No API key or registration required**

**Advantages:**
- Official source (most authoritative)
- Actual monthly data (not interpolated)
- Free and requires no setup
- Always up-to-date with latest official figures

### Option 2: Manual Download from INE

1. Visit: https://www.ine.cl/estadisticas/economia/indices-de-precios
2. Download the monthly IPC (Índice de Precios al Consumidor) data
3. Save as `data/chile_inflation.csv` with the following format:

**Required CSV format:**
```csv
date,cpi
2010-01-01,95.23
2010-02-01,95.67
2010-03-01,96.12
2010-04-01,96.45
2010-05-01,96.89
```

**Format requirements:**
- **Header row:** Must include `date` and `cpi` columns
- **Date column:** YYYY-MM-DD format (use first day of each month: `-01`, `-02`, etc.)
- **CPI column:** Numeric values (decimal point, not comma)
- **File location:** Must be saved as `data/chile_inflation.csv`
- **Encoding:** UTF-8 (standard)

**Example with more data:**
```csv
date,cpi
2020-01-01,108.50
2020-02-01,108.75
2020-03-01,108.90
2020-04-01,108.65
2020-05-01,108.80
2020-06-01,109.20
2020-07-01,109.45
2020-08-01,109.70
2020-09-01,110.00
2020-10-01,110.35
2020-11-01,110.60
2020-12-01,111.00
```

4. The analysis script will automatically detect and use this file

**Template file:** A sample template is available at `data/chile_inflation_TEMPLATE.csv` that you can use as a reference for the correct format. Simply rename it to `chile_inflation.csv` and replace with your actual data.


### Option 3: Banco Central SIIP API

1. Visit: https://si3.bcentral.cl
2. Register for API access (free but requires registration)
3. Use their API to fetch monthly IPC data

## Recommended Workflow

1. **First choice:** Run `python scripts/fetch_data.py` - it will automatically use INE API (no setup needed)
2. **If INE API fails:** Manually download data from INE website following the format above
3. **Last resort:** Use Banco Central SIIP or World Bank (interpolated annual data)

## Data Quality Comparison

| Source | Data Type | Setup Required | Recommended |
|--------|-----------|----------------|-------------|
| **INE API** | Actual monthly (official) | None | ✅ **Yes** |
| **Manual INE Download** | Actual monthly (official) | Manual download + CSV formatting | ✅ Yes (if API fails) |
| Banco Central SIIP | Actual monthly | API registration | If other methods fail |
| World Bank | Annual (interpolated) | None | ❌ No (not accurate) |

## Notes

- The script prioritizes INE API as the primary source
- If `data/chile_inflation.csv` already exists, the analysis scripts will use it directly
- To refresh data, delete the existing file and run `python scripts/fetch_data.py` again
- A template file (`data/chile_inflation_TEMPLATE.csv`) is provided as a formatting reference

