"""Churn feature engineering for AVM tenants."""

from __future__ import annotations

from datetime import datetime

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from src.database.connection import get_engine


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _revenue_trend_slope(series: pd.Series) -> float:
    """OLS slope over the last values (already sorted by time)."""
    y = series.dropna().values
    if len(y) < 2:
        return 0.0
    X = np.arange(len(y)).reshape(-1, 1)
    return float(LinearRegression().fit(X, y).coef_[0])


def _coefficient_of_variation(series: pd.Series) -> float:
    """Standard deviation / mean; returns 0 when mean is zero."""
    mean = series.mean()
    if mean == 0 or np.isnan(mean):
        return 0.0
    return float(series.std() / mean)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def load_raw_data(engine=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (tenants_df, revenue_df) from the SQLite database."""
    if engine is None:
        engine = get_engine()
    tenants = pd.read_sql("SELECT * FROM tenants", engine)
    revenue = pd.read_sql("SELECT * FROM monthly_revenue", engine)
    return tenants, revenue


def build_features(
    tenants: pd.DataFrame,
    revenue: pd.DataFrame,
    last_n_months: int = 6,
) -> tuple[pd.DataFrame, pd.Series]:
    """Build per-tenant feature matrix and binary churn labels.

    Parameters
    ----------
    tenants : DataFrame from the *tenants* table.
    revenue : DataFrame from the *monthly_revenue* table.
    last_n_months : number of recent months to consider (default 6).

    Returns
    -------
    X : pd.DataFrame  – feature matrix indexed by tenant_id.
    y : pd.Series      – binary label (1 = at_risk / churned, 0 = active).
    """
    # Determine the most recent N months present in the data
    all_months = sorted(revenue["year_month"].unique())
    recent_months = all_months[-last_n_months:]
    recent_rev = revenue[revenue["year_month"].isin(recent_months)].copy()

    records: list[dict] = []

    for _, tenant in tenants.iterrows():
        tid = tenant["tenant_id"]
        t_rev = recent_rev[recent_rev["tenant_id"] == tid].sort_values("year_month")

        gross = t_rev["gross_revenue_tl"]
        rent = t_rev["rent_collected_tl"]
        days_late = t_rev["days_late_payment"]

        # Revenue trend (slope of gross revenue over last N months)
        revenue_trend_6m = _revenue_trend_slope(gross)

        # Revenue volatility (CV)
        revenue_volatility = _coefficient_of_variation(gross)

        # Average days late
        avg_days_late = float(days_late.mean()) if len(days_late) > 0 else 0.0

        # Late-payment trend (slope – positive = worsening)
        late_payment_trend = _revenue_trend_slope(days_late)

        # Occupancy cost ratio (avg rent / avg revenue)
        avg_rev = gross.mean() if len(gross) > 0 else 0.0
        avg_rent = rent.mean() if len(rent) > 0 else 0.0
        occupancy_cost_ratio = (avg_rent / avg_rev) if avg_rev > 0 else 1.0

        # Months remaining on lease
        today = datetime.today()
        try:
            lease_end = pd.to_datetime(tenant["lease_end"])
            months_remaining = max(
                (lease_end.year - today.year) * 12 + (lease_end.month - today.month),
                0,
            )
        except Exception:
            months_remaining = 0

        records.append(
            {
                "tenant_id": tid,
                "revenue_trend_6m": revenue_trend_6m,
                "revenue_volatility": revenue_volatility,
                "avg_days_late": avg_days_late,
                "late_payment_trend": late_payment_trend,
                "occupancy_cost_ratio": occupancy_cost_ratio,
                "months_remaining_on_lease": months_remaining,
                "floor": tenant["floor"],
                "area_sqm": tenant["area_sqm"],
                "category": tenant["category"],
            }
        )

    features = pd.DataFrame(records).set_index("tenant_id")

    # One-hot encode category
    features = pd.get_dummies(features, columns=["category"], prefix="cat")

    # Labels: at_risk / churned -> 1, active -> 0
    label_map = tenants.set_index("tenant_id")["status"]
    y = label_map.map(lambda s: 1 if s in ("at_risk", "churned") else 0)
    y.name = "churn_label"

    # Align index order
    y = y.reindex(features.index)

    return features, y


def get_feature_matrix(engine=None, last_n_months: int = 6):
    """Convenience wrapper: load data and return (X, y, tenants_df)."""
    tenants, revenue = load_raw_data(engine)
    X, y = build_features(tenants, revenue, last_n_months=last_n_months)
    return X, y, tenants
