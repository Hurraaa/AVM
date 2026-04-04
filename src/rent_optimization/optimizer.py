"""Sabit kira vs ciro payi optimizasyonu."""

import numpy as np
import pandas as pd
from sqlalchemy import text

from src.database.connection import get_engine
from config.settings import OCCUPANCY_COST_DANGER


def load_tenant_financials() -> pd.DataFrame:
    """Kiraci finansal ozetini yukle."""
    engine = get_engine()
    query = """
    SELECT
        t.tenant_id,
        t.name,
        t.category,
        t.area_sqm,
        t.fixed_rent_tl,
        t.revenue_share_pct,
        AVG(mr.gross_revenue_tl) as avg_revenue,
        AVG(mr.rent_collected_tl) as avg_rent_collected,
        COUNT(mr.id) as months_count
    FROM tenants t
    JOIN monthly_revenue mr ON t.tenant_id = mr.tenant_id
    WHERE t.status = 'active'
    GROUP BY t.tenant_id
    """
    return pd.read_sql(query, engine)


def calculate_optimal_rent(
    avg_revenue: float,
    current_fixed: float,
    current_share_pct: float,
    target_occupancy_ratio: float = 0.12,
) -> dict:
    """Bir kiraci icin optimal kira yapisini hesapla."""
    # Mevcut durum
    current_share_income = avg_revenue * current_share_pct
    current_effective = max(current_fixed, current_share_income)
    current_occ_ratio = current_effective / avg_revenue if avg_revenue > 0 else 0

    # Optimal sabit kira: ciro x hedef oran
    optimal_fixed = avg_revenue * target_occupancy_ratio

    # Blended oneri: dusuk sabit + esik ustu ciro payi
    recommended_fixed = optimal_fixed * 0.7
    threshold_revenue = avg_revenue * 0.9  # %90 ustu cirolarda ek pay
    recommended_share_pct = (optimal_fixed * 0.3) / (avg_revenue * 0.15) if avg_revenue > 0 else current_share_pct
    recommended_share_pct = min(recommended_share_pct, 0.15)

    # Beklenen gelir
    expected_income_blended = recommended_fixed + max(0, avg_revenue - threshold_revenue) * recommended_share_pct

    return {
        "current_fixed_rent": current_fixed,
        "current_share_pct": current_share_pct,
        "current_effective_rent": current_effective,
        "current_occupancy_ratio": current_occ_ratio,
        "recommended_fixed_rent": round(recommended_fixed, -2),
        "recommended_share_pct": round(recommended_share_pct, 4),
        "revenue_threshold": round(threshold_revenue, -2),
        "expected_blended_income": round(expected_income_blended, 2),
        "income_change_pct": (expected_income_blended - current_effective) / current_effective if current_effective > 0 else 0,
        "is_danger_zone": current_occ_ratio > OCCUPANCY_COST_DANGER,
    }


def optimize_all_tenants() -> pd.DataFrame:
    """Tum kiracilarin kira optimizasyonunu calistir."""
    df = load_tenant_financials()
    results = []
    for _, row in df.iterrows():
        opt = calculate_optimal_rent(
            avg_revenue=row["avg_revenue"],
            current_fixed=row["fixed_rent_tl"],
            current_share_pct=row["revenue_share_pct"],
        )
        opt["tenant_id"] = row["tenant_id"]
        opt["name"] = row["name"]
        opt["category"] = row["category"]
        opt["avg_revenue"] = row["avg_revenue"]
        results.append(opt)
    return pd.DataFrame(results)
