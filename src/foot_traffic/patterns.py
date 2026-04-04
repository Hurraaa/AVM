"""Yaya trafigi pattern tespiti - saatlik/gunluk/haftalik."""

import pandas as pd
import numpy as np

from src.database.connection import get_engine


def hourly_weekly_heatmap() -> pd.DataFrame:
    """Saat x gun-of-week ortalama trafik isisi haritasi icin veri."""
    engine = get_engine()
    query = """
    SELECT
        CAST(strftime('%w', date) AS INTEGER) as day_of_week,
        hour,
        AVG(visitor_count) as avg_visitors
    FROM foot_traffic
    GROUP BY day_of_week, hour
    ORDER BY day_of_week, hour
    """
    df = pd.read_sql(query, engine)
    # SQLite %w: 0=Pazar -> Turk formati: 0=Pazartesi
    day_map = {0: "Pazar", 1: "Pazartesi", 2: "Sali", 3: "Carsamba",
               4: "Persembe", 5: "Cuma", 6: "Cumartesi"}
    df["day_name"] = df["day_of_week"].map(day_map)
    return df


def daily_trend() -> pd.DataFrame:
    """Gunluk toplam ziyaretci trendi."""
    engine = get_engine()
    query = """
    SELECT
        date,
        SUM(visitor_count) as total_visitors
    FROM foot_traffic
    GROUP BY date
    ORDER BY date
    """
    return pd.read_sql(query, engine)


def peak_hours() -> pd.DataFrame:
    """En yogun saatler."""
    engine = get_engine()
    query = """
    SELECT
        hour,
        AVG(visitor_count) as avg_visitors,
        SUM(visitor_count) as total_visitors
    FROM foot_traffic
    GROUP BY hour
    ORDER BY avg_visitors DESC
    """
    return pd.read_sql(query, engine)


def weekend_vs_weekday() -> dict:
    """Hafta ici vs hafta sonu karsilastirmasi."""
    engine = get_engine()
    query = """
    SELECT
        CASE
            WHEN CAST(strftime('%w', date) AS INTEGER) IN (0, 6) THEN 'weekend'
            ELSE 'weekday'
        END as period,
        AVG(visitor_count) as avg_visitors_per_hour,
        SUM(visitor_count) as total_visitors
    FROM foot_traffic
    GROUP BY period
    """
    df = pd.read_sql(query, engine)
    result = {}
    for _, row in df.iterrows():
        result[row["period"]] = {
            "avg_per_hour": row["avg_visitors_per_hour"],
            "total": row["total_visitors"],
        }
    return result
