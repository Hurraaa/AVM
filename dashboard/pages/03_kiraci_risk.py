"""Kiraci Risk Analizi Sayfasi."""

import streamlit as st
import pandas as pd

from dashboard.components.sidebar import render_sidebar
from dashboard.components.charts import risk_heatmap
from src.utils.formatting import format_tl

st.set_page_config(page_title="Kiraci Risk", layout="wide")
st.title("Kiraci Risk Analizi")

filters = render_sidebar()

try:
    from src.churn_prediction.model import ChurnModel
    from src.churn_prediction.evaluate import evaluate_churn_model

    # Model calistir
    model = ChurnModel()
    model.train()
    risk_df = model.predict_risk_scores()

    # Filtrele
    if filters["categories"]:
        risk_df = risk_df[risk_df["category"].isin(filters["categories"])]

    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("Risk Haritasi")
        fig = risk_heatmap(risk_df)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Model Metrikleri")
        try:
            metrics = evaluate_churn_model(model)
            st.metric("ROC-AUC", f"{metrics['roc_auc']:.3f}")
            st.metric("Precision", f"{metrics['precision']:.3f}")
            st.metric("Recall", f"{metrics['recall']:.3f}")
            st.metric("F1 Score", f"{metrics['f1']:.3f}")
        except Exception:
            st.info("Metrikler hesaplanamadi.")

    # Sirlanabilir tablo
    st.markdown("---")
    st.subheader("Kiraci Risk Tablosu")

    sort_col = st.selectbox("Siralama", ["risk_score", "tenant_name", "category"], index=0)
    sort_asc = st.checkbox("Artan siralama", value=False)

    display_df = risk_df.sort_values(sort_col, ascending=sort_asc)
    st.dataframe(
        display_df[["tenant_name", "category", "risk_score", "top_risk_factors"]].rename(columns={
            "tenant_name": "Kiraci",
            "category": "Kategori",
            "risk_score": "Risk Skoru",
            "top_risk_factors": "Risk Faktorleri",
        }),
        use_container_width=True,
        hide_index=True,
    )

    # Kiraci detayi
    st.markdown("---")
    st.subheader("Kiraci Detayi")
    if not risk_df.empty:
        selected_tenant = st.selectbox(
            "Kiraci Secin",
            risk_df["tenant_name"].tolist(),
        )
        tenant_row = risk_df[risk_df["tenant_name"] == selected_tenant].iloc[0]

        col1, col2, col3 = st.columns(3)
        col1.metric("Risk Skoru", f"{tenant_row['risk_score']:.0f}/100")
        col2.metric("Kategori", tenant_row["category"])
        col3.write(f"**Risk Faktorleri:** {tenant_row['top_risk_factors']}")

        # SHAP aciklamasi
        try:
            shap_df = model.explain_tenant(tenant_row["tenant_id"])
            st.subheader("SHAP Ozellik Etkisi")
            top_10 = shap_df.head(10)
            st.bar_chart(top_10.set_index("feature")["shap_value"])
        except Exception:
            pass

        # Aksiyon onerileri
        score = tenant_row["risk_score"]
        st.subheader("Onerilen Aksiyonlar")
        if score > 70:
            st.error("YUKSEK RISK - Acil aksiyon gerekli")
            st.markdown("""
            - Kiraciya yenileme gorusmesi icin randevu alin
            - Kira yeniden yapilandirma teklifi hazirlayin
            - Yedek kiraci arastirmasina baslayin
            """)
        elif score > 40:
            st.warning("ORTA RISK - Yakin takip")
            st.markdown("""
            - Aylik performans gorusmesi planlayin
            - Destek programlari hakkinda bilgilendirin
            """)
        else:
            st.success("DUSUK RISK - Normal takip")

except Exception as e:
    st.error(f"Hata: {e}")
    st.info("Lutfen once 'make seed' komutunu calistirin.")
