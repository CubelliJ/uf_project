"""
Create sample Chilean inflation data for testing
This generates realistic sample data based on historical patterns
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')

def create_sample_inflation_data():
    """
    Create sample inflation data for testing
    Based on typical Chilean inflation patterns
    """
    # Create date range for last 5 years
    end_date = datetime.now()
    start_date = end_date - timedelta(days=5*365)
    
    # Generate monthly dates
    dates = pd.date_range(start=start_date, end=end_date, freq='MS')
    
    # Base CPI value (starting point)
    base_cpi = 100.0
    
    # Generate realistic inflation data
    # Typical monthly inflation in Chile: 0.1% to 0.5% per month
    # With some seasonality (higher in certain months)
    np.random.seed(42)  # For reproducibility
    
    inflation_rates = []
    cpi_values = [base_cpi]
    
    # Seasonal factors (slight variations by month)
    seasonal_factors = {
        1: 1.0,   # January
        2: 1.0,   # February
        3: 1.1,   # March (slightly higher)
        4: 1.0,   # April
        5: 0.9,   # May
        6: 0.9,   # June
        7: 1.0,   # July
        8: 1.0,   # August
        9: 1.1,   # September
        10: 1.0,  # October
        11: 1.0,  # November
        12: 1.1   # December
    }
    
    for i, date in enumerate(dates[1:], 1):
        month = date.month
        seasonal = seasonal_factors[month]
        
        # Base inflation rate with trend (slight decrease over time)
        trend = 1 - (i / len(dates)) * 0.1  # Slight downward trend
        base_rate = 0.3 * trend  # Base monthly inflation
        
        # Add seasonality and random variation
        monthly_rate = base_rate * seasonal + np.random.normal(0, 0.1)
        monthly_rate = max(0.05, min(0.8, monthly_rate))  # Clamp between 0.05% and 0.8%
        
        inflation_rates.append(monthly_rate)
        
        # Calculate CPI
        new_cpi = cpi_values[-1] * (1 + monthly_rate / 100)
        cpi_values.append(new_cpi)
    
    # First month has no inflation rate (needed for calculation)
    inflation_rates.insert(0, np.nan)
    
    # Create DataFrame
    df = pd.DataFrame({
        'date': dates,
        'cpi': cpi_values,
        'inflation_rate': inflation_rates
    })
    
    # Calculate annualized rate
    df['inflation_rate_annualized'] = df['inflation_rate'] * 12
    
    return df

def main():
    """Create and save sample data"""
    print("Creating sample Chilean inflation data...")
    df = create_sample_inflation_data()
    
    os.makedirs(DATA_DIR, exist_ok=True)
    filepath = os.path.join(DATA_DIR, 'chile_inflation.csv')
    df.to_csv(filepath, index=False)
    
    print(f"Sample data created: {len(df)} observations")
    print(f"Date range: {df['date'].min()} to {df['date'].max()}")
    print(f"Average monthly inflation: {df['inflation_rate'].mean():.3f}%")
    print(f"Data saved to: {filepath}")
    
    return df

if __name__ == "__main__":
    main()

