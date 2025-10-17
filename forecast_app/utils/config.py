"""
Configuration Module
Application settings and parameters.
"""

# Forecast parameters
FORECAST_HORIZON = 6  # Number of months to forecast ahead
SEASONAL_PERIODS = 12  # Monthly seasonality (12 months)
MIN_HISTORY_MONTHS = 12  # Minimum months of history required for Holt-Winters
FALLBACK_WINDOW = 3  # Window for weighted moving average fallback

# Model parameters
TREND_TYPE = 'add'  # Trend component: 'add' (additive) or 'mul' (multiplicative)
SEASONAL_TYPE = 'add'  # Seasonal component: 'add' or 'mul'
CONFIDENCE_LEVEL = 0.95  # Confidence level for prediction intervals

# Error thresholds
MAPE_THRESHOLD = 10.0  # MAPE threshold for flagging SKUs (percentage)
MAPE_WARNING = 20.0  # Higher threshold for severe warnings

# Data paths
DATA_FOLDER = 'data'
OUTPUT_FOLDER = 'output'
DEFAULT_INPUT_FILE = '46c7d350-d491-4cb5-a72d-b67368656fa5.xlsx'

# Application settings
APP_TITLE = "Coil Purchasing Forecast Tool"
APP_SUBTITLE = "Phase 1: Demand Forecasting with Holt-Winters"
PAGE_ICON = "📊"

# Visualization settings
CHART_HEIGHT = 400
CHART_COLORS = {
    'historical': '#2E86AB',
    'forecast': '#A23B72',
    'lower_bound': '#F18F01',
    'upper_bound': '#F18F01',
    'override': '#06A77D'
}

# Export settings
EXPORT_FILENAME = 'forecasts.csv'
EXPORT_DATE_FORMAT = '%Y-%m-%d'

# Display settings
DECIMAL_PLACES = 2
WEIGHT_UNIT = 'lbs'  # or 'kg'

# Feature flags
ENABLE_OVERRIDES = True  # Allow manual forecast overrides
ENABLE_EXPORT = True  # Enable CSV export functionality
ENABLE_VISUALIZATION = True  # Show charts
FILL_MISSING_MONTHS = True  # Fill gaps in time series with zeros
