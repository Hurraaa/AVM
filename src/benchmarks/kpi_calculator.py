"""AVM KPI hesaplayici."""

import pandas as pd
from src.database.connection import get_engine


def calculate_kpis(year_month: str = None) -> dict:
    """AVM geneli KPI'lari hesapla."""
    engine = get_engine()

    # Son ay verisini al (belirtilmemisse)
    if year_month is None:
        result = pd.read_sql("SELECT MAX(year_month) as ym FROM monthly_revenue", engine)
        year_month = result["ym"].iloc[0]

    # Onceki ay
    y, m = int(year_month[:4]), int(year_month[5:7])
    if m == 1:
        prev_month = f"{y-1:04d}-12"
    else:
        prev_month = f"{y:04d}-{m-1:02d}"

    # Toplam ciro
    revenue_query = """
    SELECT
        year_month,
        SUM(gross_revenue_tl) as total_revenue,
        SUM(rent_collected_tl) as total_rent,
        COUNT(DISTINCT tenant_id) as active_tenants
    FROM monthly_revenue
    WHERE year_month IN (?, ?)
    GROUP BY year_month
    """
    rev_df = pd.read_sql(revenue_query, engine, params=[year_month, prev_month])

    current = rev_df[rev_df["year_month"] == year_month].iloc[0] if len(rev_df[rev_df["year_month"] == year_month]) > 0 else None
    previous = rev_df[rev_df["year_month"] == prev_month].iloc[0] if len(rev_df[rev_df["year_month"] == prev_month]) > 0 else None

    # Toplam kiraci sayisi ve doluluk orani
    tenant_query = """
    SELECT
        COUNT(*) as total_tenants,
        SUM(CASE WHEN status != 'churned' THEN 1 ELSE 0 END) as active_tenants,
        SUM(area_sqm) as total_area,
        SUM(CASE WHEN status != 'churned' THEN area_sqm ELSE 0 END) as occupied_area
    FROM tenants
    """
    tenant_df = pd.read_sql(tenant_query, engine)
    t = tenant_df.iloc[0]

    occupancy_rate = t["occupied_area"] / t["total_area"] if t["total_area"] > 0 else 0

    # Trafik
    traffic_query = """
    SELECT SUM(visitor_count) as total_visitors
    FROM foot_traffic
    WHERE strftime('%Y-%m', date) = ?
    """
    traffic_current = pd.read_sql(traffic_query, engine, params=[year_month])
    traffic_prev = pd.read_sql(traffic_query, engine, params=[prev_month])

    total_visitors = traffic_current["total_visitors"].iloc[0] or 0
    prev_visitors = traffic_prev["total_visitors"].iloc[0] or 0

    current_revenue = float(current["total_revenue"]) if current is not None else 0
    prev_revenue = float(previous["total_revenue"]) if previous is not None else 0
    current_rent = float(current["total_rent"]) if current is not None else 0

    return {
        "year_month": year_month,
        "total_revenue": current_revenue,
        "revenue_change_pct": (current_revenue - prev_revenue) / prev_revenue if prev_revenue > 0 else 0,
        "total_rent_collected": current_rent,
        "occupancy_rate": occupancy_rate,
        "total_area_sqm": float(t["total_area"]),
        "occupied_area_sqm": float(t["occupied_area"]),
        "rent_per_sqm": current_rent / t["occupied_area"] if t["occupied_area"] > 0 else 0,
        "revenue_per_sqm": current_revenue / t["occupied_area"] if t["occupied_area"] > 0 else 0,
        "total_visitors": int(total_visitors),
        "visitor_change_pct": (total_visitors - prev_visitors) / prev_visitors if prev_visitors > 0 else 0,
        "revenue_per_visitor": current_revenue / total_visitors if total_visitors > 0 else 0,
        "total_tenants": int(t["total_tenants"]),
        "active_tenants": int(t["active_tenants"]),
    }


def category_kpis(year_month: str = None) -> pd.DataFrame:
    """Kategori bazli KPI'lar."""
    engine = get_engine()

    if year_month is None:
        result = pd.read_sql("SELECT MAX(year_month) as ym FROM monthly_revenue", engine)
        year_month = result["ym"].iloc[0]

    query = """
    SELECT
        t.category,
        COUNT(DISTINCT t.tenant_id) as tenant_count,
        SUM(t.area_sqm) as total_area,
        SUM(mr.gross_revenue_tl) as total_revenue,
        SUM(mr.rent_collected_tl) as total_rent,
        AVG(mr.gross_revenue_tl) as avg_revenue_per_tenant,
        AVG(mr.days_late_payment) as avg_days_late
    FROM tenants t
    JOIN monthly_revenue mr ON t.tenant_id = mr.tenant_id
    WHERE mr.year_month = ?
    GROUP BY t.category
    ORDER BY total_revenue DESC
    """
    df = pd.read_sql(query, engine, params=[year_month])
    df["revenue_per_sqm"] = df["total_revenue"] / df["total_area"]
    df["rent_per_sqm"] = df["total_rent"] / df["total_area"]
    return df


def monthly_trend() -> pd.DataFrame:
    """Aylik ciro trendi."""
    engine = get_engine()
    query = """
    SELECT
        year_month,
        SUM(gross_revenue_tl) as total_revenue,
        SUM(rent_collected_tl) as total_rent,
        COUNT(DISTINCT tenant_id) as active_tenants,
        AVG(days_late_payment) as avg_days_late
    FROM monthly_revenue
    GROUP BY year_month
    ORDER BY year_month
    """
    return pd.read_sql(query, engine)
