# 📊 Coil Purchasing Forecast Tool

**Phase 1: Demand Forecasting with Holt-Winters Exponential Smoothing**

A powerful forecasting application for metal service centers to predict monthly coil purchasing requirements based on historical sales data.

## 🎯 Overview

This tool uses advanced time series forecasting to predict coil demand by product, grade, gauge, and width. It employs **Holt-Winters Exponential Smoothing** with automatic fallback to weighted moving averages when data is limited.

### Key Features

- ✅ **Advanced Forecasting**: Holt-Winters Triple Exponential Smoothing with seasonal patterns
- ✅ **Intelligent Fallback**: Automatic weighted moving average when history is limited
- ✅ **Confidence Intervals**: 95% prediction intervals for risk assessment
- ✅ **Accuracy Metrics**: MAPE calculation and automatic SKU flagging
- ✅ **Interactive Visualizations**: Beautiful Plotly charts for data exploration
- ✅ **CSV Export**: Download forecasts for further analysis
- ✅ **User-Friendly Interface**: Streamlit-powered web application

## 📋 Requirements

- Python 3.8 or higher
- Excel file with historical sales data

## 🚀 Installation

### 1. Clone or Download

Download this project to your local machine.

### 2. Install Dependencies

Open a terminal in the `forecast_app` directory and run:

```bash
pip install -r requirements.txt
```

This will install:
- pandas (data manipulation)
- numpy (numerical operations)
- statsmodels (forecasting models)
- streamlit (web interface)
- plotly (interactive charts)
- openpyxl (Excel file reading)
- scipy (statistical functions)

## 📊 Data Format

Your Excel file must contain the following columns:

| Column | Description | Example |
|--------|-------------|---------|
| `Date` | Sale date | 2024-01-15 |
| `Product` | Product code or name | COIL-A |
| `Grade` | Material grade | 304 |
| `Gauge` | Thickness | 16 |
| `Width` | Coil width | 48 |
| `Weight_Sold` | Weight sold (lbs or kg) | 5000 |

### Example Data Structure

```
Date       | Product | Grade | Gauge | Width | Weight_Sold
2024-01-15 | COIL-A  | 304   | 16    | 48    | 5000
2024-01-20 | COIL-B  | 316   | 18    | 60    | 3500
2024-02-05 | COIL-A  | 304   | 16    | 48    | 4800
...
```

## 🎮 Usage

### Running the Application

1. Open a terminal in the `forecast_app` directory
2. Run the Streamlit app:

```bash
streamlit run app.py
```

3. Your browser will automatically open to `http://localhost:8501`

### Using the Application

1. **Upload Data**: Click "Upload sales history Excel file" in the sidebar
2. **Configure Settings**: 
   - Adjust forecast horizon (1-12 months)
   - Set MAPE warning threshold (5-30%)
3. **Generate Forecasts**: Click "🚀 Generate Forecasts" button
4. **Review Results**: 
   - View summary metrics
   - Explore SKU-level forecasts
   - Identify flagged items for review
5. **Export**: Download CSV files for further analysis

## 📈 Forecasting Methodology

### Model Selection

The application automatically selects the best forecasting method:

1. **Holt-Winters (≥12 months of history)**
   - Trend: Additive
   - Seasonality: Additive, 12-month cycle
   - Optimized parameters

2. **Weighted Moving Average (< 12 months)**
   - Uses last 3 months with decreasing weights
   - Provides stable forecasts for new products

### Accuracy Measurement

- **MAPE (Mean Absolute Percentage Error)**: Primary metric
  - ≤10%: Good accuracy (🟢)
  - 10-20%: Moderate accuracy (🟡)
  - >20%: Poor accuracy, review required (🔴)

- **Confidence Intervals**: 95% prediction intervals
  - Upper and lower bounds for each forecast
  - Helps assess forecast uncertainty

## 📁 Project Structure

```
forecast_app/
│
├── app.py                      # Main Streamlit application
├── requirements.txt            # Python dependencies
│
├── data/                       # Input data folder
│   └── README.md
│
├── output/                     # Exported results
│   └── README.md
│
├── models/                     # Forecasting models
│   ├── __init__.py
│   └── holt_winters_model.py  # Holt-Winters implementation
│
└── utils/                      # Utility modules
    ├── __init__.py
    ├── data_prep.py            # Data loading and preparation
    ├── error_metrics.py        # Accuracy calculations
    └── config.py               # Application configuration
```

## ⚙️ Configuration

Edit `utils/config.py` to customize:

- Forecast horizon (default: 6 months)
- Seasonal periods (default: 12)
- MAPE thresholds (default: 10%)
- Chart colors and styling
- Export settings

## 📤 Output Files

### forecasts.csv

Contains complete forecast results:

| Column | Description |
|--------|-------------|
| Product, Grade, Gauge, Width | SKU identifiers |
| Month | Forecast month |
| Forecast_Weight | Predicted demand |
| Lower_Bound | 95% CI lower bound |
| Upper_Bound | 95% CI upper bound |
| Method | Forecasting method used |
| N_History_Months | Months of history available |

### forecast_accuracy.csv

Contains SKU-level metrics:

| Column | Description |
|--------|-------------|
| Product, Grade, Gauge, Width | SKU identifiers |
| MAPE | Mean Absolute Percentage Error |
| Method | Forecasting method used |
| Total_Forecast | Total predicted demand |

## 🔧 Troubleshooting

### Common Issues

**Issue**: "Module not found" error
- **Solution**: Run `pip install -r requirements.txt`

**Issue**: "No module named 'utils'"
- **Solution**: Ensure you're running `streamlit run app.py` from the `forecast_app` directory

**Issue**: Excel file not loading
- **Solution**: Check that your file has the required columns (Date, Product, Grade, Gauge, Width, Weight_Sold)

**Issue**: Poor forecast accuracy
- **Solution**: 
  - Ensure at least 12 months of history per SKU
  - Check for data quality issues (missing months, outliers)
  - Review flagged SKUs manually

## 🚀 Phase 2 Roadmap

Future enhancements planned:

- **Vendor Performance**: Lead time, cost, OTIF tracking
- **Optimization**: OR-Tools integration for reorder optimization
- **Multi-Warehouse**: Support for multiple locations
- **What-If Analysis**: Simulation scenarios for price/lead time changes
- **Database Integration**: Direct SQL database connectivity
- **User Overrides**: Manual forecast adjustments with tracking

## 📝 Notes

- Minimum 12 months of history recommended for best results
- Monthly aggregation automatically handles daily sales data
- Missing months are filled with zeros by default
- All forecasts include 95% confidence intervals

## 🆘 Support

For questions or issues:
1. Check the troubleshooting section above
2. Review the PRD document for methodology details
3. Inspect console output for detailed error messages

## 📄 License

This project was created based on the PRD for Coil Purchasing Forecast Tool (Phase 1).

---

**Built with**: Python • Streamlit • Statsmodels • Plotly • Pandas

**Last Updated**: October 2025
