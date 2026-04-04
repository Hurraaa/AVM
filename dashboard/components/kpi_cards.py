"""Yeniden kullanilabilir KPI kart bilesenleri."""

import streamlit as st
from src.utils.formatting import format_tl, format_pct, format_delta


def render_kpi_card(label: str, value: str, delta: str = None, delta_direction: str = "neutral"):
    """Tek bir KPI karti render et."""
    if delta and delta_direction == "up":
        st.metric(label=label, value=value, delta=delta)
    elif delta and delta_direction == "down":
        st.metric(label=label, value=value, delta=delta, delta_color="inverse")
    else:
        st.metric(label=label, value=value, delta=delta)


def render_kpi_row(kpis: dict):
    """4 KPI kartini yan yana render et."""
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        rev_delta, rev_dir = format_delta(kpis["total_revenue"], kpis.get("prev_revenue", kpis["total_revenue"]))
        render_kpi_card(
            "Toplam Aylik Ciro",
            format_tl(kpis["total_revenue"]),
            rev_delta if kpis.get("prev_revenue") else None,
            rev_dir,
        )

    with col2:
        render_kpi_card(
            "Doluluk Orani",
            f"%{kpis['occupancy_rate'] * 100:.1f}",
        )

    with col3:
        render_kpi_card(
            "Ort. Kira/m\u00b2",
            format_tl(kpis["rent_per_sqm"]),
        )

    with col4:
        vis_delta, vis_dir = format_delta(
            kpis["total_visitors"],
            kpis.get("prev_visitors", kpis["total_visitors"]),
        )
        render_kpi_card(
            "Ziyaretci Sayisi",
            f"{kpis['total_visitors']:,.0f}",
            vis_delta if kpis.get("prev_visitors") else None,
            vis_dir,
        )
