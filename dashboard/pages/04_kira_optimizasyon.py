"""Kira Optimizasyon Sayfasi."""

import streamlit as st
import pandas as pd

from dashboard.components.sidebar import render_sidebar
from dashboard.components.charts import monte_carlo_chart
from src.rent_optimization.optimizer import optimize_all_tenants, load_tenant_financials
from src.rent_optimization.scenarios import monte_carlo_simulation, scenario_summary
from src.utils.formatting import format_tl

st.set_page_config(page_title="Kira Optimizasyon", layout="wide")
st.title("Kira Optimizasyonu")

filters = render_sidebar()

try:
    # Tum kiracilarin optimizasyonu
    opt_df = optimize_all_tenants()

    if filters["categories"]:
        opt_df = opt_df[opt_df["category"].isin(filters["categories"])]

    # Ozet metrikler
    col1, col2, col3 = st.columns(3)
    total_current = opt_df["current_effective_rent"].sum()
    total_optimized = opt_df["expected_blended_income"].sum()
    improvement = (total_optimized - total_current) / total_current if total_current > 0 else 0

    col1.metric("Mevcut Toplam Kira", format_tl(total_current))
    col2.metric("Optimize Toplam Kira", format_tl(total_optimized))
    col3.metric("Beklenen Degisim", f"%{improvement*100:+.1f}")

    st.markdown("---")

    # Kiraci bazli tablo
    st.subheader("Kiraci Bazli Kira Optimizasyonu")
    display_df = opt_df[[
        "name", "category", "avg_revenue",
        "current_effective_rent", "expected_blended_income",
        "income_change_pct", "current_occupancy_ratio", "is_danger_zone",
    ]].copy()
    display_df["avg_revenue"] = display_df["avg_revenue"].apply(format_tl)
    display_df["current_effective_rent"] = display_df["current_effective_rent"].apply(format_tl)
    display_df["expected_blended_income"] = display_df["expected_blended_income"].apply(format_tl)
    display_df["income_change_pct"] = display_df["income_change_pct"].apply(lambda x: f"%{x*100:+.1f}")
    display_df["current_occupancy_ratio"] = display_df["current_occupancy_ratio"].apply(lambda x: f"%{x*100:.1f}")

    display_df.columns = [
        "Kiraci", "Kategori", "Ort. Ciro",
        "Mevcut Kira", "Onerilen Kira",
        "Degisim", "Kira/Ciro", "Tehlike",
    ]
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    # Tek kiraci detay + Monte Carlo
    st.markdown("---")
    st.subheader("Kiraci Detay & Senaryo Analizi")

    tenant_names = opt_df["name"].tolist()
    selected = st.selectbox("Kiraci Secin", tenant_names)
    tenant = opt_df[opt_df["name"] == selected].iloc[0]

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Mevcut Yapi:**")
        st.write(f"- Sabit Kira: {format_tl(tenant['current_fixed_rent'])}")
        st.write(f"- Ciro Payi: %{tenant['current_share_pct']*100:.1f}")
        st.write(f"- Efektif Kira: {format_tl(tenant['current_effective_rent'])}")

        st.markdown("**Onerilen Yapi:**")
        st.write(f"- Sabit Kira: {format_tl(tenant['recommended_fixed_rent'])}")
        st.write(f"- Ciro Payi: %{tenant['recommended_share_pct']*100:.1f}")
        st.write(f"- Esik Ciro: {format_tl(tenant['revenue_threshold'])}")

    with col2:
        # Senaryo slider'lari
        revenue_change = st.slider("Ciro Degisimi (%)", -50, 50, 0, 5) / 100
        inflation = st.slider("Enflasyon (%)", 0, 100, 40, 5) / 100

        mc_df = monte_carlo_simulation(
            avg_revenue=tenant["avg_revenue"],
            current_fixed=tenant["current_fixed_rent"],
            current_share_pct=tenant["current_share_pct"],
        )
        summary = scenario_summary(mc_df)

        st.metric("Monte Carlo Ort. Iyilesme", f"%{summary['avg_improvement_pct']*100:+.1f}")

    # Monte Carlo grafigi
    fig = monte_carlo_chart(mc_df)
    st.plotly_chart(fig, use_container_width=True)

except Exception as e:
    st.error(f"Hata: {e}")
    st.info("Lutfen once 'make seed' komutunu calistirin.")
