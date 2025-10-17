"""
Error Metrics Module
Computes forecast accuracy metrics including MAPE, MAE, RMSE.
"""

import numpy as np
import pandas as pd


def mean_absolute_percentage_error(y_true, y_pred):
    """
    Calculate Mean Absolute Percentage Error (MAPE).
    
    Parameters:
    -----------
    y_true : array-like
        Actual values
    y_pred : array-like
        Predicted values
        
    Returns:
    --------
    float
        MAPE as a percentage
    """
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    
    # Avoid division by zero - only consider non-zero actuals
    mask = y_true != 0
    
    if mask.sum() == 0:
        return np.nan
    
    mape = np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100
    
    return mape


def mean_absolute_error(y_true, y_pred):
    """
    Calculate Mean Absolute Error (MAE).
    
    Parameters:
    -----------
    y_true : array-like
        Actual values
    y_pred : array-like
        Predicted values
        
    Returns:
    --------
    float
        MAE
    """
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    
    return np.mean(np.abs(y_true - y_pred))


def root_mean_squared_error(y_true, y_pred):
    """
    Calculate Root Mean Squared Error (RMSE).
    
    Parameters:
    -----------
    y_true : array-like
        Actual values
    y_pred : array-like
        Predicted values
        
    Returns:
    --------
    float
        RMSE
    """
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    
    return np.sqrt(np.mean((y_true - y_pred) ** 2))


def compute_forecast_accuracy(historical_data, forecast_data, n_test_periods=6):
    """
    Compute forecast accuracy by comparing predictions on the last n periods.
    
    Parameters:
    -----------
    historical_data : pd.Series
        Full historical time series
    forecast_data : pd.Series
        Forecasted values
    n_test_periods : int
        Number of periods to use for testing (default: 6 months)
        
    Returns:
    --------
    dict
        Dictionary containing MAPE, MAE, and RMSE
    """
    if len(historical_data) < n_test_periods:
        return {
            'MAPE': np.nan,
            'MAE': np.nan,
            'RMSE': np.nan,
            'n_periods': 0
        }
    
    # Use last n_test_periods for validation
    y_true = historical_data.iloc[-n_test_periods:].values
    y_pred = forecast_data.iloc[:n_test_periods].values if len(forecast_data) >= n_test_periods else forecast_data.values
    
    # Ensure same length
    min_len = min(len(y_true), len(y_pred))
    y_true = y_true[:min_len]
    y_pred = y_pred[:min_len]
    
    metrics = {
        'MAPE': mean_absolute_percentage_error(y_true, y_pred),
        'MAE': mean_absolute_error(y_true, y_pred),
        'RMSE': root_mean_squared_error(y_true, y_pred),
        'n_periods': min_len
    }
    
    return metrics


def flag_high_error_skus(forecast_results_df, mape_threshold=10.0):
    """
    Flag SKUs with MAPE above threshold for manual review.
    
    Parameters:
    -----------
    forecast_results_df : pd.DataFrame
        DataFrame with forecast results including MAPE column
    mape_threshold : float
        MAPE threshold percentage (default: 10%)
        
    Returns:
    --------
    pd.DataFrame
        DataFrame with 'High_Error_Flag' column added
    """
    df = forecast_results_df.copy()
    
    df['High_Error_Flag'] = df['MAPE'] > mape_threshold
    
    n_flagged = df['High_Error_Flag'].sum()
    total = len(df)
    
    if n_flagged > 0:
        print(f"⚠ Flagged {n_flagged} out of {total} SKUs ({n_flagged/total*100:.1f}%) with MAPE > {mape_threshold}%")
    
    return df


def calculate_confidence_intervals(forecast, std_errors, confidence_level=0.95):
    """
    Calculate confidence intervals for forecasts.
    
    Parameters:
    -----------
    forecast : array-like
        Point forecasts
    std_errors : array-like
        Standard errors of forecasts
    confidence_level : float
        Confidence level (default: 0.95 for 95% CI)
        
    Returns:
    --------
    tuple
        (lower_bound, upper_bound) arrays
    """
    from scipy import stats
    
    # Calculate z-score for confidence level
    z_score = stats.norm.ppf((1 + confidence_level) / 2)
    
    forecast = np.array(forecast)
    std_errors = np.array(std_errors)
    
    lower_bound = forecast - z_score * std_errors
    upper_bound = forecast + z_score * std_errors
    
    # Ensure non-negative bounds for weight forecasts
    lower_bound = np.maximum(lower_bound, 0)
    
    return lower_bound, upper_bound


def summarize_forecast_accuracy(forecast_results_df):
    """
    Generate summary statistics for forecast accuracy.
    
    Parameters:
    -----------
    forecast_results_df : pd.DataFrame
        DataFrame with forecast results
        
    Returns:
    --------
    dict
        Summary statistics
    """
    summary = {
        'total_skus': forecast_results_df['Product'].nunique() if 'Product' in forecast_results_df.columns else len(forecast_results_df),
        'avg_mape': forecast_results_df['MAPE'].mean(),
        'median_mape': forecast_results_df['MAPE'].median(),
        'min_mape': forecast_results_df['MAPE'].min(),
        'max_mape': forecast_results_df['MAPE'].max(),
        'skus_with_good_accuracy': (forecast_results_df['MAPE'] <= 10.0).sum() if 'MAPE' in forecast_results_df.columns else 0,
        'skus_with_moderate_accuracy': ((forecast_results_df['MAPE'] > 10.0) & (forecast_results_df['MAPE'] <= 20.0)).sum() if 'MAPE' in forecast_results_df.columns else 0,
        'skus_with_poor_accuracy': (forecast_results_df['MAPE'] > 20.0).sum() if 'MAPE' in forecast_results_df.columns else 0,
    }
    
    return summary


def print_accuracy_summary(summary):
    """
    Print formatted accuracy summary.
    
    Parameters:
    -----------
    summary : dict
        Summary statistics from summarize_forecast_accuracy
    """
    print("\n" + "="*60)
    print("FORECAST ACCURACY SUMMARY")
    print("="*60)
    print(f"Total SKUs: {summary['total_skus']}")
    print(f"\nMAPE Statistics:")
    print(f"  Average:  {summary['avg_mape']:.2f}%")
    print(f"  Median:   {summary['median_mape']:.2f}%")
    print(f"  Range:    {summary['min_mape']:.2f}% - {summary['max_mape']:.2f}%")
    print(f"\nAccuracy Distribution:")
    print(f"  Good (≤10%):       {summary['skus_with_good_accuracy']} SKUs")
    print(f"  Moderate (10-20%): {summary['skus_with_moderate_accuracy']} SKUs")
    print(f"  Poor (>20%):       {summary['skus_with_poor_accuracy']} SKUs")
    print("="*60 + "\n")
