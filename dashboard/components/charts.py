"""Yeniden kullanilabilir Plotly grafik bilesenleri."""

import plotly.express as px
import plotly.graph_objects as go
import pandas as pd


def revenue_trend_chart(df: pd.DataFrame, forecast_df: pd.DataFrame = None) -> go.Figure:
    """Ciro trend cizgi grafigi, opsiyonel tahmin overlay ile."""
    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=df["year_month"], y=df["total_revenue"],
        mode="lines+markers", name="Gerceklesen",
        line=dict(color="#1f77b4", width=2),
    ))

    if forecast_df is not None and len(forecast_df) > 0:
        fig.add_trace(go.Scatter(
            x=forecast_df["year_month"], y=forecast_df["predicted_revenue"],
            mode="lines+markers", name="Tahmin",
            line=dict(color="#ff7f0e", width=2, dash="dash"),
        ))
        if "lower_bound" in forecast_df.columns:
            fig.add_trace(go.Scatter(
                x=forecast_df["year_month"], y=forecast_df["upper_bound"],
                mode="lines", name="Ust Sinir",
                line=dict(width=0), showlegend=False,
            ))
            fig.add_trace(go.Scatter(
                x=forecast_df["year_month"], y=forecast_df["lower_bound"],
                mode="lines", name="Alt Sinir",
                line=dict(width=0), showlegend=False,
                fill="tonexty", fillcolor="rgba(255,127,14,0.15)",
            ))

    fig.update_layout(
        title="Aylik Ciro Trendi",
        xaxis_title="Ay", yaxis_title="Ciro (TL)",
        template="plotly_white", height=400,
    )
    return fig


def category_pie_chart(df: pd.DataFrame) -> go.Figure:
    """Kategori bazli ciro pasta grafigi."""
    fig = px.pie(
        df, values="total_revenue", names="category",
        title="Kategori Bazli Ciro Dagilimi",
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig.update_layout(height=400)
    return fig


def risk_heatmap(risk_df: pd.DataFrame) -> go.Figure:
    """Kiraci risk isisi haritasi."""
    if risk_df.empty:
        return go.Figure()

    pivot = risk_df.pivot_table(
        values="risk_score", index="category", columns="tenant_name",
        aggfunc="first",
    ).fillna(0)

    fig = go.Figure(data=go.Heatmap(
        z=pivot.values,
        x=pivot.columns.tolist(),
        y=pivot.index.tolist(),
        colorscale=[[0, "green"], [0.5, "yellow"], [1, "red"]],
        zmin=0, zmax=100,
        text=pivot.values.round(0).astype(int),
        texttemplate="%{text}",
    ))
    fig.update_layout(
        title="Kiraci Risk Haritasi",
        height=500, template="plotly_white",
    )
    return fig


def traffic_heatmap(df: pd.DataFrame) -> go.Figure:
    """Saat x gun isisi haritasi."""
    day_order = ["Pazartesi", "Sali", "Carsamba", "Persembe", "Cuma", "Cumartesi", "Pazar"]
    pivot = df.pivot_table(values="avg_visitors", index="day_name", columns="hour", aggfunc="first")
    pivot = pivot.reindex(day_order)

    fig = go.Figure(data=go.Heatmap(
        z=pivot.values,
        x=[f"{h}:00" for h in pivot.columns],
        y=pivot.index.tolist(),
        colorscale="YlOrRd",
    ))
    fig.update_layout(
        title="Saatlik Ziyaretci Yogunlugu",
        height=400, template="plotly_white",
    )
    return fig


def monte_carlo_chart(mc_df: pd.DataFrame) -> go.Figure:
    """Monte Carlo simulasyon dagilim grafigi."""
    fig = go.Figure()
    fig.add_trace(go.Histogram(
        x=mc_df["current_structure_income"],
        name="Mevcut Yapi", opacity=0.6,
        marker_color="#1f77b4",
    ))
    fig.add_trace(go.Histogram(
        x=mc_df["optimized_structure_income"],
        name="Optimize Yapi", opacity=0.6,
        marker_color="#2ca02c",
    ))
    fig.update_layout(
        title="Monte Carlo Simulasyonu - Kira Geliri Dagilimi",
        xaxis_title="Aylik Kira Geliri (TL)",
        yaxis_title="Frekans",
        barmode="overlay",
        template="plotly_white", height=400,
    )
    return fig


def benchmark_radar(our_kpis: dict, market_kpis: dict) -> go.Figure:
    """Radar grafik - AVM vs pazar karsilastirmasi."""
    categories = list(our_kpis.keys())
    our_vals = [our_kpis[c] for c in categories]
    market_vals = [market_kpis[c] for c in categories]

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=our_vals, theta=categories, fill="toself", name="Bizim AVM",
    ))
    fig.add_trace(go.Scatterpolar(
        r=market_vals, theta=categories, fill="toself", name="Pazar Ortalamasi",
    ))
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True)),
        title="AVM vs Pazar Karsilastirmasi",
        template="plotly_white", height=450,
    )
    return fig
