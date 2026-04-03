"""Paylasimli sidebar filtreleri."""

import streamlit as st
import pandas as pd
from src.database.connection import get_engine
from config.settings import CATEGORIES


def render_sidebar() -> dict:
    """Sidebar filtrelerini render et ve secili degerleri dondur."""
    st.sidebar.title("AVM Gelir Optimizasyonu")
    st.sidebar.markdown("---")

    engine = get_engine()

    # Tarih araligi
    months = pd.read_sql(
        "SELECT DISTINCT year_month FROM monthly_revenue ORDER BY year_month",
        engine,
    )["year_month"].tolist()

    if months:
        col1, col2 = st.sidebar.columns(2)
        start_month = col1.selectbox("Baslangic", months, index=max(0, len(months) - 12))
        end_month = col2.selectbox("Bitis", months, index=len(months) - 1)
    else:
        start_month, end_month = None, None

    # Kategori filtresi
    selected_categories = st.sidebar.multiselect(
        "Kategoriler",
        CATEGORIES,
        default=CATEGORIES,
    )

    # Kat filtresi
    selected_floors = st.sidebar.multiselect(
        "Katlar",
        [0, 1, 2, 3],
        default=[0, 1, 2, 3],
        format_func=lambda x: f"Kat {x}" if x > 0 else "Zemin Kat",
    )

    st.sidebar.markdown("---")
    st.sidebar.caption("AVM AI Platform v1.0")

    return {
        "start_month": start_month,
        "end_month": end_month,
        "categories": selected_categories,
        "floors": selected_floors,
    }
