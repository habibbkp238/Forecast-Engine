import pandas as pd
import numpy as np
import streamlit as st
import os

# Import library model
from statsmodels.tsa.api import SimpleExpSmoothing
from sktime.forecasting.croston import Croston
from mlforecast import MLForecast
from lightgbm import LGBMRegressor
from nixtlats import TimeGPT

# --- Helper Functions untuk Setiap Model ---

def forecast_short_history(sku_data, horizon):
    """Model untuk SKU dengan histori < 6 bulan."""
    model = SimpleExpSmoothing(sku_data['SalesQty'], initialization_method="estimated").fit()
    forecast = model.forecast(horizon)
    return forecast, "Simple Exponential Smoothing"

def forecast_intermittent(sku_data, horizon):
    """Model untuk SKU dengan permintaan intermittent."""
    y = sku_data.asfreq('MS')['SalesQty']
    forecaster = Croston()
    forecaster.fit(y)
    forecast = forecaster.predict(fh=np.arange(1, horizon + 1))
    return forecast, "Croston's Method (SBA)"

def forecast_champion_arena(sku_data, horizon, df_exog=None):
    """
    Arena kompetisi antara MLForecast vs TimeGPT dengan backtesting.
    """
    def safe_mape(y_true, y_pred):
        y_true, y_pred = np.array(y_true), np.array(y_pred)
        non_zero_mask = y_true != 0
        if np.sum(non_zero_mask) == 0:
            return 0.0
        
        y_true_safe = y_true[non_zero_mask]
        y_pred_safe = y_pred[non_zero_mask]
        
        return np.mean(np.abs((y_true_safe - y_pred_safe) / y_true_safe)) * 100

    # 1. Persiapan Data
    df_train_full = sku_data.copy()
    df_train_full.reset_index(inplace=True)
    df_train_full.rename(columns={'Date': 'ds', 'SKU': 'unique_id', 'SalesQty': 'y'}, inplace=True)
    
    exog_cols = []
    if df_exog is not None:
        df_train_full = pd.merge(df_train_full, df_exog, on=['ds', 'unique_id'], how='left').fillna(0)
        exog_cols = [col for col in df_exog.columns if col not in ['ds', 'unique_id']]

    # Perbaikan: Pilih hanya kolom yang relevan untuk model
    model_cols = ['ds', 'unique_id', 'y'] + exog_cols
    df_train = df_train_full[model_cols]

    # 2. Backtesting
    validation_horizon = 3
    train_cutoff = df_train['ds'].max() - pd.DateOffset(months=validation_horizon)
    df_bt_train = df_train[df_train['ds'] <= train_cutoff]
    df_bt_test = df_train[df_train['ds'] > train_cutoff]

    # --- KONTESAN A: MLForecast (LightGBM) ---
    try:
        lgbm = LGBMRegressor(random_state=42)
        mlf = MLForecast(models={'LGBM': lgbm}, freq='MS', lags=[1, 2, 3], date_features=['month', 'year'])
        mlf.fit(df_bt_train, static_features=[])
        p_mlf = mlf.predict(h=validation_horizon, X_df=df_bt_test.drop('y', axis=1) if df_exog is not None else None)
        mape_mlf = safe_mape(df_bt_test['y'], p_mlf['LGBM'])
    except Exception:
        mape_mlf = np.inf

    # --- KONTESAN B: TimeGPT ---
    try:
        timegpt_api_key = st.secrets.get("TIMEGPT_API_KEY", os.environ.get("TIMEGPT_API_KEY"))
        if not timegpt_api_key:
             raise ValueError("API Key TimeGPT tidak ditemukan.")
        timegpt = TimeGPT(token=timegpt_api_key)
        p_tgpt = timegpt.forecast(df=df_bt_train, h=validation_horizon, X_df=df_bt_test.drop('y', axis=1) if df_exog is not None else None)
        mape_tgpt = safe_mape(df_bt_test['y'], p_tgpt['TimeGPT'])
    except Exception:
        mape_tgpt = np.inf

    # 3. Tentukan Pemenang dan Latih Ulang dengan Data Penuh
    if mape_mlf <= mape_tgpt:
        champion = "MLForecast (LightGBM)"
        mape = mape_mlf
        mlf.fit(df_train, static_features=[])
        future_df = None
        if exog_cols:
            last_date = df_train['ds'].max()
            future_dates = pd.date_range(start=last_date, periods=horizon + 1, freq='MS')[1:]
            future_df = pd.DataFrame({'ds': future_dates, 'unique_id': df_train['unique_id'].iloc[0]})
            future_df = pd.merge(future_df, df_exog, on=['ds', 'unique_id'], how='left').fillna(0)
        forecast = mlf.predict(h=horizon, X_df=future_df)
        final_forecast = forecast['LGBM']
    else:
        champion = "TimeGPT"
        mape = mape_tgpt
        future_exog = None
        if exog_cols:
             last_date = df_train['ds'].max()
             future_dates = pd.date_range(start=last_date, periods=horizon + 1, freq='MS')[1:]
             future_exog = pd.DataFrame({'ds': future_dates, 'unique_id': df_train['unique_id'].iloc[0]})
             future_exog = pd.merge(future_exog, df_exog, on=['ds', 'unique_id'], how='left').fillna(0)
        forecast = timegpt.forecast(df=df_train, h=horizon, X_df=future_exog)
        final_forecast = forecast['TimeGPT']

    return final_forecast, champion, mape

def analyze_sku_characteristics(sku_data):
    history_length = len(sku_data)
    if history_length < 6: return "SHORT_HISTORY"
    demand_periods = sku_data[sku_data['SalesQty'] > 0]
    if len(demand_periods) > 1:
        time_diffs = demand_periods.index.to_series().diff().dt.days / 30.44
        adi = time_diffs.mean()
    else: adi = 0
    mean_demand = sku_data['SalesQty'].mean()
    std_demand = sku_data['SalesQty'].std()
    if mean_demand > 0: cv_squared = (std_demand / mean_demand) ** 2
    else: cv_squared = 0
    if adi > 1.32 and cv_squared > 0.49: return "INTERMITTENT"
    return "CHAMPION_ARENA"

def run_forecasting_pipeline(df, horizon, df_exog=None):
    all_forecasts, metadata_summary = [], []
    unique_skus = df['SKU'].unique()
    progress_bar = st.progress(0, text="Memulai proses peramalan...")

    for i, sku in enumerate(unique_skus):
        progress_text = f"Memproses SKU: {sku} ({i+1}/{len(unique_skus)})"
        progress_bar.progress((i + 1) / len(unique_skus), text=progress_text)

        sku_data = df[df['SKU'] == sku].set_index('Date').sort_index()
        category = sku_data['Category'].iloc[0]
        
        sku_type = analyze_sku_characteristics(sku_data)
        forecast_values, champion_model, mape = (None, "N/A", np.nan)

        try:
            if sku_type == "SHORT_HISTORY":
                forecast_values, champion_model = forecast_short_history(sku_data, horizon)
            elif sku_type == "INTERMITTENT":
                forecast_values, champion_model = forecast_intermittent(sku_data, horizon)
            elif sku_type == "CHAMPION_ARENA":
                sku_exog = df_exog[df_exog['SKU'] == sku] if df_exog is not None else None
                forecast_values, champion_model, mape = forecast_champion_arena(sku_data, horizon, sku_exog)
        except Exception as e:
            st.warning(f"Gagal memproses SKU {sku}: {e}")
            continue

        if forecast_values is not None:
            last_date = sku_data.index.max()
            future_dates = pd.date_range(start=last_date, periods=horizon + 1, freq='MS')[1:]
            
            forecast_df = pd.DataFrame({
                'Date': future_dates,
                'SKU': sku,
                'Category': category,
                'ForecastQty': forecast_values.values
            })
            forecast_df['ForecastQty'] = forecast_df['ForecastQty'].clip(lower=0).round().astype(int)
            all_forecasts.append(forecast_df)
            
            metadata_summary.append({
                'SKU': sku,
                'Category': category,
                'Routing_Category': sku_type,
                'Champion_Model': champion_model,
                'Backtesting_MAPE_Percent': f"{mape:.2f}%" if not np.isnan(mape) else "N/A"
            })

    progress_bar.empty()
    if not all_forecasts:
        st.error("Tidak ada SKU yang berhasil diproses. Periksa data Anda.")
        return pd.DataFrame(), pd.DataFrame()

    final_forecast_df = pd.concat(all_forecasts, ignore_index=True)
    final_metadata_df = pd.DataFrame(metadata_summary)
    return final_forecast_df, final_metadata_df 