"""Genel Bakis - Yonetici Ozet Sayfasi."""

import streamlit as st
import pandas as pd

from dashboard.components.sidebar import render_sidebar
from dashboard.components.kpi_cards import render_kpi_row
from dashboard.components.charts import revenue_trend_chart, category_pie_chart
from src.benchmarks.kpi_calculator import calculate_kpis, category_kpis, monthly_trend
from src.utils.formatting import format_tl

st.set_page_config(page_title="Genel Bakis", layout="wide")
st.title("Genel Bakis")

filters = render_sidebar()

try:
    kpis = calculate_kpis(filters["end_month"])
    render_kpi_row(kpis)

    st.markdown("---")

    col1, col2 = st.columns([2, 1])

    with col1:
        trend = monthly_trend()
        if filters["start_month"] and filters["end_month"]:
            trend = trend[
                (trend["year_month"] >= filters["start_month"])
                & (trend["year_month"] <= filters["end_month"])
            ]

        # Tahmin verisi varsa overlay
        try:
            from src.revenue_forecast.model import run_forecast
            forecast_df = run_forecast()
            agg_forecast = forecast_df.groupby("year_month").agg(
                predicted_revenue=("predicted_revenue", "sum"),
                lower_bound=("lower_bound", "sum"),
                upper_bound=("upper_bound", "sum"),
            ).reset_index()
            fig = revenue_trend_chart(trend, agg_forecast)
        except Exception:
            fig = revenue_trend_chart(trend)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        cat_df = category_kpis(filters["end_month"])
        if filters["categories"]:
            cat_df = cat_df[cat_df["category"].isin(filters["categories"])]
        fig = category_pie_chart(cat_df)
        st.plotly_chart(fig, use_container_width=True)

    # Riskli kiracilarin uyarisi
    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("En Riskli Kiracilari")
        try:
            from src.churn_prediction.model import ChurnModel
            model = ChurnModel()
            model.train()
            risk_df = model.predict_risk_scores()
            top_risk = risk_df.nlargest(5, "risk_score")
            for _, row in top_risk.iterrows():
                score = row["risk_score"]
                color = "red" if score > 70 else "orange" if score > 40 else "green"
                st.markdown(
                    f":{color}_circle: **{row['tenant_name']}** ({row['category']}) - "
                    f"Risk: **{score:.0f}/100** | {row.get('top_risk_factors', '')}"
                )
        except Exception:
            st.info("Churn modeli henuz calistirilmadi.")

    with col2:
        st.subheader("AI Insights")
        insights = []
        if kpis["revenue_change_pct"] > 0.05:
            insights.append(f"Ciro gecen aya gore **%{kpis['revenue_change_pct']*100:.1f}** artti.")
        elif kpis["revenue_change_pct"] < -0.05:
            insights.append(f"Ciro gecen aya gore **%{abs(kpis['revenue_change_pct'])*100:.1f}** dustu.")

        if kpis["occupancy_rate"] < 0.90:
            insights.append(f"Doluluk orani **%{kpis['occupancy_rate']*100:.0f}** - bos alanlar gelir kaybi olusturuyor.")

        if kpis["total_visitors"] > 0:
            rpv = kpis["revenue_per_visitor"]
            insights.append(f"Ziyaretci basina ciro: **{format_tl(rpv)}**")

        if not insights:
            insights.append("Tum metrikler normal seviyelerde.")

        for insight in insights:
            st.markdown(f"- {insight}")

except Exception as e:
    st.error(f"Veri yuklenemedi: {e}")
    st.info("Lutfen once 'make seed' komutunu calistirin: `python -m src.database.seed`")
