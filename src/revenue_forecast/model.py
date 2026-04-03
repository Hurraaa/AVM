"""XGBoost-based revenue forecasting model for AVM tenants."""

from __future__ import annotations

import warnings
from typing import Any

import numpy as np
import pandas as pd
from xgboost import XGBRegressor

from config.settings import CATEGORIES, FORECAST_HORIZON_MONTHS
from src.database.connection import get_engine
from src.revenue_forecast.features import (
    FEATURE_COLS,
    TARGET_COL,
    build_features,
)

# ---------------------------------------------------------------------------
# Model helpers
# ---------------------------------------------------------------------------

_DEFAULT_XGB_PARAMS: dict[str, Any] = dict(
    n_estimators=300,
    max_depth=5,
    learning_rate=0.08,
    subsample=0.8,
    colsample_bytree=0.8,
    objective="reg:squarederror",
    random_state=42,
)


def _fit_category_model(
    train: pd.DataFrame,
    feature_cols: list[str] | None = None,
    xgb_params: dict[str, Any] | None = None,
) -> XGBRegressor:
    """Train one XGBRegressor for a single category."""
    if feature_cols is None:
        feature_cols = [c for c in FEATURE_COLS if c in train.columns]
    params = {**_DEFAULT_XGB_PARAMS, **(xgb_params or {})}

    model = XGBRegressor(**params)
    model.fit(train[feature_cols], train[TARGET_COL])
    return model


# ---------------------------------------------------------------------------
# Recursive multi-step forecasting
# ---------------------------------------------------------------------------

def _last_known_row(tenant_df: pd.DataFrame) -> pd.Series:
    """Return the most recent row for a tenant (sorted by date)."""
    return tenant_df.sort_values("date").iloc[-1]


def _build_future_row(
    last: pd.Series,
    step: int,
    prev_predictions: list[float],
    all_history: list[float],
    external_future: pd.DataFrame | None,
    future_ym: str,
) -> pd.Series:
    """Construct a feature row for a future time step using recursive lags."""
    row = last.copy()
    future_date = pd.Timestamp(future_ym + "-01")
    row["year_month"] = future_ym
    row["date"] = future_date
    row["month"] = future_date.month
    row["quarter"] = future_date.quarter

    # Build the combined history: actual + previously predicted
    full = all_history + prev_predictions
    n = len(full)

    # Lag features (using combined history)
    row["lag_1"] = full[-1] if n >= 1 else np.nan
    row["lag_3"] = full[-3] if n >= 3 else np.nan
    row["lag_12"] = full[-12] if n >= 12 else np.nan

    # Rolling means from combined history
    for w in [3, 6, 12]:
        vals = full[-w:] if n >= w else full
        row[f"rolling_mean_{w}"] = np.mean(vals) if vals else np.nan

    # Payment behaviour unknown for future — assume good behaviour
    row["days_late_payment"] = 0
    row["is_open"] = 1

    # External factors for future month (if available)
    if external_future is not None and future_ym in external_future.index:
        ext = external_future.loc[future_ym]
        for col in ["is_ramadan", "is_bayram", "school_holiday",
                     "min_wage_tl", "usd_try_rate", "inflation_pct",
                     "avg_temperature"]:
            if col in ext.index:
                row[col] = ext[col]

    return row


def _generate_future_months(last_ym: str, horizon: int) -> list[str]:
    """Generate a list of 'YYYY-MM' strings starting after *last_ym*."""
    start = pd.Timestamp(last_ym + "-01") + pd.DateOffset(months=1)
    return [(start + pd.DateOffset(months=i)).strftime("%Y-%m") for i in range(horizon)]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def train_models(
    df: pd.DataFrame | None = None,
    engine=None,
    xgb_params: dict[str, Any] | None = None,
) -> dict[str, XGBRegressor]:
    """Train one XGBoost model per category.

    Returns
    -------
    dict mapping category name -> fitted XGBRegressor
    """
    if df is None:
        if engine is None:
            engine = get_engine()
        df = build_features(engine)

    models: dict[str, XGBRegressor] = {}
    for cat in CATEGORIES:
        cat_df = df[df["category"] == cat]
        if cat_df.empty:
            continue
        models[cat] = _fit_category_model(cat_df, xgb_params=xgb_params)
    return models


def forecast(
    models: dict[str, XGBRegressor],
    df: pd.DataFrame | None = None,
    engine=None,
    horizon: int = FORECAST_HORIZON_MONTHS,
    confidence_pct: float = 0.15,
) -> pd.DataFrame:
    """Generate per-tenant forecasts for the next *horizon* months.

    Parameters
    ----------
    models : dict
        Category -> fitted model (from :func:`train_models`).
    df : pd.DataFrame, optional
        Feature DataFrame (from :func:`build_features`).
    horizon : int
        Number of future months to predict.
    confidence_pct : float
        Percentage band around point prediction for lower/upper bounds.

    Returns
    -------
    pd.DataFrame
        Columns: category, tenant_id, year_month, predicted_revenue,
        lower_bound, upper_bound.
    """
    if df is None:
        if engine is None:
            engine = get_engine()
        df = build_features(engine)

    # Try to load external factors for future months
    try:
        ext_df = pd.read_sql("SELECT * FROM external_factors", engine or get_engine())
        ext_df = ext_df.set_index("year_month")
    except Exception:
        ext_df = None

    feature_cols = [c for c in FEATURE_COLS if c in df.columns]
    records: list[dict] = []

    for cat, model in models.items():
        cat_df = df[df["category"] == cat]
        last_ym = cat_df["year_month"].max()
        future_yms = _generate_future_months(last_ym, horizon)

        for tenant_id, t_df in cat_df.groupby("tenant_id"):
            t_df = t_df.sort_values("date")
            history = t_df[TARGET_COL].tolist()
            last = _last_known_row(t_df)
            preds: list[float] = []

            for step, ym in enumerate(future_yms):
                row = _build_future_row(last, step, preds, history, ext_df, ym)
                X = pd.DataFrame([row[feature_cols].values], columns=feature_cols)
                pred = float(model.predict(X)[0])
                pred = max(pred, 0.0)  # revenue cannot be negative
                preds.append(pred)

                records.append(
                    {
                        "category": cat,
                        "tenant_id": tenant_id,
                        "year_month": ym,
                        "predicted_revenue": round(pred, 2),
                        "lower_bound": round(pred * (1 - confidence_pct), 2),
                        "upper_bound": round(pred * (1 + confidence_pct), 2),
                    }
                )

    return pd.DataFrame(records)


def run_forecast(engine=None, horizon: int = FORECAST_HORIZON_MONTHS) -> pd.DataFrame:
    """Convenience wrapper: build features, train, and forecast."""
    if engine is None:
        engine = get_engine()
    df = build_features(engine)
    models = train_models(df=df)
    return forecast(models, df=df, engine=engine, horizon=horizon)
