"""Feature engineering for AVM revenue forecasting."""

from __future__ import annotations

import pandas as pd
import numpy as np
from sqlalchemy import text

from src.database.connection import get_engine
from config.settings import CATEGORIES


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def _load_tables(engine) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load revenue, tenant, and external-factor tables from SQLite."""
    revenue = pd.read_sql("SELECT * FROM monthly_revenue", engine)
    tenants = pd.read_sql("SELECT tenant_id, name, category, floor, area_sqm FROM tenants", engine)
    external = pd.read_sql("SELECT * FROM external_factors", engine)
    return revenue, tenants, external


# ---------------------------------------------------------------------------
# Feature creation
# ---------------------------------------------------------------------------

def _add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    """Derive calendar features from year_month string ('YYYY-MM')."""
    df = df.copy()
    df["date"] = pd.to_datetime(df["year_month"] + "-01")
    df["month"] = df["date"].dt.month
    df["quarter"] = df["date"].dt.quarter
    df["year"] = df["date"].dt.year
    return df


def _add_lag_features(
    df: pd.DataFrame,
    target_col: str = "gross_revenue_tl",
    lags: list[int] | None = None,
) -> pd.DataFrame:
    """Add lagged revenue values per tenant."""
    if lags is None:
        lags = [1, 3, 12]

    df = df.sort_values(["tenant_id", "date"])
    for lag in lags:
        df[f"lag_{lag}"] = df.groupby("tenant_id")[target_col].shift(lag)
    return df


def _add_rolling_features(
    df: pd.DataFrame,
    target_col: str = "gross_revenue_tl",
    windows: list[int] | None = None,
) -> pd.DataFrame:
    """Add rolling-mean features per tenant."""
    if windows is None:
        windows = [3, 6, 12]

    df = df.sort_values(["tenant_id", "date"])
    for w in windows:
        df[f"rolling_mean_{w}"] = (
            df.groupby("tenant_id")[target_col]
            .transform(lambda s: s.shift(1).rolling(window=w, min_periods=1).mean())
        )
    return df


def _merge_external(df: pd.DataFrame, external: pd.DataFrame) -> pd.DataFrame:
    """Merge external factors onto the revenue DataFrame."""
    return df.merge(external, on="year_month", how="left")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

FEATURE_COLS = [
    "month",
    "quarter",
    "area_sqm",
    "floor",
    "lag_1",
    "lag_3",
    "lag_12",
    "rolling_mean_3",
    "rolling_mean_6",
    "rolling_mean_12",
    "days_late_payment",
    "is_open",
    # external factors
    "is_ramadan",
    "is_bayram",
    "school_holiday",
    "min_wage_tl",
    "usd_try_rate",
    "inflation_pct",
    "avg_temperature",
]

TARGET_COL = "gross_revenue_tl"


def build_features(engine=None) -> pd.DataFrame:
    """Load data, engineer features, and return a single merged DataFrame.

    Returns
    -------
    pd.DataFrame
        One row per (tenant_id, year_month) with feature columns, target, and
        ``category`` for downstream grouping.  Rows with missing lag values
        (due to insufficient history) are dropped.
    """
    if engine is None:
        engine = get_engine()

    revenue, tenants, external = _load_tables(engine)

    df = revenue.merge(tenants, on="tenant_id", how="left")
    df = _add_time_features(df)
    df = _add_lag_features(df)
    df = _add_rolling_features(df)
    df = _merge_external(df, external)

    # Convert booleans to int for model compatibility
    bool_cols = ["is_open", "is_ramadan", "is_bayram", "school_holiday"]
    for col in bool_cols:
        if col in df.columns:
            df[col] = df[col].astype(int)

    # Drop rows where lag features are NaN (not enough history)
    df = df.dropna(subset=[c for c in FEATURE_COLS if c in df.columns])

    return df.sort_values(["category", "tenant_id", "date"]).reset_index(drop=True)


def train_test_split_by_category(
    df: pd.DataFrame,
    train_months: int = 30,
) -> dict[str, tuple[pd.DataFrame, pd.DataFrame]]:
    """Split per category into train / test based on chronological order.

    Parameters
    ----------
    df : pd.DataFrame
        Output of :func:`build_features`.
    train_months : int
        Number of distinct sorted months to use for training.  The rest goes
        to the test set.

    Returns
    -------
    dict mapping category -> (train_df, test_df)
    """
    splits: dict[str, tuple[pd.DataFrame, pd.DataFrame]] = {}
    for cat in CATEGORIES:
        cat_df = df[df["category"] == cat].copy()
        if cat_df.empty:
            continue
        unique_months = sorted(cat_df["year_month"].unique())
        train_months_list = unique_months[:train_months]
        train = cat_df[cat_df["year_month"].isin(train_months_list)]
        test = cat_df[~cat_df["year_month"].isin(train_months_list)]
        splits[cat] = (train, test)
    return splits
