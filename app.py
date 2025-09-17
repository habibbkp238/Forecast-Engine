import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Import semua fungsi dari modul-modul yang telah kita buat
from data_handler import load_data, merge_exog_data, display_filters
from dq_check import calculate_forecastability, detect_outliers, handle_outliers
from visualization import plot_history_with_outliers
from forecasting import run_forecasting_pipeline
from utils import to_excel, df_to_excel_bytes
#from style import load_css

# --- 1. Konfigurasi Halaman & State Awal ---
st.set_page_config(
    page_title="Demand Forecast Engine",
    page_icon="📊",
    layout="wide"
)

# --- Memuat Gaya Kustom dari style.py ---
#load_css()

# Inisialisasi session state untuk menyimpan hasil forecast
if 'forecast_results' not in st.session_state:
    st.session_state.forecast_results = None
    st.session_state.metadata_results = None

# --- 2. Judul Utama Aplikasi ---
st.title("🚀 Demand Forecast Engine")
st.markdown("Sebuah Co-Pilot untuk membantu tim Demand Planning dalam membuat baseline forecast.")
st.divider()

# --- 3. Sidebar ---
with st.sidebar:
    # Ganti dengan path logo Anda jika ada, atau hapus baris ini
    # st.image("assets/logo.png", width=100) 
    st.title("Kontrol Panel")
    st.info("Selamat datang! Silakan ikuti langkah-langkah di bawah ini.")
    
    st.subheader("1. Unggah Data Historis")

    # --- Bagian Template dan Tombol Download ---
    with st.expander("Lihat Panduan Format & Unduh Template"):
        st.markdown("""
        Pastikan file Anda memiliki kolom-kolom berikut:
        - **Date**: Tanggal (format `YYYY-MM-DD` atau sejenisnya).
        - **SKU**: Kode unik produk.
        - **Category**: Kategori produk.
        - **SalesQty**: Kuantitas penjualan (angka).
        """)
        
        # Buat template dataframe
        template_df = pd.DataFrame({
            "Date": ["2024-01-01", "2024-02-01", "2024-01-01"],
            "SKU": ["SKU-001", "SKU-001", "SKU-002"],
            "Category": ["KATEGORI A", "KATEGORI A", "KATEGORI B"],
            "SalesQty": [100, 150, 200]
        })
        # Konversi ke byte Excel
        template_bytes = df_to_excel_bytes(template_df)

        st.download_button(
            label="📥 Unduh Template Excel",
            data=template_bytes,
            file_name="template_forecast.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    
    uploaded_file = st.file_uploader(
        "Unggah file penjualan historis Anda",
        type=["xlsx", "csv"],
        label_visibility="collapsed" # Menyembunyikan label agar lebih rapi
    )

# --- 4. Alur Utama Aplikasi ---
if uploaded_file:
    df_history = load_data(uploaded_file, is_exog=False)

    if df_history is not None:
        # Panggil fungsi filter dari data_handler.py di dalam sidebar
        with st.sidebar:
            st.divider()
            filtered_df, horizon, exog_file = display_filters(df_history)
        
        # Muat dan gabungkan data eksogen jika diunggah
        df_exog = load_data(exog_file, is_exog=True)
        merged_df = merge_exog_data(filtered_df, df_exog)

        # --- Tampilan Tab ---
        tab1, tab2, tab3 = st.tabs([
            "🩺 Data Health & Insights",
            "⚙️ Forecast Studio & Execution",
            "📊 Results & Analytics"
        ])

        # --- Konten TAB 1 ---
        with tab1:
            st.header("Analisis Kesehatan dan Kualitas Data")
            col1, col2 = st.columns(2)
            with col1:
                st.subheader("Forecastability Score (CV)")
                df_forecastability = calculate_forecastability(merged_df)
                st.dataframe(df_forecastability, use_container_width=True)
            
            with col2:
                st.subheader("Deteksi Outlier (IQR)")
                df_outliers = detect_outliers(merged_df)
                st.metric("Jumlah SKU dengan Outlier", value=f"{df_outliers['SKU'].nunique()} SKU")
                if not df_outliers.empty:
                    st.warning("Ditemukan potensi outlier pada SKU berikut:")
                    st.dataframe(df_outliers[['SKU', 'Date', 'SalesQty']], use_container_width=True)

            st.divider()
            st.subheader("Penanganan Outlier")
            if not df_outliers.empty:
                handling_method = st.selectbox(
                    "Pilih metode penanganan outlier:",
                    ['None', 'Capping (Winsorization)', 'Interpolasi Linear'],
                    help="Pilih cara untuk menangani nilai data yang tidak normal sebelum forecasting."
                )
                cleaned_df = handle_outliers(merged_df, df_outliers, handling_method)
                
                st.subheader("Visualisasi Outlier & Hasil Penanganan")
                sku_to_plot = st.selectbox("Pilih SKU untuk melihat grafik", options=df_outliers['SKU'].unique())
                fig = plot_history_with_outliers(cleaned_df, df_outliers, sku_to_plot)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.success("✅ Tidak ditemukan outlier pada data yang Anda filter.")
                cleaned_df = merged_df.copy()

        # --- Konten TAB 2 ---
        with tab2:
            st.header("Eksekusi Proses Peramalan")
            with st.expander("📝 **Pre-flight Check** - Tinjau Konfigurasi Anda", expanded=True):
                st.metric("Horizon Forecast", f"{horizon} Bulan")
                st.metric("Total SKU untuk di-Forecast", f"{cleaned_df['SKU'].nunique()} SKU")
                st.metric("Variabel Eksogen Digunakan?", "✔️ Ya" if df_exog is not None else "❌ Tidak")
            
            if st.button("✅ **Jalankan Forecast Sekarang**", type="primary", use_container_width=True):
                forecast_df, metadata_df = run_forecasting_pipeline(cleaned_df, horizon, df_exog)
                st.session_state.forecast_results = forecast_df
                st.session_state.metadata_results = metadata_df
                st.success("Proses peramalan selesai! Silakan lihat hasilnya di tab 'Results & Analytics'.")

        # --- Konten TAB 3 ---
        with tab3:
            st.header("Hasil dan Analisis Forecast")
            if st.session_state.forecast_results is not None and not st.session_state.forecast_results.empty:
                forecast_df = st.session_state.forecast_results
                metadata_df = st.session_state.metadata_results
                excel_bytes = to_excel(forecast_df, metadata_df)
                st.download_button(
                    label="📥 **Unduh Hasil Forecast ke Excel**", data=excel_bytes,
                    file_name=f"hasil_forecast_{pd.Timestamp.now().strftime('%Y%m%d')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True
                )
                st.divider()
                col1, col2 = st.columns(2)
                with col1:
                    st.subheader("Distribusi Model Juara")
                    model_dist = metadata_df['Champion_Model'].value_counts().reset_index()
                    fig_pie = px.pie(model_dist, names='Champion_Model', values='count', title='Persentase Model yang Digunakan')
                    st.plotly_chart(fig_pie, use_container_width=True)
                with col2:
                    st.subheader("Tabel Metadata")
                    st.dataframe(metadata_df, use_container_width=True)
                
                st.divider()
                st.subheader("Analisis Drill-Down per SKU")
                
                # Filter Kategori
                all_categories = sorted(forecast_df['Category'].unique())
                selected_category = st.selectbox(
                    "Pilih Kategori untuk analisis",
                    options=all_categories
                )

                # Filter SKU berdasarkan Kategori yang dipilih
                skus_in_category = sorted(
                    forecast_df[forecast_df['Category'] == selected_category]['SKU'].unique()
                )
                sku_to_drill = st.selectbox(
                    "Pilih SKU untuk analisis detail",
                    options=skus_in_category
                )
                
                if sku_to_drill:
                    history_to_plot = cleaned_df[cleaned_df['SKU'] == sku_to_drill]
                    forecast_to_plot = forecast_df[forecast_df['SKU'] == sku_to_drill]
                    
                    fig_drill = go.Figure()
                    fig_drill.add_trace(go.Scatter(x=history_to_plot['Date'], y=history_to_plot['SalesQty'], mode='lines+markers', name='History'))
                    fig_drill.add_trace(go.Scatter(x=forecast_to_plot['Date'], y=forecast_to_plot['ForecastQty'], mode='lines+markers', name='Forecast', line=dict(dash='dash')))
                    fig_drill.update_layout(title=f"History vs. Forecast untuk {sku_to_drill}", template="plotly_white")
                    st.plotly_chart(fig_drill, use_container_width=True)

                st.subheader("Tabel Hasil Forecast")
                st.dataframe(forecast_df, use_container_width=True)
            else:
                st.info("Jalankan proses peramalan di tab 'Forecast Studio & Execution' untuk melihat hasilnya di sini.")
else:
    # Tampilan awal jika belum ada file yang diunggah
    st.info("Selamat datang! Silakan mulai dengan mengunggah data historis Anda melalui panel di sebelah kiri.")