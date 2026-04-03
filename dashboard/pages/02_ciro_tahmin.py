"""Ciro Tahmin Sayfasi."""

import streamlit as st
import pandas as pd

from dashboard.components.sidebar import render_sidebar
from dashboard.components.charts import revenue_trend_chart
from src.benchmarks.kpi_calculator import monthly_trend
from src.utils.formatting import format_tl

st.set_page_config(page_title="Ciro Tahmin", layout="wide")
st.title("Ciro Tahmini")

filters = render_sidebar()

try:
    from src.revenue_forecast.model import run_forecast, train_models, forecast
    from src.revenue_forecast.features import build_features
    from src.revenue_forecast.evaluate import run_evaluation

    # Kategori secimi
    selected_category = st.selectbox(
        "Kategori Secin",
        ["Tumu"] + (filters["categories"] or []),
    )

    col1, col2 = st.columns([3, 1])

    with col1:
        st.subheader("Tahmin Grafigi")
        trend = monthly_trend()

        # Model calistir
        forecast_df = run_forecast()

        if selected_category != "Tumu":
            forecast_df = forecast_df[forecast_df["category"] == selected_category]

        # Kategori/toplam bazli tahmin aggregation
        if len(forecast_df) > 0:
            agg_forecast = forecast_df.groupby("year_month").agg(
                predicted_revenue=("predicted_revenue", "sum"),
                lower_bound=("lower_bound", "sum"),
                upper_bound=("upper_bound", "sum"),
            ).reset_index()

            fig = revenue_trend_chart(trend, agg_forecast)
            st.plotly_chart(fig, use_container_width=True)

            # Tahmin tablosu
            st.subheader("6 Aylik Tahmin Detayi")
            display_df = agg_forecast.copy()
            display_df["predicted_revenue"] = display_df["predicted_revenue"].apply(format_tl)
            display_df["lower_bound"] = display_df["lower_bound"].apply(format_tl)
            display_df["upper_bound"] = display_df["upper_bound"].apply(format_tl)
            display_df.columns = ["Ay", "Tahmin", "Alt Sinir", "Ust Sinir"]
            st.dataframe(display_df, use_container_width=True, hide_index=True)
        else:
            fig = revenue_trend_chart(trend)
            st.plotly_chart(fig, use_container_width=True)
            st.warning("Yeterli veri bulunamadi.")

    with col2:
        st.subheader("Model Performansi")
        try:
            eval_df = run_evaluation()
            if selected_category != "Tumu":
                eval_df = eval_df[eval_df["category"] == selected_category]

            if len(eval_df) > 0:
                avg_mape = eval_df["mape"].mean()
                avg_rmse = eval_df["rmse"].mean() if "rmse" in eval_df.columns else 0
                avg_r2 = eval_df["r2"].mean() if "r2" in eval_df.columns else 0

                st.metric("MAPE", f"%{avg_mape:.1f}")
                if "rmse" in eval_df.columns:
                    st.metric("RMSE", format_tl(avg_rmse))
                if "r2" in eval_df.columns:
                    st.metric("R2 Score", f"{avg_r2:.3f}")

                if avg_mape < 15:
                    st.success("Model performansi iyi (MAPE < %15)")
                elif avg_mape < 25:
                    st.warning("Model performansi orta")
                else:
                    st.error("Model performansi dusuk")

                # Kategori bazli tablo
                st.markdown("---")
                st.caption("Kategori Bazli MAPE")
                st.dataframe(eval_df[["category", "mape"]].rename(
                    columns={"category": "Kategori", "mape": "MAPE (%)"}
                ), use_container_width=True, hide_index=True)
        except Exception as e:
            st.info(f"Model henuz degerlendirilmedi: {e}")

except Exception as e:
    st.error(f"Hata: {e}")
    st.info("Lutfen once 'make seed' komutunu calistirin.")
