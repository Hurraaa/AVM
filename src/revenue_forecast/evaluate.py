"""Evaluation utilities for AVM revenue forecasting models."""

from __future__ import annotations

import numpy as np
import pandas as pd

from config.settings import CATEGORIES
from src.database.connection import get_engine
from src.revenue_forecast.features import (
    FEATURE_COLS,
    TARGET_COL,
    build_features,
    train_test_split_by_category,
)
from src.revenue_forecast.model import _fit_category_model


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------

def mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Mean Absolute Percentage Error.

    Rows where ``y_true == 0`` are excluded to avoid division by zero.

    Returns
    -------
    float
        MAPE as a percentage (e.g. 12.5 means 12.5 %).
    """
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    mask = y_true != 0
    if not mask.any():
        return float("nan")
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)


def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Mean Absolute Error."""
    return float(np.mean(np.abs(np.asarray(y_true) - np.asarray(y_pred))))


def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Root Mean Squared Error."""
    return float(np.sqrt(np.mean((np.asarray(y_true) - np.asarray(y_pred)) ** 2)))


# ---------------------------------------------------------------------------
# Backtesting
# ---------------------------------------------------------------------------

def backtest(
    df: pd.DataFrame | None = None,
    engine=None,
    train_months: int = 30,
) -> dict[str, dict[str, float]]:
    """Run a walk-forward backtest: train on first *train_months*, test on the rest.

    Parameters
    ----------
    df : pd.DataFrame, optional
        Pre-built feature DataFrame.  Built automatically when ``None``.
    engine : sqlalchemy.Engine, optional
        Database engine (used only when *df* is ``None``).
    train_months : int
        Number of chronological months to use for training.

    Returns
    -------
    dict
        ``{category: {"mape": …, "mae": …, "rmse": …, "n_samples": …}}``
    """
    if df is None:
        if engine is None:
            engine = get_engine()
        df = build_features(engine)

    splits = train_test_split_by_category(df, train_months=train_months)
    feature_cols = [c for c in FEATURE_COLS if c in df.columns]

    metrics: dict[str, dict[str, float]] = {}
    for cat, (train, test) in splits.items():
        if test.empty:
            metrics[cat] = {"mape": float("nan"), "mae": float("nan"),
                            "rmse": float("nan"), "n_samples": 0}
            continue

        model = _fit_category_model(train)
        y_true = test[TARGET_COL].values
        y_pred = model.predict(test[feature_cols])
        y_pred = np.clip(y_pred, 0, None)  # floor at zero

        metrics[cat] = {
            "mape": round(mape(y_true, y_pred), 2),
            "mae": round(mae(y_true, y_pred), 2),
            "rmse": round(rmse(y_true, y_pred), 2),
            "n_samples": len(y_true),
        }

    return metrics


def backtest_summary(metrics: dict[str, dict[str, float]]) -> pd.DataFrame:
    """Convert backtest metrics dict into a tidy summary DataFrame."""
    rows = []
    for cat, m in metrics.items():
        rows.append({"category": cat, **m})
    return pd.DataFrame(rows).sort_values("mape").reset_index(drop=True)


def run_evaluation(engine=None, train_months: int = 30) -> pd.DataFrame:
    """Convenience wrapper: build features, backtest, return summary table."""
    if engine is None:
        engine = get_engine()
    df = build_features(engine)
    metrics = backtest(df=df, train_months=train_months)
    return backtest_summary(metrics)
