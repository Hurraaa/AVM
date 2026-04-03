"""Yaya Trafigi Analiz Sayfasi."""

import streamlit as st
import pandas as pd
import plotly.express as px

from dashboard.components.sidebar import render_sidebar
from dashboard.components.charts import traffic_heatmap
from src.foot_traffic.analysis import (
    traffic_revenue_correlation, entrance_breakdown, revenue_per_visitor,
)
from src.foot_traffic.patterns import (
    hourly_weekly_heatmap, daily_trend, peak_hours, weekend_vs_weekday,
)
from src.utils.formatting import format_tl

st.set_page_config(page_title="Yaya Trafigi", layout="wide")
st.title("Yaya Trafigi Analizi")

filters = render_sidebar()

try:
    # KPI'lar
    wknd = weekend_vs_weekday()
    corr = traffic_revenue_correlation()

    col1, col2, col3 = st.columns(3)
    col1.metric("Trafik-Ciro Korelasyonu", f"{corr['pearson_r']:.3f}")
    if "weekday" in wknd:
        col2.metric("Hafta Ici Ort./Saat", f"{wknd['weekday']['avg_per_hour']:,.0f}")
    if "weekend" in wknd:
        col3.metric("Hafta Sonu Ort./Saat", f"{wknd['weekend']['avg_per_hour']:,.0f}")

    st.markdown("---")

    col1, col2 = st.columns(2)

    with col1:
        # Isisi haritasi
        heatmap_data = hourly_weekly_heatmap()
        fig = traffic_heatmap(heatmap_data)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Giris bazli dagilim
        entrance_df = entrance_breakdown()
        fig = px.bar(
            entrance_df, x="entrance_id", y="total_visitors",
            title="Giris Bazli Toplam Trafik",
            color="entrance_id",
            text=entrance_df["share_pct"].apply(lambda x: f"%{x*100:.1f}"),
        )
        fig.update_layout(template="plotly_white", height=400, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    col1, col2 = st.columns(2)

    with col1:
        # Gunluk trend
        daily = daily_trend()
        fig = px.line(
            daily, x="date", y="total_visitors",
            title="Gunluk Ziyaretci Trendi",
        )
        fig.update_layout(template="plotly_white", height=350)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Ziyaretci basina ciro
        rpv = revenue_per_visitor()
        fig = px.line(
            rpv, x="year_month", y="revenue_per_visitor",
            title="Aylik Ziyaretci Basina Ciro",
        )
        fig.update_layout(template="plotly_white", height=350)
        st.plotly_chart(fig, use_container_width=True)

    # Trafik-Ciro scatter
    st.markdown("---")
    st.subheader("Trafik-Ciro Iliskisi")
    corr_data = corr["data"]
    if len(corr_data) > 0:
        fig = px.scatter(
            corr_data, x="total_visitors", y="total_revenue",
            trendline="ols",
            title=f"Aylik Trafik vs Ciro (r={corr['pearson_r']:.3f}, p={corr['p_value']:.4f})",
            labels={"total_visitors": "Toplam Ziyaretci", "total_revenue": "Toplam Ciro (TL)"},
        )
        fig.update_layout(template="plotly_white", height=400)
        st.plotly_chart(fig, use_container_width=True)

except Exception as e:
    st.error(f"Hata: {e}")
    st.info("Lutfen once 'make seed' komutunu calistirin.")
