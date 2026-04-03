"""Model evaluation utilities for the churn prediction module."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import (
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def precision_at_k(y_true: np.ndarray, y_scores: np.ndarray, k: int) -> float:
    """Precision among the top-K riskiest tenants.

    Parameters
    ----------
    y_true   : binary ground-truth labels.
    y_scores : predicted probabilities for the positive class.
    k        : number of top predictions to evaluate.
    """
    k = min(k, len(y_true))
    top_k_idx = np.argsort(y_scores)[-k:][::-1]
    return float(np.mean(np.asarray(y_true)[top_k_idx]))


def evaluate_model(
    y_true: np.ndarray | pd.Series,
    y_proba: np.ndarray,
    threshold: float = 0.5,
    k_values: list[int] | None = None,
) -> dict:
    """Compute standard classification metrics and Precision@K.

    Parameters
    ----------
    y_true    : ground-truth binary labels.
    y_proba   : predicted probabilities for the positive class.
    threshold : decision threshold for binary predictions (default 0.5).
    k_values  : list of K values for Precision@K (default [5, 10]).

    Returns
    -------
    dict with keys: roc_auc, precision, recall, f1, and precision_at_<k>
    for each requested k.
    """
    if k_values is None:
        k_values = [5, 10]

    y_true = np.asarray(y_true)
    y_pred = (y_proba >= threshold).astype(int)

    metrics: dict[str, float] = {}

    # ROC-AUC (requires both classes present)
    if len(np.unique(y_true)) > 1:
        metrics["roc_auc"] = float(roc_auc_score(y_true, y_proba))
    else:
        metrics["roc_auc"] = float("nan")

    metrics["precision"] = float(precision_score(y_true, y_pred, zero_division=0))
    metrics["recall"] = float(recall_score(y_true, y_pred, zero_division=0))
    metrics["f1"] = float(f1_score(y_true, y_pred, zero_division=0))

    # Precision@K
    for k in k_values:
        metrics[f"precision_at_{k}"] = precision_at_k(y_true, y_proba, k)

    return metrics


def evaluate_churn_model(model, k_values: list[int] | None = None) -> dict:
    """Convenience function: evaluate a trained ``ChurnModel`` on its test set.

    Parameters
    ----------
    model    : a fitted ``ChurnModel`` instance (from ``model.py``).
    k_values : K values for Precision@K.

    Returns
    -------
    dict of metric_name -> float.
    """
    y_proba = model.clf.predict_proba(model.X_test)[:, 1]
    return evaluate_model(model.y_test, y_proba, k_values=k_values)
