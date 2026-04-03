"""Pazar benchmark karsilastirmasi."""

import pandas as pd
from src.database.connection import get_engine
from src.benchmarks.kpi_calculator import category_kpis


def load_benchmarks(year: int = None) -> pd.DataFrame:
    engine = get_engine()
    if year is None:
        result = pd.read_sql("SELECT MAX(year) as y FROM market_benchmarks", engine)
        year = int(result["y"].iloc[0])
    return pd.read_sql(
        "SELECT * FROM market_benchmarks WHERE year = ?",
        engine,
        params=[year],
    )


def compare_with_market(year_month: str = None) -> pd.DataFrame:
    """AVM KPI'larini pazar ortalamasi ile karsilastir."""
    our_kpis = category_kpis(year_month)

    if year_month:
        year = int(year_month[:4])
    else:
        year = None
    benchmarks = load_benchmarks(year)

    merged = our_kpis.merge(benchmarks, on="category", how="left")

    # Trafik isigi: yesil (>%10 ustu), sari (+-10%), kirmizi (>%10 alti)
    def traffic_light(our_val, market_val):
        if market_val is None or market_val == 0:
            return "neutral"
        ratio = our_val / market_val
        if ratio > 1.10:
            return "green"
        elif ratio > 0.90:
            return "yellow"
        return "red"

    merged["rent_sqm_status"] = merged.apply(
        lambda r: traffic_light(r["rent_per_sqm"], r.get("avg_rent_per_sqm", 0)), axis=1
    )
    merged["revenue_sqm_status"] = merged.apply(
        lambda r: traffic_light(r["revenue_per_sqm"], r.get("avg_revenue_per_sqm", 0)), axis=1
    )

    return merged


def overall_score(comparison_df: pd.DataFrame) -> dict:
    """Genel benchmark skoru."""
    status_map = {"green": 3, "yellow": 2, "red": 1, "neutral": 2}

    rent_scores = comparison_df["rent_sqm_status"].map(status_map)
    rev_scores = comparison_df["revenue_sqm_status"].map(status_map)

    avg_score = (rent_scores.mean() + rev_scores.mean()) / 2

    if avg_score > 2.5:
        overall = "Pazar Ortalamasinin Ustunde"
        color = "green"
    elif avg_score > 1.8:
        overall = "Pazar Ortalamasinda"
        color = "yellow"
    else:
        overall = "Pazar Ortalamasinin Altinda"
        color = "red"

    return {
        "score": round(avg_score, 2),
        "label": overall,
        "color": color,
        "green_count": (comparison_df["rent_sqm_status"] == "green").sum() + (comparison_df["revenue_sqm_status"] == "green").sum(),
        "yellow_count": (comparison_df["rent_sqm_status"] == "yellow").sum() + (comparison_df["revenue_sqm_status"] == "yellow").sum(),
        "red_count": (comparison_df["rent_sqm_status"] == "red").sum() + (comparison_df["revenue_sqm_status"] == "red").sum(),
    }
