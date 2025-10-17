"""
Holt-Winters Forecasting Model
Implements Holt-Winters Exponential Smoothing with fallback to weighted moving average.
"""

import pandas as pd
import numpy as np
import warnings
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tools.sm_exceptions import ConvergenceWarning

# Import configuration
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))
from utils.config import (
    FORECAST_HORIZON, SEASONAL_PERIODS, MIN_HISTORY_MONTHS,
    FALLBACK_WINDOW, TREND_TYPE, SEASONAL_TYPE, CONFIDENCE_LEVEL
)
from utils.error_metrics import calculate_confidence_intervals

warnings.filterwarnings('ignore', category=ConvergenceWarning)
warnings.filterwarnings('ignore', category=FutureWarning)


def weighted_moving_average(data, window=3, forecast_periods=6):
    """
    Fallback forecasting method using weighted moving average.
    
    Parameters:
    -----------
    data : pd.Series
        Historical time series data
    window : int
        Number of periods to use for moving average
    forecast_periods : int
        Number of periods to forecast
        
    Returns:
    --------
    tuple
        (forecast_values, std_error)
    """
    if len(data) < window:
        # If not enough data, use simple mean
        mean_value = data.mean()
        forecast = np.repeat(mean_value, forecast_periods)
        std_error = data.std()
        return forecast, std_error
    
    # Use last 'window' periods with decreasing weights
    recent_data = data.iloc[-window:]
    weights = np.arange(1, window + 1)
    weights = weights / weights.sum()
    
    # Weighted average
    weighted_avg = np.average(recent_data.values, weights=weights)
    
    # Forecast is constant at weighted average
    forecast = np.repeat(weighted_avg, forecast_periods)
    
    # Estimate standard error from historical volatility
    std_error = data.std()
    
    return forecast, std_error


def fit_holt_winters(data, trend=TREND_TYPE, seasonal=SEASONAL_TYPE, 
                     seasonal_periods=SEASONAL_PERIODS):
    """
    Fit Holt-Winters Exponential Smoothing model.
    
    Parameters:
    -----------
    data : pd.Series
        Historical time series data
    trend : str
        Type of trend component ('add', 'mul', or None)
    seasonal : str
        Type of seasonal component ('add', 'mul', or None)
    seasonal_periods : int
        Number of periods in a season
        
    Returns:
    --------
    fitted model or None if fitting fails
    """
    try:
        # Remove zeros and very small values that can cause issues
        data_clean = data.copy()
        
        # For multiplicative components, replace zeros with small values
        if seasonal == 'mul' or trend == 'mul':
            min_positive = data_clean[data_clean > 0].min() if (data_clean > 0).any() else 0.01
            data_clean = data_clean.replace(0, min_positive * 0.1)
        
        model = ExponentialSmoothing(
            data_clean,
            trend=trend,
            seasonal=seasonal,
            seasonal_periods=seasonal_periods
        )
        
        fitted_model = model.fit(optimized=True, remove_bias=True)
        
        return fitted_model
        
    except Exception as e:
        print(f"  ⚠ Holt-Winters fitting failed: {str(e)}")
        return None


def forecast_sku(data, sku_info, forecast_periods=FORECAST_HORIZON):
    """
    Generate forecast for a single SKU.
    
    Parameters:
    -----------
    data : pd.Series
        Historical time series data indexed by Month
    sku_info : dict
        Dictionary containing Product, Grade, Gauge, Width
    forecast_periods : int
        Number of periods to forecast ahead
        
    Returns:
    --------
    dict
        Forecast results including predictions, confidence intervals, and metadata
    """
    n_periods = len(data)
    
    # Determine forecasting method
    if n_periods >= MIN_HISTORY_MONTHS:
        method = 'holt_winters'
        
        # Try Holt-Winters
        model = fit_holt_winters(data)
        
        if model is not None:
            try:
                # Generate forecast
                forecast = model.forecast(forecast_periods)
                
                # Calculate confidence intervals using model's standard error
                # Use historical residuals to estimate standard error
                fitted_values = model.fittedvalues
                residuals = data - fitted_values
                std_error = np.std(residuals)
                
                # Confidence intervals
                lower_bound, upper_bound = calculate_confidence_intervals(
                    forecast, 
                    np.repeat(std_error, forecast_periods),
                    CONFIDENCE_LEVEL
                )
                
            except Exception as e:
                print(f"  ⚠ Forecast generation failed, using fallback: {str(e)}")
                method = 'weighted_ma'
                forecast, std_error = weighted_moving_average(
                    data, FALLBACK_WINDOW, forecast_periods
                )
                lower_bound, upper_bound = calculate_confidence_intervals(
                    forecast,
                    np.repeat(std_error, forecast_periods),
                    CONFIDENCE_LEVEL
                )
        else:
            # Fallback if model fitting failed
            method = 'weighted_ma'
            forecast, std_error = weighted_moving_average(
                data, FALLBACK_WINDOW, forecast_periods
            )
            lower_bound, upper_bound = calculate_confidence_intervals(
                forecast,
                np.repeat(std_error, forecast_periods),
                CONFIDENCE_LEVEL
            )
    else:
        # Not enough history - use fallback
        method = 'weighted_ma'
        forecast, std_error = weighted_moving_average(
            data, min(FALLBACK_WINDOW, n_periods), forecast_periods
        )
        lower_bound, upper_bound = calculate_confidence_intervals(
            forecast,
            np.repeat(std_error, forecast_periods),
            CONFIDENCE_LEVEL
        )
    
    # Create forecast dates
    last_date = data.index[-1]
    forecast_dates = pd.date_range(
        start=last_date + pd.DateOffset(months=1),
        periods=forecast_periods,
        freq='MS'
    )
    
    # Compile results
    result = {
        'sku_info': sku_info,
        'method': method,
        'n_history_months': n_periods,
        'forecast_dates': forecast_dates,
        'forecast_values': forecast,
        'lower_bound': lower_bound,
        'upper_bound': upper_bound,
        'historical_data': data
    }
    
    return result


def forecast_all_skus(monthly_data, progress_callback=None):
    """
    Generate forecasts for all SKUs in the dataset.
    
    Parameters:
    -----------
    monthly_data : pd.DataFrame
        Monthly aggregated data
    progress_callback : callable, optional
        Function to call with progress updates (receives current_sku, total_skus)
        
    Returns:
    --------
    list
        List of forecast result dictionaries
    """
    from utils.data_prep import get_all_skus, get_sku_time_series
    
    # Get all unique SKUs
    skus = get_all_skus(monthly_data)
    total_skus = len(skus)
    
    print(f"\n{'='*60}")
    print(f"GENERATING FORECASTS FOR {total_skus} SKUs")
    print(f"{'='*60}")
    
    forecast_results = []
    
    for idx, row in skus.iterrows():
        sku_info = row.to_dict()
        
        # Get time series for this SKU
        ts_data = get_sku_time_series(
            monthly_data,
            sku_info['Product'],
            sku_info['Grade'],
            sku_info['Gauge'],
            sku_info['Width']
        )
        
        # Generate forecast
        try:
            result = forecast_sku(ts_data, sku_info)
            forecast_results.append(result)
            
            if (idx + 1) % 10 == 0 or idx == 0:
                print(f"  Progress: {idx + 1}/{total_skus} SKUs processed ({(idx+1)/total_skus*100:.1f}%)")
            
        except Exception as e:
            print(f"  ✗ Failed to forecast SKU {sku_info}: {str(e)}")
            continue
        
        # Call progress callback if provided
        if progress_callback:
            progress_callback(idx + 1, total_skus)
    
    print(f"✓ Completed forecasts for {len(forecast_results)} SKUs")
    print(f"{'='*60}\n")
    
    return forecast_results


def create_forecast_dataframe(forecast_results):
    """
    Convert forecast results to a structured DataFrame.
    
    Parameters:
    -----------
    forecast_results : list
        List of forecast result dictionaries
        
    Returns:
    --------
    pd.DataFrame
        Structured forecast data with columns:
        [Product, Grade, Gauge, Width, Month, Forecast_Weight, 
         Lower_Bound, Upper_Bound, Method, N_History_Months]
    """
    rows = []
    
    for result in forecast_results:
        sku_info = result['sku_info']
        
        for i, date in enumerate(result['forecast_dates']):
            row = {
                'Product': sku_info['Product'],
                'Grade': sku_info['Grade'],
                'Gauge': sku_info['Gauge'],
                'Width': sku_info['Width'],
                'Month': date,
                'Forecast_Weight': result['forecast_values'][i],
                'Lower_Bound': result['lower_bound'][i],
                'Upper_Bound': result['upper_bound'][i],
                'Method': result['method'],
                'N_History_Months': result['n_history_months']
            }
            rows.append(row)
    
    df = pd.DataFrame(rows)
    
    # Add empty columns for user overrides
    df['Override_Weight'] = np.nan
    df['Override_Flag'] = False
    
    return df
