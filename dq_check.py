import pandas as pd
import numpy as np
import streamlit as st

def calculate_forecastability(df):
    """
    Menghitung Coefficient of Variation (CV) untuk setiap SKU sebagai
    indikator forecastability.
    """
    sku_agg = df.groupby('SKU')['SalesQty'].agg(['mean', 'std']).reset_index()
    sku_agg['std'].fillna(0, inplace=True)
    sku_agg['CV'] = np.where(sku_agg['mean'] > 0, sku_agg['std'] / sku_agg['mean'], 0)

    def interpret_cv(cv):
        if cv < 0.5:
            return "✅ Stabil (Lebih Mudah)"
        elif 0.5 <= cv < 1.0:
            return "⚠️ Variabel"
        else:
            return "❌ Tidak Stabil (Sulit)"

    sku_agg['Interpretasi'] = sku_agg['CV'].apply(interpret_cv)
    sku_agg['CV'] = sku_agg['CV'].apply(lambda x: f"{x:.2%}")

    return sku_agg[['SKU', 'CV', 'Interpretasi']]

def detect_outliers(df, sales_column='SalesQty'):
    """
    Mendeteksi outlier untuk setiap SKU menggunakan metode Interquartile Range (IQR).
    """
    outlier_indices = []
    for sku in df['SKU'].unique():
        sku_data = df[df['SKU'] == sku]
        Q1 = sku_data[sales_column].quantile(0.25)
        Q3 = sku_data[sales_column].quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        outliers = sku_data[(sku_data[sales_column] < lower_bound) | (sku_data[sales_column] > upper_bound)]
        if not outliers.empty:
            outlier_indices.extend(outliers.index.tolist())
    return df.loc[outlier_indices]

# --- FUNGSI BARU DITAMBAHKAN DI SINI ---
def handle_outliers(df_input, df_outliers, method, sales_column='SalesQty'):
    """
    Membersihkan outlier dari dataframe berdasarkan metode yang dipilih.
    """
    df_cleaned = df_input.copy()
    
    if method == 'None' or df_outliers.empty:
        return df_cleaned

    st.info(f"Metode '{method}' diterapkan pada {df_outliers['SKU'].nunique()} SKU dengan outlier.")

    for sku in df_outliers['SKU'].unique():
        sku_data = df_cleaned[df_cleaned['SKU'] == sku]
        
        Q1 = sku_data[sales_column].quantile(0.25)
        Q3 = sku_data[sales_column].quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR

        if method == 'Capping (Winsorization)':
            df_cleaned.loc[sku_data.index, sales_column] = np.clip(sku_data[sales_column], lower_bound, upper_bound)
        
        elif method == 'Interpolasi Linear':
            # Ganti outlier dengan NaN untuk diinterpolasi
            outlier_indices = df_outliers[df_outliers['SKU'] == sku].index
            df_cleaned.loc[outlier_indices, sales_column] = np.nan
            # Lakukan interpolasi per SKU
            df_cleaned.loc[sku_data.index, sales_column] = sku_data[sales_column].interpolate(method='linear')
    
    return df_cleaned