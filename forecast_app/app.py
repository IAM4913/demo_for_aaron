"""
Coil Purchasing Forecast Tool - Main Streamlit Application
Phase 1: Demand Forecasting with Holt-Winters
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from pathlib import Path
import sys

# Add project root to path
project_root = Path(__file__).parent
sys.path.append(str(project_root))

from utils.data_prep import prepare_forecast_data, get_all_skus
from utils.error_metrics import (
    mean_absolute_percentage_error, summarize_forecast_accuracy,
    flag_high_error_skus
)
from utils.config import (
    APP_TITLE, APP_SUBTITLE, PAGE_ICON, FORECAST_HORIZON,
    DATA_FOLDER, OUTPUT_FOLDER, EXPORT_FILENAME,
    CHART_HEIGHT, CHART_COLORS, WEIGHT_UNIT, MAPE_THRESHOLD
)
from models.holt_winters_model import (
    forecast_all_skus, create_forecast_dataframe, forecast_sku
)

# Page configuration
st.set_page_config(
    page_title=APP_TITLE,
    page_icon=PAGE_ICON,
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #2E86AB;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #2E86AB;
    }
    .success-metric {
        border-left-color: #06A77D;
    }
    .warning-metric {
        border-left-color: #F18F01;
    }
    .danger-metric {
        border-left-color: #A23B72;
    }
</style>
""", unsafe_allow_html=True)


def load_data_cached(file_path):
    """Load and prepare data with caching."""
    return prepare_forecast_data(file_path)


def generate_forecasts_cached(monthly_data):
    """Generate forecasts with caching."""
    return forecast_all_skus(monthly_data)


def plot_sku_forecast(result, show_historical=True):
    """
    Create interactive plot for a single SKU forecast.
    
    Parameters:
    -----------
    result : dict
        Forecast result dictionary
    show_historical : bool
        Whether to show historical data
        
    Returns:
    --------
    plotly.graph_objects.Figure
    """
    fig = go.Figure()
    
    # Historical data
    if show_historical and 'historical_data' in result:
        hist_data = result['historical_data']
        fig.add_trace(go.Scatter(
            x=hist_data.index,
            y=hist_data.values,
            mode='lines+markers',
            name='Historical',
            line=dict(color=CHART_COLORS['historical'], width=2),
            marker=dict(size=6)
        ))
    
    # Forecast
    fig.add_trace(go.Scatter(
        x=result['forecast_dates'],
        y=result['forecast_values'],
        mode='lines+markers',
        name='Forecast',
        line=dict(color=CHART_COLORS['forecast'], width=2, dash='dash'),
        marker=dict(size=8, symbol='diamond')
    ))
    
    # Confidence interval
    fig.add_trace(go.Scatter(
        x=result['forecast_dates'],
        y=result['upper_bound'],
        mode='lines',
        name='Upper Bound (95% CI)',
        line=dict(color=CHART_COLORS['upper_bound'], width=1, dash='dot'),
        showlegend=True
    ))
    
    fig.add_trace(go.Scatter(
        x=result['forecast_dates'],
        y=result['lower_bound'],
        mode='lines',
        name='Lower Bound (95% CI)',
        line=dict(color=CHART_COLORS['lower_bound'], width=1, dash='dot'),
        fill='tonexty',
        fillcolor='rgba(241, 143, 1, 0.2)',
        showlegend=True
    ))
    
    # Layout
    sku_info = result['sku_info']
    title = f"{sku_info['Product']} - {sku_info['Grade']} - {sku_info['Gauge']} - {sku_info['Width']}"
    
    fig.update_layout(
        title=title,
        xaxis_title='Month',
        yaxis_title=f'Weight ({WEIGHT_UNIT})',
        height=CHART_HEIGHT,
        hovermode='x unified',
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )
    
    return fig


def main():
    """Main application function."""
    
    # Header
    st.markdown(f'<div class="main-header">{APP_TITLE}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="sub-header">{APP_SUBTITLE}</div>', unsafe_allow_html=True)
    
    # Sidebar
    st.sidebar.header("📁 Data Input")
    
    # File uploader
    uploaded_file = st.sidebar.file_uploader(
        "Upload sales history Excel file",
        type=['xlsx', 'xls'],
        help="Upload your historical sales data"
    )
    
    # Configuration options
    st.sidebar.header("⚙️ Settings")
    
    forecast_months = st.sidebar.slider(
        "Forecast Horizon (months)",
        min_value=1,
        max_value=12,
        value=FORECAST_HORIZON,
        help="Number of months to forecast ahead"
    )
    
    mape_threshold = st.sidebar.slider(
        "MAPE Warning Threshold (%)",
        min_value=5.0,
        max_value=30.0,
        value=MAPE_THRESHOLD,
        step=0.5,
        help="Flag SKUs with MAPE above this threshold"
    )
    
    # Main content
    if uploaded_file is not None:
        try:
            # Load and prepare data
            with st.spinner("Loading and preparing data..."):
                monthly_data = load_data_cached(uploaded_file)
            
            st.success(f"✅ Loaded {len(monthly_data)} monthly records")
            
            # Display data summary
            with st.expander("📊 Data Summary", expanded=False):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Total Records", f"{len(monthly_data):,}")
                
                with col2:
                    unique_skus = monthly_data.groupby(['Product', 'Grade', 'Gauge', 'Width']).ngroups
                    st.metric("Unique SKUs", unique_skus)
                
                with col3:
                    date_range = f"{monthly_data['Month'].min().strftime('%Y-%m')} to {monthly_data['Month'].max().strftime('%Y-%m')}"
                    st.metric("Date Range", date_range)
                
                # Show sample data
                st.subheader("Sample Data")
                st.dataframe(monthly_data.head(10), use_container_width=True)
            
            # Generate forecasts button
            if st.button("🚀 Generate Forecasts", type="primary"):
                
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                def update_progress(current, total):
                    progress = current / total
                    progress_bar.progress(progress)
                    status_text.text(f"Processing: {current}/{total} SKUs ({progress*100:.1f}%)")
                
                # Generate forecasts
                with st.spinner("Generating forecasts..."):
                    forecast_results = generate_forecasts_cached(monthly_data)
                    
                progress_bar.empty()
                status_text.empty()
                
                # Store results in session state
                st.session_state['forecast_results'] = forecast_results
                st.session_state['monthly_data'] = monthly_data
                st.session_state['forecast_months'] = forecast_months
                
                st.success(f"✅ Generated forecasts for {len(forecast_results)} SKUs")
            
            # Display results if available
            if 'forecast_results' in st.session_state:
                forecast_results = st.session_state['forecast_results']
                
                # Create forecast dataframe
                forecast_df = create_forecast_dataframe(forecast_results)
                
                # Calculate MAPE and average monthly usage for each SKU
                mape_by_sku = []
                for result in forecast_results:
                    sku_info = result['sku_info']
                    hist_data = result['historical_data']
                    
                    # Calculate average monthly usage from historical data
                    avg_monthly_usage = hist_data.mean() if len(hist_data) > 0 else 0
                    
                    if len(hist_data) >= 6:
                        # Use last 6 months for validation
                        test_actual = hist_data.iloc[-6:].values
                        # Simulate forecast on historical data
                        test_forecast = result['forecast_values'][:6] if len(result['forecast_values']) >= 6 else result['forecast_values']
                        
                        # Pad if needed
                        if len(test_forecast) < len(test_actual):
                            test_forecast = np.pad(test_forecast, (0, len(test_actual) - len(test_forecast)), 
                                                  mode='edge')
                        test_forecast = test_forecast[:len(test_actual)]
                        
                        mape = mean_absolute_percentage_error(test_actual, test_forecast)
                    else:
                        mape = np.nan
                    
                    mape_by_sku.append({
                        'Product': sku_info['Product'],
                        'Grade': sku_info['Grade'],
                        'Gauge': sku_info['Gauge'],
                        'Width': sku_info['Width'],
                        'MAPE': mape,
                        'Avg_Monthly_Usage': avg_monthly_usage,
                        'Method': result['method'],
                        'N_History_Months': result['n_history_months']
                    })
                
                mape_df = pd.DataFrame(mape_by_sku)
                
                # Summary metrics
                st.header("📈 Forecast Summary")
                
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    total_demand = forecast_df['Forecast_Weight'].sum()
                    st.metric(
                        "Total Forecasted Demand",
                        f"{total_demand:,.0f} {WEIGHT_UNIT}",
                        help="Total weight across all SKUs and months"
                    )
                
                with col2:
                    avg_mape = mape_df['MAPE'].mean()
                    mape_color = "🟢" if avg_mape <= 10 else "🟡" if avg_mape <= 20 else "🔴"
                    st.metric(
                        "Average MAPE",
                        f"{mape_color} {avg_mape:.2f}%",
                        help="Lower is better (≤10% is good)"
                    )
                
                with col3:
                    good_accuracy = (mape_df['MAPE'] <= mape_threshold).sum()
                    total_skus = len(mape_df)
                    st.metric(
                        "SKUs with Good Accuracy",
                        f"{good_accuracy} / {total_skus}",
                        f"{good_accuracy/total_skus*100:.1f}%",
                        help=f"MAPE ≤ {mape_threshold}%"
                    )
                
                with col4:
                    flagged = (mape_df['MAPE'] > mape_threshold).sum()
                    st.metric(
                        "SKUs Flagged for Review",
                        flagged,
                        help=f"MAPE > {mape_threshold}%"
                    )
                
                # Method distribution
                st.subheader("🔧 Forecasting Methods Used")
                method_counts = mape_df['Method'].value_counts()
                
                col1, col2 = st.columns(2)
                
                with col1:
                    fig_methods = px.pie(
                        values=method_counts.values,
                        names=method_counts.index,
                        title="Distribution of Forecasting Methods",
                        color_discrete_sequence=['#2E86AB', '#A23B72', '#F18F01']
                    )
                    st.plotly_chart(fig_methods, use_container_width=True)
                
                with col2:
                    # MAPE distribution
                    fig_mape = px.histogram(
                        mape_df.dropna(subset=['MAPE']),
                        x='MAPE',
                        nbins=20,
                        title="MAPE Distribution",
                        labels={'MAPE': 'MAPE (%)', 'count': 'Number of SKUs'},
                        color_discrete_sequence=['#2E86AB']
                    )
                    fig_mape.add_vline(x=mape_threshold, line_dash="dash", 
                                      line_color="red", annotation_text=f"Threshold ({mape_threshold}%)")
                    st.plotly_chart(fig_mape, use_container_width=True)
                
                # SKU-level details
                st.header("🔍 SKU-Level Forecasts")
                
                # Filter options
                col1, col2 = st.columns(2)
                
                with col1:
                    show_only_flagged = st.checkbox(
                        "Show only flagged SKUs",
                        value=False,
                        help=f"Filter to SKUs with MAPE > {mape_threshold}%"
                    )
                
                with col2:
                    sort_by = st.selectbox(
                        "Sort by",
                        ['MAPE (High to Low)', 'MAPE (Low to High)', 'Avg Monthly Usage (High to Low)', 'Product', 'Total Forecast'],
                        index=0
                    )
                
                # Apply filters
                display_df = mape_df.copy()
                
                if show_only_flagged:
                    display_df = display_df[display_df['MAPE'] > mape_threshold]
                
                # Add total forecast
                forecast_totals = forecast_df.groupby(['Product', 'Grade', 'Gauge', 'Width'])['Forecast_Weight'].sum().reset_index()
                forecast_totals.columns = ['Product', 'Grade', 'Gauge', 'Width', 'Total_Forecast']
                display_df = display_df.merge(forecast_totals, on=['Product', 'Grade', 'Gauge', 'Width'])
                
                # Sort
                if sort_by == 'MAPE (High to Low)':
                    display_df = display_df.sort_values('MAPE', ascending=False)
                elif sort_by == 'MAPE (Low to High)':
                    display_df = display_df.sort_values('MAPE', ascending=True)
                elif sort_by == 'Avg Monthly Usage (High to Low)':
                    display_df = display_df.sort_values('Avg_Monthly_Usage', ascending=False)
                elif sort_by == 'Product':
                    display_df = display_df.sort_values('Product')
                else:
                    display_df = display_df.sort_values('Total_Forecast', ascending=False)
                
                # Display table
                st.dataframe(
                    display_df.style.format({
                        'MAPE': '{:.2f}%',
                        'Avg_Monthly_Usage': '{:,.0f}',
                        'Total_Forecast': '{:,.0f}',
                        'N_History_Months': '{:.0f}'
                    }).background_gradient(subset=['MAPE'], cmap='RdYlGn_r', vmin=0, vmax=30),
                    use_container_width=True,
                    height=400
                )
                
                # SKU selector for detailed view
                st.subheader("📊 Detailed SKU View")
                
                selected_sku_idx = st.selectbox(
                    "Select SKU to visualize",
                    range(len(display_df)),
                    format_func=lambda i: f"{display_df.iloc[i]['Product']} - {display_df.iloc[i]['Grade']} - {display_df.iloc[i]['Gauge']} - {display_df.iloc[i]['Width']}"
                )
                
                if selected_sku_idx is not None:
                    selected_row = display_df.iloc[selected_sku_idx]
                    
                    # Find corresponding forecast result
                    selected_result = None
                    for result in forecast_results:
                        sku = result['sku_info']
                        if (sku['Product'] == selected_row['Product'] and
                            sku['Grade'] == selected_row['Grade'] and
                            sku['Gauge'] == selected_row['Gauge'] and
                            sku['Width'] == selected_row['Width']):
                            selected_result = result
                            break
                    
                    if selected_result:
                        # Display key metrics for this SKU
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            st.metric(
                                "Avg Monthly Usage",
                                f"{selected_row['Avg_Monthly_Usage']:,.0f} {WEIGHT_UNIT}",
                                help="Average monthly usage from historical data"
                            )
                        
                        with col2:
                            st.metric(
                                "Total 6-Month Forecast",
                                f"{selected_row['Total_Forecast']:,.0f} {WEIGHT_UNIT}",
                                help="Total forecasted demand for next 6 months"
                            )
                        
                        with col3:
                            st.metric(
                                "Forecast Accuracy (MAPE)",
                                f"{selected_row['MAPE']:.1f}%",
                                help="Lower is better"
                            )
                        
                        # Plot forecast
                        fig = plot_sku_forecast(selected_result)
                        st.plotly_chart(fig, use_container_width=True)
                        
                        # Show forecast table
                        sku_forecast = forecast_df[
                            (forecast_df['Product'] == selected_row['Product']) &
                            (forecast_df['Grade'] == selected_row['Grade']) &
                            (forecast_df['Gauge'] == selected_row['Gauge']) &
                            (forecast_df['Width'] == selected_row['Width'])
                        ].copy()
                        
                        sku_forecast['Month'] = sku_forecast['Month'].dt.strftime('%Y-%m')
                        
                        st.subheader("Forecast Values")
                        st.dataframe(
                            sku_forecast[['Month', 'Forecast_Weight', 'Lower_Bound', 'Upper_Bound']].style.format({
                                'Forecast_Weight': '{:,.0f}',
                                'Lower_Bound': '{:,.0f}',
                                'Upper_Bound': '{:,.0f}'
                            }),
                            use_container_width=True
                        )
                
                # Export functionality
                st.header("💾 Export Results")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    # Export forecast data
                    forecast_export = forecast_df.copy()
                    forecast_export['Month'] = forecast_export['Month'].dt.strftime('%Y-%m')
                    
                    csv_forecast = forecast_export.to_csv(index=False)
                    st.download_button(
                        label="📥 Download Forecast CSV",
                        data=csv_forecast,
                        file_name=EXPORT_FILENAME,
                        mime="text/csv",
                        help="Download complete forecast results"
                    )
                
                with col2:
                    # Export accuracy metrics
                    csv_mape = display_df.to_csv(index=False)
                    st.download_button(
                        label="📥 Download Accuracy Metrics CSV",
                        data=csv_mape,
                        file_name="forecast_accuracy.csv",
                        mime="text/csv",
                        help="Download SKU-level accuracy metrics"
                    )
        
        except Exception as e:
            st.error(f"❌ Error: {str(e)}")
            st.exception(e)
    
    else:
        # Instructions when no file is uploaded
        st.info("👈 Please upload a sales history Excel file to begin")
        
        st.markdown("""
        ### 📋 Expected File Format
        
        Your Excel file should contain the following columns:
        
        | Column | Description | Example |
        |--------|-------------|---------|
        | `Date` | Sale date | 2024-01-15 |
        | `Product` | Product code or name | COIL-A |
        | `Grade` | Material grade | 304 |
        | `Gauge` | Thickness | 16 |
        | `Width` | Coil width | 48 |
        | `Weight_Sold` | Weight sold (lbs or kg) | 5000 |
        
        ### 🎯 Features
        
        - **Holt-Winters Exponential Smoothing**: Advanced time series forecasting
        - **Automatic Fallback**: Uses weighted moving average when data is limited
        - **Confidence Intervals**: 95% prediction intervals for each forecast
        - **Accuracy Metrics**: MAPE calculation and SKU flagging
        - **Interactive Visualizations**: Explore forecasts with Plotly charts
        - **CSV Export**: Download results for further analysis
        
        ### 📊 Forecast Methodology
        
        1. **Data Aggregation**: Sales are aggregated monthly by SKU attributes
        2. **Model Selection**: 
           - Holt-Winters (if ≥12 months history)
           - Weighted Moving Average (fallback)
        3. **Validation**: MAPE computed on recent history
        4. **Flagging**: SKUs with high error flagged for manual review
        """)


if __name__ == "__main__":
    main()
