"""Benchmark Karsilastirma Sayfasi."""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from dashboard.components.sidebar import render_sidebar
from src.benchmarks.comparison import compare_with_market, overall_score
from src.utils.formatting import format_tl

st.set_page_config(page_title="Benchmark", layout="wide")
st.title("Pazar Benchmark Karsilastirmasi")

filters = render_sidebar()

try:
    comparison = compare_with_market(filters["end_month"])
    score = overall_score(comparison)

    # Genel skor
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Genel Degerlendirme", score["label"])
    col2.metric("Skor", f"{score['score']:.1f}/3.0")
    col3.metric("Iyi Kategoriler", f"{score['green_count']}")
    col4.metric("Iyilestirme Gereken", f"{score['red_count']}")

    st.markdown("---")

    # Kategori karsilastirma tablosu
    st.subheader("Kategori Bazli Karsilastirma")

    display_df = comparison[[
        "category", "tenant_count", "revenue_per_sqm", "avg_revenue_per_sqm",
        "revenue_sqm_status", "rent_per_sqm", "avg_rent_per_sqm", "rent_sqm_status",
    ]].copy()

    # Trafik isigi emoji
    status_emoji = {"green": "🟢", "yellow": "🟡", "red": "🔴", "neutral": "⚪"}
    display_df["revenue_sqm_status"] = display_df["revenue_sqm_status"].map(status_emoji)
    display_df["rent_sqm_status"] = display_df["rent_sqm_status"].map(status_emoji)
    display_df["revenue_per_sqm"] = display_df["revenue_per_sqm"].apply(lambda x: format_tl(x))
    display_df["avg_revenue_per_sqm"] = display_df["avg_revenue_per_sqm"].apply(lambda x: format_tl(x))
    display_df["rent_per_sqm"] = display_df["rent_per_sqm"].apply(lambda x: format_tl(x))
    display_df["avg_rent_per_sqm"] = display_df["avg_rent_per_sqm"].apply(lambda x: format_tl(x))

    display_df.columns = [
        "Kategori", "Kiraci Sayisi",
        "Bizim Ciro/m2", "Pazar Ciro/m2", "Durum",
        "Bizim Kira/m2", "Pazar Kira/m2", "Durum ",
    ]
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.markdown("---")

    col1, col2 = st.columns(2)

    with col1:
        # Ciro/m2 karsilastirma bar grafik
        bar_data = comparison[["category", "revenue_per_sqm", "avg_revenue_per_sqm"]].copy()
        bar_melted = pd.melt(
            bar_data, id_vars="category",
            value_vars=["revenue_per_sqm", "avg_revenue_per_sqm"],
            var_name="kaynak", value_name="deger",
        )
        bar_melted["kaynak"] = bar_melted["kaynak"].map({
            "revenue_per_sqm": "Bizim AVM",
            "avg_revenue_per_sqm": "Pazar Ortalamasi",
        })
        fig = px.bar(
            bar_melted, x="category", y="deger", color="kaynak",
            barmode="group",
            title="Kategori Bazli Ciro/m2 Karsilastirmasi",
            labels={"category": "Kategori", "deger": "TL/m2"},
        )
        fig.update_layout(template="plotly_white", height=400)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Radar grafik
        our_vals = comparison["revenue_per_sqm"].tolist()
        market_vals = comparison["avg_revenue_per_sqm"].tolist()
        cats = comparison["category"].tolist()

        # Normalize et (0-100 arasi)
        max_val = max(max(our_vals), max(market_vals)) if our_vals else 1
        our_norm = [v / max_val * 100 for v in our_vals]
        market_norm = [v / max_val * 100 for v in market_vals]

        fig = go.Figure()
        fig.add_trace(go.Scatterpolar(
            r=our_norm + [our_norm[0]],
            theta=cats + [cats[0]],
            fill="toself", name="Bizim AVM",
        ))
        fig.add_trace(go.Scatterpolar(
            r=market_norm + [market_norm[0]],
            theta=cats + [cats[0]],
            fill="toself", name="Pazar",
        ))
        fig.update_layout(
            polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
            title="Ciro/m2 Radar Karsilastirmasi",
            template="plotly_white", height=400,
        )
        st.plotly_chart(fig, use_container_width=True)

except Exception as e:
    st.error(f"Hata: {e}")
    st.info("Lutfen once 'make seed' komutunu calistirin.")
