import pandas as pd
import streamlit as st

# Daftar kolom wajib yang harus ada di dalam file historis.
REQUIRED_COLUMNS_HISTORY = ['Date', 'SKU', 'Category', 'SalesQty']

@st.cache_data
def load_data(uploaded_file, is_exog=False):
    """
    Membaca file data (Excel/CSV), melakukan validasi kolom dasar,
    dan mengonversi kolom tanggal.
    """
    if uploaded_file is None:
        return None
        
    try:
        # Mengecek ekstensi file untuk menentukan cara membacanya.
        if uploaded_file.name.endswith('.xlsx'):
            df = pd.read_excel(uploaded_file, engine='openpyxl')
        elif uploaded_file.name.endswith('.csv'):
            df = pd.read_csv(uploaded_file)
        else:
            st.error("Format file tidak didukung. Harap unggah file .xlsx atau .csv")
            return None

        # --- Validasi Kolom ---
        if not is_exog:
            missing_cols = [col for col in REQUIRED_COLUMNS_HISTORY if col not in df.columns]
            if missing_cols:
                st.error(f"Kolom historis berikut tidak ditemukan: {', '.join(missing_cols)}")
                return None
        else:
            if not all(col in df.columns for col in ['Date', 'SKU']) or len(df.columns) < 3:
                st.error("File variabel eksogen harus memiliki kolom 'Date', 'SKU', dan minimal satu kolom flag (misal: 'PromoFlag').")
                return None

        # --- Pra-pemrosesan Data ---
        df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
        if df['Date'].isnull().any():
            st.warning("Beberapa baris memiliki format tanggal yang tidak valid dan akan diabaikan.")
            df.dropna(subset=['Date'], inplace=True)

        return df

    except Exception as e:
        st.error(f"Terjadi kesalahan saat memuat data: {e}")
        return None

def merge_exog_data(df_history, df_exog):
    """
    Menggabungkan dataframe historis dengan dataframe variabel eksogen.
    """
    if df_exog is None:
        return df_history
    
    df_merged = pd.merge(df_history, df_exog, on=['Date', 'SKU'], how='left')
    
    flag_columns = [col for col in df_exog.columns if col not in ['Date', 'SKU']]
    for col in flag_columns:
        df_merged[col] = df_merged[col].fillna(0)
    
    st.success(f"✅ Data variabel eksogen berhasil digabungkan!")
    return df_merged

def display_filters(df):
    """
    Menampilkan semua widget filter di sidebar Streamlit dan mengembalikan
    dataframe yang sudah difilter beserta nilai horizon.
    """
    st.header("⚙️ Konfigurasi")
    st.subheader("2. Unggah Variabel Eksternal (Opsional)")
    exog_file = st.file_uploader(
        "Unggah file flag Promo / Festive",
        type=["xlsx", "csv"],
        help="File ini harus berisi kolom 'Date', 'SKU', dan kolom flag lainnya (misal: 'PromoFlag')."
    )
    st.divider()

    st.header("⚙️ Parameter & Filter")
    
    # --- PERUBAHAN: Ganti st.slider menjadi st.number_input ---
    horizon = st.number_input(
        "Pilih Horizon Forecast (Bulan)",
        min_value=1,
        max_value=12,
        value=6, # Nilai default
        step=1,
        help="Tentukan berapa bulan ke depan Anda ingin melakukan forecast (1-12 bulan)."
    )
    st.divider()

    st.subheader("Filter Data")
    all_categories = sorted(df['Category'].unique())
    selected_categories = st.multiselect(
        "Pilih Kategori", options=['All'] + all_categories, default='All',
        help="Pilih satu atau lebih kategori untuk diforecast. Pilih 'All' untuk semua kategori."
    )

    if 'All' in selected_categories:
        category_filtered_df = df.copy()
    else:
        category_filtered_df = df[df['Category'].isin(selected_categories)]

    all_skus = sorted(category_filtered_df['SKU'].unique())
    selected_skus = st.multiselect(
        "Pilih SKU", options=['All'] + all_skus, default='All',
        help="Pilih satu atau lebih SKU spesifik. Pilihan di sini disesuaikan dengan Kategori yang Anda pilih."
    )

    if 'All' in selected_skus:
        final_filtered_df = category_filtered_df.copy()
    else:
        final_filtered_df = category_filtered_df[category_filtered_df['SKU'].isin(selected_skus)]

    st.divider()
    st.info(f"💡 **{len(final_filtered_df['SKU'].unique())} SKU** terpilih untuk dianalisis.")

    return final_filtered_df, horizon, exog_file