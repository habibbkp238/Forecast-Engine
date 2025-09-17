import streamlit as st

def load_css():
    """Fungsi untuk memuat dan menyuntikkan CSS kustom."""
    css = """
    <style>
        /* Mengubah font utama */
        html, body, [class*="st-"] {
            font-family: 'Source Sans Pro', sans-serif;
        }

        /* Memberi efek kartu (card) pada kontainer utama */
        .main .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
            padding-left: 3rem;
            padding-right: 3rem;
        }

        /* Efek kartu pada expander */
        .st-emotion-cache-1h9usn1, .st-emotion-cache-p5msec {
            border: 1px solid #e6e6e6;
            border-radius: 10px;
            padding: 1rem;
            box-shadow: 0 4px 8px 0 rgba(0,0,0,0.1);
            transition: 0.3s;
        }
        .st-emotion-cache-1h9usn1:hover, .st-emotion-cache-p5msec:hover {
            box-shadow: 0 8px 16px 0 rgba(0,0,0,0.2);
        }

        /* Sidebar style */
        [data-testid="stSidebar"] {
            background-color: #ffffff;
            border-right: 2px solid #f0f2f6;
        }

        /* Tombol utama */
        .stButton>button {
            border-radius: 10px;
            border: 2px solid #0068c9;
            color: #0068c9;
            background-color: #ffffff;
            transition: 0.3s;
        }
        .stButton>button:hover {
            border-color: #004a8b;
            color: #ffffff;
            background-color: #0068c9;
        }
        .stButton>button:focus {
            border-color: #004a8b;
            color: #ffffff;
            background-color: #0068c9;
        }

        /* Style untuk st.metric */
        [data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid #e6e6e6;
            border-radius: 10px;
            padding: 15px;
            box-shadow: 0 4px 8px 0 rgba(0,0,0,0.1);
        }
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)