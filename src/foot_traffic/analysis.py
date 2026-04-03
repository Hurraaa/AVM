"""Yaya trafigi - ciro korelasyon analizi."""

import pandas as pd
import numpy as np
from scipy import stats

from src.database.connection import get_engine


def load_traffic_data() -> pd.DataFrame:
    engine = get_engine()
    return pd.read_sql("SELECT * FROM foot_traffic", engine)


def load_monthly_traffic() -> pd.DataFrame:
    """Aylik toplam trafik."""
    engine = get_engine()
    query = """
    SELECT
        strftime('%Y-%m', date) as year_month,
        SUM(visitor_count) as total_visitors,
        entrance_id
    FROM foot_traffic
    GROUP BY strftime('%Y-%m', date), entrance_id
    """
    return pd.read_sql(query, engine)


def load_monthly_revenue_total() -> pd.DataFrame:
    engine = get_engine()
    query = """
    SELECT
        year_month,
        SUM(gross_revenue_tl) as total_revenue
    FROM monthly_revenue
    GROUP BY year_month
    """
    return pd.read_sql(query, engine)


def traffic_revenue_correlation() -> dict:
    """Aylik trafik-ciro korelasyonu hesapla."""
    traffic = load_monthly_traffic()
    traffic_monthly = traffic.groupby("year_month")["total_visitors"].sum().reset_index()

    revenue = load_monthly_revenue_total()

    merged = traffic_monthly.merge(revenue, on="year_month")
    if len(merged) < 3:
        return {"pearson_r": 0, "p_value": 1, "data": merged}

    r, p = stats.pearsonr(merged["total_visitors"], merged["total_revenue"])
    return {
        "pearson_r": round(r, 4),
        "p_value": round(p, 6),
        "data": merged,
    }


def entrance_breakdown() -> pd.DataFrame:
    """Giris bazli toplam trafik dagilimi."""
    traffic = load_monthly_traffic()
    total = traffic.groupby("entrance_id")["total_visitors"].sum().reset_index()
    grand_total = total["total_visitors"].sum()
    total["share_pct"] = total["total_visitors"] / grand_total
    return total.sort_values("total_visitors", ascending=False)


def revenue_per_visitor() -> pd.DataFrame:
    """Aylik ziyaretci basina ciro."""
    traffic = load_monthly_traffic()
    traffic_monthly = traffic.groupby("year_month")["total_visitors"].sum().reset_index()
    revenue = load_monthly_revenue_total()

    merged = traffic_monthly.merge(revenue, on="year_month")
    merged["revenue_per_visitor"] = merged["total_revenue"] / merged["total_visitors"]
    return merged
