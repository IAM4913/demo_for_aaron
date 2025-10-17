"""
Data Preparation Module
Handles loading, cleaning, and aggregating sales data to monthly periods.
"""

import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path


def load_sales_data(file_path):
    """
    Load sales data from Excel file.
    
    Parameters:
    -----------
    file_path : str or Path
        Path to the Excel file containing sales history
        
    Returns:
    --------
    pd.DataFrame
        Raw sales data
    """
    try:
        df = pd.read_excel(file_path)
        print(f"✓ Loaded {len(df)} rows from {file_path}")
        return df
    except Exception as e:
        raise ValueError(f"Error loading file {file_path}: {str(e)}")


def clean_and_validate_data(df):
    """
    Clean and validate the sales data.
    
    Parameters:
    -----------
    df : pd.DataFrame
        Raw sales data
        
    Returns:
    --------
    pd.DataFrame
        Cleaned sales data
    """
    required_columns = ['Date', 'Product', 'Grade', 'Gauge', 'Width', 'Weight_Sold']
    
    # Check for required columns
    missing_cols = [col for col in required_columns if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")
    
    # Create a copy to avoid modifying the original
    df_clean = df.copy()
    
    # Convert Date to datetime
    df_clean['Date'] = pd.to_datetime(df_clean['Date'], errors='coerce')
    
    # Remove rows with invalid dates
    invalid_dates = df_clean['Date'].isna().sum()
    if invalid_dates > 0:
        print(f"⚠ Removed {invalid_dates} rows with invalid dates")
        df_clean = df_clean.dropna(subset=['Date'])
    
    # Convert Weight_Sold to numeric
    df_clean['Weight_Sold'] = pd.to_numeric(df_clean['Weight_Sold'], errors='coerce')
    
    # Remove rows with missing or negative weights
    invalid_weights = df_clean['Weight_Sold'].isna().sum()
    negative_weights = (df_clean['Weight_Sold'] < 0).sum()
    
    if invalid_weights > 0:
        print(f"⚠ Removed {invalid_weights} rows with invalid weights")
    if negative_weights > 0:
        print(f"⚠ Removed {negative_weights} rows with negative weights")
    
    df_clean = df_clean.dropna(subset=['Weight_Sold'])
    df_clean = df_clean[df_clean['Weight_Sold'] >= 0]
    
    # Clean string columns
    for col in ['Product', 'Grade', 'Gauge', 'Width']:
        df_clean[col] = df_clean[col].astype(str).str.strip()
    
    print(f"✓ Cleaned data: {len(df_clean)} valid rows")
    
    return df_clean


def aggregate_to_monthly(df):
    """
    Aggregate sales data to monthly periods.
    
    Parameters:
    -----------
    df : pd.DataFrame
        Cleaned sales data
        
    Returns:
    --------
    pd.DataFrame
        Monthly aggregated data with columns:
        [Product, Grade, Gauge, Width, Month, Weight_Sold]
    """
    # Create monthly period column
    df['Month'] = df['Date'].dt.to_period('M')
    
    # Group by SKU attributes and month
    groupby_cols = ['Product', 'Grade', 'Gauge', 'Width', 'Month']
    
    monthly_df = df.groupby(groupby_cols, as_index=False).agg({
        'Weight_Sold': 'sum'
    })
    
    # Convert Period to timestamp for easier handling
    monthly_df['Month'] = monthly_df['Month'].dt.to_timestamp()
    
    print(f"✓ Aggregated to {len(monthly_df)} monthly SKU records")
    
    return monthly_df


def fill_missing_months(df):
    """
    Fill in missing months with zero values for each SKU.
    
    Parameters:
    -----------
    df : pd.DataFrame
        Monthly aggregated data
        
    Returns:
    --------
    pd.DataFrame
        Data with all months filled in
    """
    # Get unique SKU combinations
    sku_cols = ['Product', 'Grade', 'Gauge', 'Width']
    
    # Get date range
    min_date = df['Month'].min()
    max_date = df['Month'].max()
    
    # Create complete date range
    all_months = pd.date_range(start=min_date, end=max_date, freq='MS')
    
    # Create complete dataframe with all SKU-month combinations
    skus = df[sku_cols].drop_duplicates()
    
    # Cross join SKUs with all months
    complete_df = skus.assign(key=1).merge(
        pd.DataFrame({'Month': all_months, 'key': 1}),
        on='key'
    ).drop('key', axis=1)
    
    # Merge with actual data
    result = complete_df.merge(
        df,
        on=sku_cols + ['Month'],
        how='left'
    )
    
    # Fill missing values with 0
    result['Weight_Sold'] = result['Weight_Sold'].fillna(0)
    
    print(f"✓ Filled missing months: {len(result)} total records")
    
    return result


def prepare_forecast_data(file_path, fill_gaps=True):
    """
    Complete data preparation pipeline.
    
    Parameters:
    -----------
    file_path : str or Path
        Path to the Excel file containing sales history
    fill_gaps : bool
        Whether to fill missing months with zeros
        
    Returns:
    --------
    pd.DataFrame
        Monthly aggregated data ready for forecasting
    """
    print("\n" + "="*60)
    print("DATA PREPARATION PIPELINE")
    print("="*60)
    
    # Load data
    df_raw = load_sales_data(file_path)
    
    # Clean and validate
    df_clean = clean_and_validate_data(df_raw)
    
    # Aggregate to monthly
    df_monthly = aggregate_to_monthly(df_clean)
    
    # Fill missing months if requested
    if fill_gaps:
        df_monthly = fill_missing_months(df_monthly)
    
    # Sort by SKU and date
    df_monthly = df_monthly.sort_values(
        ['Product', 'Grade', 'Gauge', 'Width', 'Month']
    ).reset_index(drop=True)
    
    print("\n" + "="*60)
    print(f"✓ Data preparation complete!")
    print(f"  Date range: {df_monthly['Month'].min().strftime('%Y-%m')} to {df_monthly['Month'].max().strftime('%Y-%m')}")
    print(f"  Unique SKUs: {df_monthly.groupby(['Product', 'Grade', 'Gauge', 'Width']).ngroups}")
    print(f"  Total records: {len(df_monthly)}")
    print("="*60 + "\n")
    
    return df_monthly


def get_sku_time_series(df, product, grade, gauge, width):
    """
    Extract time series for a specific SKU.
    
    Parameters:
    -----------
    df : pd.DataFrame
        Monthly aggregated data
    product, grade, gauge, width : str
        SKU attributes
        
    Returns:
    --------
    pd.Series
        Time series indexed by Month
    """
    mask = (
        (df['Product'] == product) &
        (df['Grade'] == grade) &
        (df['Gauge'] == gauge) &
        (df['Width'] == width)
    )
    
    sku_data = df[mask].set_index('Month')['Weight_Sold']
    
    return sku_data


def get_all_skus(df):
    """
    Get list of all unique SKUs.
    
    Parameters:
    -----------
    df : pd.DataFrame
        Monthly aggregated data
        
    Returns:
    --------
    pd.DataFrame
        DataFrame with unique SKU combinations
    """
    sku_cols = ['Product', 'Grade', 'Gauge', 'Width']
    return df[sku_cols].drop_duplicates().reset_index(drop=True)
