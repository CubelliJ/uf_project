"""
Basic analysis script for Chilean inflation data
Analyzes trends and seasonality
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os
from statsmodels.tsa.seasonal import seasonal_decompose
from statsmodels.tsa.stattools import adfuller

# Configuration
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')
DATA_FILE = os.path.join(DATA_DIR, 'chile_inflation.csv')

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 6)


def load_data():
    """
    Load inflation data from CSV file
    
    Returns:
        DataFrame with inflation data
    """
    if not os.path.exists(DATA_FILE):
        print(f"Error: Data file not found at {DATA_FILE}")
        print("Please run scripts/fetch_data.py first to download data")
        return None
    
    df = pd.read_csv(DATA_FILE)
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date').reset_index(drop=True)
    
    print(f"Loaded {len(df)} observations")
    print(f"Date range: {df['date'].min()} to {df['date'].max()}")
    
    return df


def analyze_trends(df):
    """
    Analyze trends in inflation data
    
    Args:
        df: DataFrame with 'date' and 'inflation_rate' columns
    """
    print("\n" + "=" * 50)
    print("TREND ANALYSIS")
    print("=" * 50)
    
    if 'inflation_rate' not in df.columns or df['inflation_rate'].isna().all():
        print("Warning: No inflation rate data available for trend analysis")
        return
    
    # Basic statistics
    print(f"\nBasic Statistics:")
    print(f"Mean monthly inflation: {df['inflation_rate'].mean():.3f}%")
    print(f"Median monthly inflation: {df['inflation_rate'].median():.3f}%")
    print(f"Std deviation: {df['inflation_rate'].std():.3f}%")
    print(f"Min: {df['inflation_rate'].min():.3f}%")
    print(f"Max: {df['inflation_rate'].max():.3f}%")
    
    # Linear trend
    df['month_index'] = range(len(df))
    trend_coef = np.polyfit(df['month_index'], df['inflation_rate'].fillna(0), 1)
    print(f"\nLinear Trend:")
    print(f"Slope: {trend_coef[0]:.6f}% per month")
    print(f"Annualized trend: {trend_coef[0] * 12:.3f}% per year")
    
    # Recent vs historical
    if len(df) > 24:  # At least 2 years
        recent = df.tail(12)['inflation_rate'].mean()
        historical = df.head(len(df) - 12)['inflation_rate'].mean()
        print(f"\nRecent (last 12 months) average: {recent:.3f}%")
        print(f"Historical average: {historical:.3f}%")
        print(f"Difference: {recent - historical:.3f}%")
    
    return trend_coef


def analyze_seasonality(df):
    """
    Analyze seasonality in inflation data
    
    Args:
        df: DataFrame with 'date' and 'inflation_rate' columns
    """
    print("\n" + "=" * 50)
    print("SEASONALITY ANALYSIS")
    print("=" * 50)
    
    if 'inflation_rate' not in df.columns or df['inflation_rate'].isna().all():
        print("Warning: No inflation rate data available for seasonality analysis")
        return
    
    # Extract month and year
    df['month'] = df['date'].dt.month
    df['year'] = df['date'].dt.year
    
    # Monthly averages (de-meaned - showing deviation from overall mean)
    monthly_avg = df.groupby('month')['inflation_rate'].mean()
    overall_mean = df['inflation_rate'].mean()
    monthly_deviation = monthly_avg - overall_mean
    
    print("\nMonthly inflation deviation from overall mean:")
    print(f"(Overall mean: {overall_mean:.3f}%)")
    month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 
                   'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    for month, dev in monthly_deviation.items():
        print(f"{month_names[month-1]}: {dev:+.3f}% (deviation from mean)")
    
    # Check for significant seasonality using decomposition
    if len(df) >= 24:  # Need at least 2 years for seasonality
        try:
            # Prepare data for decomposition
            df_ts = df.set_index('date')['inflation_rate'].dropna()
            if len(df_ts) >= 24:
                decomposition = seasonal_decompose(
                    df_ts, 
                    model='additive', 
                    period=12,  # Monthly data, yearly seasonality
                    extrapolate_trend='freq'
                )
                
                seasonal_std = decomposition.seasonal.std()
                print(f"\nSeasonal component std deviation: {seasonal_std:.4f}")
                if seasonal_std > 0.1:
                    print("Significant seasonality detected")
                else:
                    print("Weak or no seasonality detected")
        except Exception as e:
            print(f"Could not perform decomposition: {e}")
    
    return monthly_deviation


def analyze_monthly_deviation_distribution(df):
    """
    Analyze the distribution of deviations from mean for each month
    
    Args:
        df: DataFrame with 'date' and 'inflation_rate' columns
    """
    print("\n" + "=" * 50)
    print("MONTHLY DEVIATION DISTRIBUTION ANALYSIS")
    print("=" * 50)
    
    if 'inflation_rate' not in df.columns or df['inflation_rate'].isna().all():
        print("Warning: No inflation rate data available")
        return None
    
    # Calculate overall mean
    overall_mean = df['inflation_rate'].mean()
    print(f"\nOverall mean inflation rate: {overall_mean:.3f}%")
    
    # Extract month
    df['month'] = df['date'].dt.month
    
    # Calculate deviation from overall mean for each observation
    df['deviation_from_mean'] = df['inflation_rate'] - overall_mean
    
    # Group by month and get statistics
    monthly_stats = df.groupby('month')['deviation_from_mean'].agg([
        'count', 'mean', 'std', 'min', 'max', 
        lambda x: x.quantile(0.25), lambda x: x.quantile(0.75)
    ]).rename(columns={
        '<lambda_0>': 'q25',
        '<lambda_1>': 'q75'
    })
    
    month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 
                   'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    
    print("\nDistribution statistics by month (deviation from overall mean):")
    print("-" * 80)
    print(f"{'Month':<8} {'Count':<8} {'Mean':<10} {'Std':<10} {'Min':<10} {'Q25':<10} {'Q75':<10} {'Max':<10}")
    print("-" * 80)
    
    for month in range(1, 13):
        if month in monthly_stats.index:
            stats = monthly_stats.loc[month]
            print(f"{month_names[month-1]:<8} {int(stats['count']):<8} "
                  f"{stats['mean']:>9.3f} {stats['std']:>9.3f} "
                  f"{stats['min']:>9.3f} {stats['q25']:>9.3f} "
                  f"{stats['q75']:>9.3f} {stats['max']:>9.3f}")
    
    return df, monthly_stats


def plot_analysis(df):
    """
    Create visualization plots
    
    Args:
        df: DataFrame with inflation data
    """
    if 'inflation_rate' not in df.columns or df['inflation_rate'].isna().all():
        print("Warning: No data to plot")
        return
    
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    
    # Plot 1: Time series
    ax1 = axes[0, 0]
    ax1.plot(df['date'], df['inflation_rate'], linewidth=1.5, color='steelblue')
    ax1.axhline(y=0, color='red', linestyle='--', alpha=0.5)
    ax1.set_title('Monthly Inflation Rate Over Time', fontsize=12, fontweight='bold')
    ax1.set_xlabel('Date')
    ax1.set_ylabel('Inflation Rate (%)')
    ax1.grid(True, alpha=0.3)
    
    # Plot 2: Distribution
    ax2 = axes[0, 1]
    ax2.hist(df['inflation_rate'].dropna(), bins=30, color='steelblue', alpha=0.7, edgecolor='black')
    ax2.axvline(df['inflation_rate'].mean(), color='red', linestyle='--', 
                label=f'Mean: {df["inflation_rate"].mean():.3f}%')
    ax2.set_title('Distribution of Inflation Rates', fontsize=12, fontweight='bold')
    ax2.set_xlabel('Inflation Rate (%)')
    ax2.set_ylabel('Frequency')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # Plot 3: Monthly seasonality (de-meaned)
    ax3 = axes[1, 0]
    df['month'] = df['date'].dt.month
    monthly_avg = df.groupby('month')['inflation_rate'].mean()
    overall_mean = df['inflation_rate'].mean()
    monthly_deviation = monthly_avg - overall_mean
    month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 
                   'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    
    # Use different colors for positive and negative deviations
    colors = ['steelblue' if x >= 0 else 'coral' for x in monthly_deviation.values]
    ax3.bar(range(1, 13), monthly_deviation.values, color=colors, alpha=0.7, edgecolor='black')
    ax3.axhline(y=0, color='black', linestyle='-', linewidth=0.8)
    ax3.set_xticks(range(1, 13))
    ax3.set_xticklabels(month_names, rotation=45)
    ax3.set_title('Monthly Inflation Deviation from Mean (Seasonality)', fontsize=12, fontweight='bold')
    ax3.set_xlabel('Month')
    ax3.set_ylabel('Deviation from Mean (%)')
    ax3.grid(True, alpha=0.3, axis='y')
    
    # Plot 4: Rolling average
    ax4 = axes[1, 1]
    df_sorted = df.sort_values('date')
    df_sorted['rolling_12m'] = df_sorted['inflation_rate'].rolling(window=12, min_periods=1).mean()
    ax4.plot(df_sorted['date'], df_sorted['inflation_rate'], 
             alpha=0.3, color='lightblue', label='Monthly')
    ax4.plot(df_sorted['date'], df_sorted['rolling_12m'], 
             linewidth=2, color='darkblue', label='12-month rolling average')
    ax4.set_title('Inflation Rate with 12-Month Rolling Average', fontsize=12, fontweight='bold')
    ax4.set_xlabel('Date')
    ax4.set_ylabel('Inflation Rate (%)')
    ax4.legend()
    ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    # Save plot
    output_path = os.path.join(DATA_DIR, 'inflation_analysis.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"\nPlots saved to {output_path}")
    
    plt.show()


def simple_forecast(df, months_ahead=12):
    """
    Simple forecast using last 12 months average + seasonality
    
    Args:
        df: DataFrame with inflation data
        months_ahead: Number of months to forecast
    
    Returns:
        DataFrame with forecasted dates and inflation rates
    """
    print("\n" + "=" * 50)
    print("SIMPLE FORECAST")
    print("=" * 50)
    
    if 'inflation_rate' not in df.columns or df['inflation_rate'].isna().all():
        print("Warning: No inflation rate data available for forecasting")
        return None
    
    # Get last 12 months average
    df_sorted = df.sort_values('date')
    last_12_months = df_sorted.tail(12)['inflation_rate'].dropna()
    
    if len(last_12_months) < 12:
        print(f"Warning: Only {len(last_12_months)} months of recent data available")
    
    recent_average = last_12_months.mean()
    print(f"\nLast 12 months average inflation: {recent_average:.3f}%")
    
    # Get seasonality deviations
    df_sorted['month'] = df_sorted['date'].dt.month
    monthly_avg = df_sorted.groupby('month')['inflation_rate'].mean()
    overall_mean = df_sorted['inflation_rate'].mean()
    monthly_deviation = monthly_avg - overall_mean
    
    print(f"Overall historical mean: {overall_mean:.3f}%")
    
    # Generate forecast dates
    last_date = df_sorted['date'].max()
    forecast_dates = pd.date_range(
        start=last_date + pd.DateOffset(months=1),
        periods=months_ahead,
        freq='MS'
    )
    
    # Create forecast: recent average + seasonality deviation
    forecasts = []
    for date in forecast_dates:
        month = date.month
        seasonality_adj = monthly_deviation[month]
        forecast_value = recent_average + seasonality_adj
        
        forecasts.append({
            'date': date,
            'forecast_inflation_rate': forecast_value,
            'base_average': recent_average,
            'seasonality_adjustment': seasonality_adj
        })
    
    forecast_df = pd.DataFrame(forecasts)
    
    print(f"\nForecast for next {months_ahead} months:")
    month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 
                   'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    for _, row in forecast_df.iterrows():
        month_name = month_names[row['date'].month - 1]
        print(f"{month_name} {row['date'].year}: {row['forecast_inflation_rate']:.3f}% "
              f"(base: {row['base_average']:.3f}% + seasonality: {row['seasonality_adjustment']:+.3f}%)")
    
    return forecast_df


def plot_with_forecast(df, forecast_df, df_with_dev=None):
    """
    Create visualization with forecast
    
    Args:
        df: Historical data DataFrame
        forecast_df: Forecast DataFrame
        df_with_dev: DataFrame with deviation_from_mean column (optional)
    """
    if forecast_df is None or len(forecast_df) == 0:
        plot_analysis(df)
        return
    
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    
    df_sorted = df.sort_values('date')
    
    # Plot 1: Time series with forecast
    ax1 = axes[0, 0]
    ax1.plot(df_sorted['date'], df_sorted['inflation_rate'], 
             linewidth=1.5, color='steelblue', label='Historical')
    ax1.plot(forecast_df['date'], forecast_df['forecast_inflation_rate'], 
             linewidth=2, color='red', linestyle='--', label='Forecast')
    ax1.axvline(x=df_sorted['date'].max(), color='gray', linestyle=':', alpha=0.5, label='Forecast start')
    ax1.axhline(y=0, color='black', linestyle='-', alpha=0.3)
    ax1.set_title('Inflation Rate: Historical + Forecast', fontsize=12, fontweight='bold')
    ax1.set_xlabel('Date')
    ax1.set_ylabel('Inflation Rate (%)')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # Plot 2: Distribution
    ax2 = axes[0, 1]
    ax2.hist(df_sorted['inflation_rate'].dropna(), bins=30, color='steelblue', alpha=0.7, edgecolor='black')
    ax2.axvline(df_sorted['inflation_rate'].mean(), color='red', linestyle='--', 
                label=f'Mean: {df_sorted["inflation_rate"].mean():.3f}%')
    ax2.set_title('Distribution of Inflation Rates', fontsize=12, fontweight='bold')
    ax2.set_xlabel('Inflation Rate (%)')
    ax2.set_ylabel('Frequency')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # Plot 3: Monthly seasonality (de-meaned)
    ax3 = axes[1, 0]
    df_sorted['month'] = df_sorted['date'].dt.month
    monthly_avg = df_sorted.groupby('month')['inflation_rate'].mean()
    overall_mean = df_sorted['inflation_rate'].mean()
    monthly_deviation = monthly_avg - overall_mean
    month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 
                   'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    
    colors = ['steelblue' if x >= 0 else 'coral' for x in monthly_deviation.values]
    ax3.bar(range(1, 13), monthly_deviation.values, color=colors, alpha=0.7, edgecolor='black')
    ax3.axhline(y=0, color='black', linestyle='-', linewidth=0.8)
    ax3.set_xticks(range(1, 13))
    ax3.set_xticklabels(month_names, rotation=45)
    ax3.set_title('Monthly Inflation Deviation from Mean (Seasonality)', fontsize=12, fontweight='bold')
    ax3.set_xlabel('Month')
    ax3.set_ylabel('Deviation from Mean (%)')
    ax3.grid(True, alpha=0.3, axis='y')
    
    # Plot 4: Monthly deviation distribution (box plot)
    ax4 = axes[1, 1]
    if df_with_dev is not None and 'deviation_from_mean' in df_with_dev.columns:
        # Prepare data for box plot
        month_data = []
        month_labels = []
        month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 
                       'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
        
        for month in range(1, 13):
            month_deviations = df_with_dev[df_with_dev['month'] == month]['deviation_from_mean'].dropna()
            if len(month_deviations) > 0:
                month_data.append(month_deviations.values)
                month_labels.append(month_names[month-1])
        
        if month_data:
            bp = ax4.boxplot(month_data, labels=month_labels, patch_artist=True)
            for patch in bp['boxes']:
                patch.set_facecolor('steelblue')
                patch.set_alpha(0.7)
            ax4.axhline(y=0, color='black', linestyle='-', linewidth=0.8)
            ax4.set_title('Distribution of Monthly Deviations from Mean', fontsize=12, fontweight='bold')
            ax4.set_xlabel('Month')
            ax4.set_ylabel('Deviation from Mean (%)')
            ax4.grid(True, alpha=0.3, axis='y')
            ax4.tick_params(axis='x', rotation=45)
        else:
            # Fallback to forecast if no deviation data
            recent_average = df_sorted.tail(12)['inflation_rate'].mean()
            ax4.plot(forecast_df['date'], forecast_df['forecast_inflation_rate'], 
                     marker='o', linewidth=2, markersize=6, color='red', label='Forecast')
            ax4.axhline(y=recent_average, color='blue', linestyle='--', alpha=0.5, 
                        label=f'Base average: {recent_average:.3f}%')
            ax4.set_title('12-Month Forecast', fontsize=12, fontweight='bold')
            ax4.set_xlabel('Date')
            ax4.set_ylabel('Forecasted Inflation Rate (%)')
            ax4.legend()
            ax4.grid(True, alpha=0.3)
            ax4.tick_params(axis='x', rotation=45)
    else:
        # Fallback to forecast
        recent_average = df_sorted.tail(12)['inflation_rate'].mean()
        ax4.plot(forecast_df['date'], forecast_df['forecast_inflation_rate'], 
                 marker='o', linewidth=2, markersize=6, color='red', label='Forecast')
        ax4.axhline(y=recent_average, color='blue', linestyle='--', alpha=0.5, 
                    label=f'Base average: {recent_average:.3f}%')
        ax4.set_title('12-Month Forecast', fontsize=12, fontweight='bold')
        ax4.set_xlabel('Date')
        ax4.set_ylabel('Forecasted Inflation Rate (%)')
        ax4.legend()
        ax4.grid(True, alpha=0.3)
        ax4.tick_params(axis='x', rotation=45)
    
    plt.tight_layout()
    
    # Save plot
    output_path = os.path.join(DATA_DIR, 'inflation_analysis.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"\nPlots saved to {output_path}")
    
    plt.show()


def main():
    """
    Main analysis function
    """
    print("Chilean Inflation Analysis")
    print("=" * 50)
    
    # Load data
    df = load_data()
    if df is None:
        return
    
    # Perform analyses
    analyze_trends(df)
    monthly_deviation = analyze_seasonality(df)
    
    # Analyze monthly deviation distribution
    df_with_dev, monthly_stats = analyze_monthly_deviation_distribution(df)
    
    # Create forecast
    forecast_df = simple_forecast(df, months_ahead=12)
    
    # Create visualizations
    print("\n" + "=" * 50)
    print("GENERATING VISUALIZATIONS")
    print("=" * 50)
    
    if forecast_df is not None:
        plot_with_forecast(df, forecast_df)
    else:
        plot_analysis(df)
    
    print("\nAnalysis complete!")


if __name__ == "__main__":
    main()

