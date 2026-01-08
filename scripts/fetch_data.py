"""
Script to fetch Chilean inflation data (monthly CPI)
Supports multiple data sources for flexibility
"""

import pandas as pd
import requests
import os
from datetime import datetime, timedelta
import json
import re
from io import StringIO

# Configuration
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')


def calculate_inflation_rate(df):
    """
    Calculate monthly inflation rate from CPI data
    
    Args:
        df: DataFrame with 'date' and 'cpi' columns
    
    Returns:
        DataFrame with added 'inflation_rate' column (month-over-month %)
    """
    df = df.copy()
    df['inflation_rate'] = df['cpi'].pct_change() * 100
    df['inflation_rate_annualized'] = df['inflation_rate'] * 12
    return df


def save_data(df, filename='chile_inflation.csv'):
    """
    Save DataFrame to CSV file
    
    Args:
        df: DataFrame to save
        filename: Output filename
    """
    os.makedirs(DATA_DIR, exist_ok=True)
    filepath = os.path.join(DATA_DIR, filename)
    df.to_csv(filepath, index=False)
    print(f"Data saved to {filepath}")
    return filepath


def fetch_from_world_bank(start_year=2010):
    """
    Fetch Chilean CPI data from World Bank API (free, no key required)
    
    Args:
        start_year: Start year for data retrieval
    
    Returns:
        DataFrame with date and CPI values
    """
    print("Trying World Bank API...")
    
    # World Bank API endpoint for Chilean CPI
    # Indicator: FP.CPI.TOTL (Consumer Price Index, all items)
    url = "https://api.worldbank.org/v2/country/CHL/indicator/FP.CPI.TOTL"
    
    params = {
        'format': 'json',
        'date': f'{start_year}:{datetime.now().year}',
        'per_page': 10000
    }
    
    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
        
        if not data or len(data) < 2 or not data[1]:
            print("No data returned from World Bank API")
            return None
        
        # Extract data
        records = []
        for item in data[1]:
            if item.get('value') is not None:
                records.append({
                    'date': pd.to_datetime(f"{item['date']}-01-01"),  # World Bank gives annual data
                    'cpi': float(item['value'])
                })
        
        if not records:
            print("No valid data found in World Bank response")
            return None
        
        df = pd.DataFrame(records)
        df = df.sort_values('date')
        
        # World Bank provides annual data, so we need to interpolate to monthly
        # Create monthly date range
        start_date = df['date'].min()
        end_date = df['date'].max()
        monthly_dates = pd.date_range(start=start_date, end=end_date, freq='MS')
        
        # Reindex and interpolate
        df = df.set_index('date')
        df_monthly = df.reindex(monthly_dates)
        df_monthly['cpi'] = df_monthly['cpi'].interpolate(method='linear')
        df_monthly = df_monthly.reset_index()
        df_monthly = df_monthly.rename(columns={'index': 'date'})
        
        print(f"Successfully fetched {len(df_monthly)} monthly observations from World Bank (interpolated from annual data)")
        return df_monthly
        
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data from World Bank: {e}")
        return None
    except Exception as e:
        print(f"Error processing World Bank data: {e}")
        return None


def fetch_from_ine_api():
    """
    Fetch monthly CPI data from INE's public API (calculadoraipc.ine.cl)
    This uses the same API that the INE calculator uses
    
    Returns:
        DataFrame with date and CPI values
    """
    print("Trying INE API (api-calculadora.ine.cl)...")
    
    base_url = "https://api-calculadora.ine.cl/"
    
    try:
        # First, get available years
        years_url = base_url + "ServiciosCalculadoraAnio"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'Accept': 'application/json'
        }
        
        years_response = requests.get(years_url, headers=headers, timeout=15)
        if years_response.status_code != 200:
            print(f"Could not fetch years list: HTTP {years_response.status_code}")
            return None
        
        years_data = years_response.json()
        if not years_data:
            print("No years data returned")
            return None
        
        # Get the range of years (first and last)
        years = sorted([int(item['agno']) for item in years_data if 'agno' in item])
        if not years:
            print("No valid years found")
            return None
        
        start_year = max(2010, years[0])  # Start from 2010 or earliest available
        end_year = years[-1]
        
        print(f"Fetching monthly CPI data from {start_year} to {end_year}...")
        
        # Now fetch monthly data by iterating through years and months
        records = []
        
        for year in range(start_year, end_year + 1):
            # Get available months for this year
            months_url = base_url + f"ServiciosCalculadoraMeses?anio={year}"
            months_response = requests.get(months_url, headers=headers, timeout=15)
            
            if months_response.status_code == 200:
                try:
                    months_data = months_response.json()
                except:
                    months_data = None
        
        # The API only provides variations, not index values
        # We need to reconstruct the index from monthly variations
        # Base: December 2009 = 100 (as mentioned in the calculator)
        # We'll get variations month by month and reconstruct the series
        
        print("Reconstructing CPI index from monthly variations...")
        
        # Start with base value (December 2009 = 100)
        base_year = 2009
        base_month = 12
        base_cpi = 100.0
        
        # Build the series month by month
        cpi_values = {}
        current_cpi = base_cpi
        current_date = pd.to_datetime(f"{base_year}-{base_month:02d}-01")
        cpi_values[current_date] = current_cpi
        
        # Get all months from base to end year
        for year in range(base_year, end_year + 1):
            # Get available months for this year
            months_url = base_url + f"ServiciosCalculadoraMeses?anio={year}"
            months_response = requests.get(months_url, headers=headers, timeout=10)
            
            if months_response.status_code == 200:
                try:
                    months_data = months_response.json()
                    if months_data:
                        for month_item in months_data:
                            month = int(month_item['nmes'])
                            
                            # Skip if before base month in base year
                            if year == base_year and month <= base_month:
                                continue
                            
                            # Get variation from previous month
                            prev_year = year
                            prev_month = month - 1
                            
                            if prev_month == 0:
                                prev_month = 12
                                prev_year = year - 1
                            
                            # Get variation
                            var_url = base_url + f"ServiciosCalculadoraVariacion?mesInicio={prev_month}&AnioInicio={prev_year}&mesTermino={month}&AnioTermino={year}&valor_a_ajustar=0"
                            
                            try:
                                var_response = requests.get(var_url, headers=headers, timeout=10)
                                if var_response.status_code == 200:
                                    var_data = var_response.json()
                                    if var_data and len(var_data) > 0:
                                        var_str = var_data[0].get('variacion_ipc', '0 %')
                                        # Parse "0,6 %" format (Chilean decimal format uses comma)
                                        var_str = var_str.replace(' %', '').replace(',', '.')
                                        try:
                                            variation = float(var_str)
                                            
                                            # Calculate new CPI
                                            current_cpi = current_cpi * (1 + variation / 100)
                                            current_date = pd.to_datetime(f"{year}-{month:02d}-01")
                                            cpi_values[current_date] = current_cpi
                                        except:
                                            pass
                            except:
                                pass
                except:
                    pass
        
        if cpi_values:
            # Convert to DataFrame
            dates = sorted(cpi_values.keys())
            records = [{'date': date, 'cpi': cpi_values[date]} for date in dates]
            df = pd.DataFrame(records)
            df = df.sort_values('date').reset_index(drop=True)
            print(f"Successfully reconstructed {len(df)} monthly CPI observations from INE API variations")
            return df
        
        print("Could not reconstruct CPI index from variations")
        return None
        
    except requests.exceptions.RequestException as e:
        print(f"Error accessing INE API: {e}")
        return None
    except Exception as e:
        print(f"Error processing INE API data: {e}")
        import traceback
        traceback.print_exc()
        return None


def fetch_from_ine_chile():
    """
    Fetch monthly CPI data from INE (Instituto Nacional de Estadísticas) Chile
    INE publishes monthly CPI data which is the official source
    
    Returns:
        DataFrame with date and CPI values
    """
    print("Trying INE (Instituto Nacional de Estadísticas) Chile...")
    
    try:
        # Try multiple approaches to get monthly CPI data
        
        # Approach 1: Try Banco Central SIIP public data endpoint
        # The SIIP system has a public API that might work without authentication
        url = "https://si3.bcentral.cl/Siete/ES/Siete/Cuadro/GetData"
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Referer': 'https://si3.bcentral.cl/',
            'Origin': 'https://si3.bcentral.cl'
        }
        
        # Try different series codes for monthly CPI
        series_codes = [
            'F073.IPC.IND.MO.Z.Z.C.M',  # Monthly CPI Index
            'F073.IPC.VAR.MO.Z.Z.C.M',  # Monthly CPI Variation
        ]
        
        for series_code in series_codes:
            params = {
                'series': series_code,
                'dateFrom': '2010-01-01',
                'dateTo': datetime.now().strftime('%Y-%m-%d')
            }
            
            try:
                response = requests.get(url, params=params, headers=headers, timeout=20)
                
                if response.status_code == 200:
                    content = response.text
                    
                    # Try parsing as JSON
                    try:
                        data = json.loads(content)
                        
                        # Banco Central SIIP JSON structure
                        if isinstance(data, list) and len(data) > 0:
                            records = []
                            for item in data:
                                if isinstance(item, dict):
                                    # Try different possible structures
                                    if 'fecha' in item and 'valor' in item:
                                        date_str = item['fecha']
                                        value = item['valor']
                                    elif 'date' in item and 'value' in item:
                                        date_str = item['date']
                                        value = item['value']
                                    elif 'indexDateString' in item and 'value' in item:
                                        date_str = item['indexDateString']
                                        value = item['value']
                                    else:
                                        continue
                                    
                                    if value is not None:
                                        try:
                                            date = pd.to_datetime(date_str)
                                            cpi_value = float(value)
                                            records.append({
                                                'date': date,
                                                'cpi': cpi_value
                                            })
                                        except:
                                            continue
                            
                            if records:
                                df = pd.DataFrame(records)
                                df = df.sort_values('date').reset_index(drop=True)
                                df = df.drop_duplicates(subset=['date'], keep='last')
                                print(f"Successfully fetched {len(df)} monthly observations from Banco Central SIIP")
                                return df
                    except json.JSONDecodeError:
                        # Try CSV parsing
                        try:
                            df = pd.read_csv(StringIO(content))
                            if 'date' in df.columns or 'fecha' in df.columns:
                                date_col = 'date' if 'date' in df.columns else 'fecha'
                                value_col = [c for c in df.columns if c.lower() in ['value', 'valor', 'cpi', 'ipc']][0]
                                df = df.rename(columns={date_col: 'date', value_col: 'cpi'})
                                df['date'] = pd.to_datetime(df['date'])
                                df = df[['date', 'cpi']].dropna()
                                if len(df) > 0:
                                    print(f"Successfully fetched {len(df)} monthly observations from Banco Central SIIP (CSV)")
                                    return df
                        except:
                            pass
            except:
                continue
        
        # Approach 2: Try INE direct data portal (if they have public CSV)
        # INE website structure may have changed, but worth trying
        print("Could not access via API. Trying alternative methods...")
        
        # Provide instructions for manual download
        print("\n" + "=" * 60)
        print("To get REAL monthly CPI data, you have these options:")
        print("=" * 60)
        print("1. Manual download from INE:")
        print("   - Visit: https://www.ine.cl/estadisticas/economia/indices-de-precios")
        print("   - Download monthly IPC data")
        print("   - Save as CSV in data/ directory with columns: date, cpi")
        print("   - Format: date (YYYY-MM-DD), cpi (numeric index value)")
        print("\n2. Banco Central SIIP (requires API registration):")
        print("   - Visit: https://si3.bcentral.cl")
        print("   - Register for API access")
        print("=" * 60)
        
        return None
        
    except requests.exceptions.RequestException as e:
        print(f"Error accessing INE/Banco Central: {e}")
        return None
    except Exception as e:
        print(f"Error processing INE data: {e}")
        return None


def fetch_from_banco_central():
    """
    Alias for fetch_from_ine_chile - Banco Central aggregates INE data
    """
    return fetch_from_ine_chile()


def fetch_from_oecd():
    """
    Fetch Chilean CPI data from OECD API (free, no key required for basic access)
    
    Returns:
        DataFrame with date and CPI values
    """
    print("Trying OECD API...")
    
    # OECD API for CPI data
    # Chile country code: CHL
    # CPI indicator: CPALTT01 (Consumer Prices - All items)
    url = "https://stats.oecd.org/SDMX-JSON/data/PRICES/CHL.CPALTT01.M/all"
    
    params = {
        'contentType': 'json',
        'detail': 'full'
    }
    
    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
        
        # Parse OECD SDMX-JSON format
        # This is a simplified parser - may need adjustment based on actual response
        if 'dataSets' not in data or not data['dataSets']:
            print("No data found in OECD response")
            return None
        
        records = []
        dataset = data['dataSets'][0]
        
        # OECD SDMX format is complex, this is a simplified extraction
        # In practice, you'd need to properly parse the structure
        print("OECD API format requires specific parsing implementation")
        return None
        
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data from OECD: {e}")
        return None
    except Exception as e:
        print(f"Error processing OECD data: {e}")
        return None


def create_sample_data():
    """
    Create sample data structure for testing when API is not available
    This is a placeholder - replace with actual data source
    """
    print("Creating sample data structure...")
    print("Note: Replace this with actual data from your preferred source")
    
    # Create date range for last 5 years
    end_date = datetime.now()
    start_date = end_date - timedelta(days=5*365)
    
    dates = pd.date_range(start=start_date, end=end_date, freq='MS')  # Month start
    
    # Sample structure (replace with real data)
    df = pd.DataFrame({
        'date': dates,
        'cpi': None,  # To be filled with actual data
        'inflation_rate': None
    })
    
    return df


def main():
    """
    Main function to fetch and save inflation data
    Tries multiple sources in order of preference
    """
    print("Fetching Chilean inflation data...")
    print("=" * 50)
    
    df = None
    
    # Try sources in order of preference (prioritizing monthly data sources)
    # 1. INE API (actual monthly data from official source - calculadoraipc.ine.cl)
    df = fetch_from_ine_api()
    
    # 2. INE/Banco Central (alternative method)
    if df is None:
        print("\n" + "-" * 50)
        df = fetch_from_ine_chile()
    
    # 3. World Bank (free, no key needed, but annual data interpolated to monthly - not ideal)
    if df is None:
        print("\n" + "-" * 50)
        print("Warning: World Bank provides annual data only. Interpolating to monthly...")
        df = fetch_from_world_bank(start_year=2010)
    
    # 4. OECD (alternative source)
    if df is None:
        print("\n" + "-" * 50)
        df = fetch_from_oecd()
    
    # If all sources fail, provide guidance
    if df is None:
        print("\n" + "=" * 50)
        print("Could not fetch data from any automated source.")
        print("\nOptions to get real data:")
        print("1. Manual download from INE:")
        print("   - Visit: https://www.ine.cl/estadisticas/economia/indices-de-precios")
        print("   - Download monthly IPC data as CSV")
        print("   - Save to data/chile_inflation.csv with format:")
        print("     date,cpi")
        print("     2010-01-01,95.23")
        print("     2010-02-01,95.67")
        print("     ...")
        print("\n2. Banco Central: Visit https://si3.bcentral.cl and download CPI data manually")
        print("\n3. World Bank: Visit https://data.worldbank.org/indicator/FP.CPI.TOTL?locations=CL")
        print("   (Note: Only annual data available, will be interpolated)")
        print("\n4. Use sample data for testing: python scripts/create_sample_data.py")
        return None
    
    # Calculate inflation rates if we have CPI data
    if df is not None and 'cpi' in df.columns and df['cpi'].notna().any():
        df = calculate_inflation_rate(df)
    
    # Save data
    if df is not None:
        save_data(df)
        print("\n" + "=" * 50)
        print("Data summary:")
        print(df.describe())
        print(f"\nDate range: {df['date'].min()} to {df['date'].max()}")
        print(f"Total observations: {len(df)}")
    
    return df


if __name__ == "__main__":
    main()

