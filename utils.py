import pandas as pd
from io import BytesIO
import pandas as pd
from io import BytesIO

def df_to_excel_bytes(df):
    """Mengonversi DataFrame menjadi byte Excel untuk diunduh."""
    output = BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, index=False, sheet_name='Sheet1')
    processed_data = output.getvalue()
    return processed_data

# ... fungsi to_excel yang sudah ada sebelumnya tetap di sini ...

def to_excel(forecast_df, metadata_df):
    """
    Mengonversi dua dataframe menjadi satu file Excel dengan dua sheet terpisah.
    Fungsi ini menangani file di dalam memori untuk efisiensi.

    Args:
        forecast_df (pd.DataFrame): Dataframe hasil forecast.
        metadata_df (pd.DataFrame): Dataframe metadata hasil proses.

    Returns:
        bytes: Objek byte dari file Excel yang siap untuk diunduh.
    """
    # Buat buffer di memori untuk menyimpan file Excel
    output = BytesIO()

    # Gunakan pandas ExcelWriter untuk menulis ke buffer tersebut
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        # Tulis setiap dataframe ke sheet yang berbeda
        metadata_df.to_excel(writer, sheet_name='meta_data', index=False)
        forecast_df.to_excel(writer, sheet_name='forecast_result', index=False)

        # Akses worksheet object dari xlsxwriter
        worksheet_meta = writer.sheets['meta_data']
        worksheet_forecast = writer.sheets['forecast_result']

        # --- PERBAIKAN LOGIKA AUTO-FIT KOLOM ---
        # Fungsi helper untuk menghitung dan mengatur lebar kolom
        def auto_fit_columns(dataframe, worksheet):
            # Lakukan perulangan pada kolom dataframe, bukan worksheet
            for idx, col in enumerate(dataframe.columns):
                series = dataframe[col]
                # Hitung panjang maksimum antara header dan data di kolom
                max_len = max(
                    series.astype(str).map(len).max(),
                    len(str(series.name))
                ) + 2  # Tambahkan sedikit padding
                # Terapkan lebar kolom menggunakan set_column
                worksheet.set_column(idx, idx, max_len)

        # Terapkan fungsi auto-fit ke kedua sheet
        auto_fit_columns(metadata_df, worksheet_meta)
        auto_fit_columns(forecast_df, worksheet_forecast)

    # Ambil nilai byte dari buffer
    processed_data = output.getvalue()
    return processed_data