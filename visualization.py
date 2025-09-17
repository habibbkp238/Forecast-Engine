import pandas as pd
import plotly.graph_objects as go
import streamlit as st

def plot_history_with_outliers(df_history, df_outliers, selected_sku):
    """
    Membuat grafik time series dari data historis untuk SKU yang dipilih,
    dan menandai titik outlier.

    Args:
        df_history (pd.DataFrame): Dataframe berisi seluruh histori penjualan.
        df_outliers (pd.DataFrame): Dataframe yang hanya berisi data outlier.
        selected_sku (str): Nama SKU yang ingin ditampilkan grafiknya.

    Returns:
        plotly.graph_objects.Figure: Objek gambar Plotly yang siap ditampilkan.
    """
    # Filter data hanya untuk SKU yang dipilih
    sku_history = df_history[df_history['SKU'] == selected_sku].sort_values(by='Date')
    sku_outliers = df_outliers[df_outliers['SKU'] == selected_sku]

    # Inisialisasi gambar/grafik
    fig = go.Figure()

    # 1. Tambahkan garis untuk data historis (jejak utama)
    fig.add_trace(
        go.Scatter(
            x=sku_history['Date'],
            y=sku_history['SalesQty'],
            mode='lines+markers',
            name='Historical Sales',
            line=dict(color='#1f77b4'), # Warna biru
            marker=dict(size=5)
        )
    )

    # 2. Tambahkan titik merah besar untuk outlier
    if not sku_outliers.empty:
        fig.add_trace(
            go.Scatter(
                x=sku_outliers['Date'],
                y=sku_outliers['SalesQty'],
                mode='markers',
                name='Outlier',
                marker=dict(
                    color='red',
                    size=12,
                    symbol='circle',
                    line=dict(width=2, color='DarkSlateGrey')
                )
            )
        )

    # 3. Kustomisasi Tampilan Grafik (Layout)
    fig.update_layout(
        title=f"Analisis Outlier untuk SKU: {selected_sku}",
        xaxis_title="Tanggal",
        yaxis_title="Kuantitas Penjualan",
        legend_title="Legenda",
        template="plotly_white", # Tema bersih
        height=400,
        margin=dict(l=40, r=40, t=40, b=40)
    )

    return fig