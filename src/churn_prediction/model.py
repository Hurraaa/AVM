"""Churn classification model with SHAP explanations."""

from __future__ import annotations

import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

from config.settings import CHURN_RISK_THRESHOLD
from src.churn_prediction.features import get_feature_matrix


# ---------------------------------------------------------------------------
# Model wrapper
# ---------------------------------------------------------------------------

class ChurnModel:
    """Train a Random Forest, produce risk scores, and explain with SHAP."""

    def __init__(
        self,
        n_estimators: int = 200,
        max_depth: int | None = 10,
        random_state: int = 42,
    ):
        self.clf = RandomForestClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            class_weight="balanced",
            random_state=random_state,
        )
        self.explainer: shap.TreeExplainer | None = None
        self.X_train: pd.DataFrame | None = None
        self.X_test: pd.DataFrame | None = None
        self.y_train: pd.Series | None = None
        self.y_test: pd.Series | None = None
        self.feature_names: list[str] = []
        self.tenants: pd.DataFrame | None = None

    # ------------------------------------------------------------------
    # Training
    # ------------------------------------------------------------------

    def train(
        self,
        engine=None,
        test_size: float = 0.25,
        last_n_months: int = 6,
    ) -> "ChurnModel":
        """Load features, split, fit the classifier and SHAP explainer."""
        X, y, tenants = get_feature_matrix(engine, last_n_months=last_n_months)
        self.tenants = tenants.set_index("tenant_id")
        self.feature_names = list(X.columns)

        self.X_train, self.X_test, self.y_train, self.y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y,
        )

        self.clf.fit(self.X_train, self.y_train)
        self.explainer = shap.TreeExplainer(self.clf)
        return self

    # ------------------------------------------------------------------
    # Scoring
    # ------------------------------------------------------------------

    def predict_risk_scores(self, X: pd.DataFrame | None = None) -> pd.DataFrame:
        """Return a DataFrame with risk scores (0-100) for every tenant.

        Columns: tenant_id, tenant_name, category, risk_score, top_risk_factors
        """
        if X is None:
            # Score ALL tenants (train + test)
            X_all, _, tenants = get_feature_matrix()
            tenants_idx = tenants.set_index("tenant_id")
        else:
            X_all = X
            tenants_idx = self.tenants

        probas = self.clf.predict_proba(X_all)[:, 1]
        risk_scores = np.round(probas * 100, 2)

        shap_values = self.explainer.shap_values(X_all)
        # Handle different SHAP output formats for binary classification
        if isinstance(shap_values, list):
            sv = shap_values[1]  # class-1 SHAP values
        elif shap_values.ndim == 3:
            sv = shap_values[:, :, 1]  # (samples, features, classes) -> class 1
        else:
            sv = shap_values

        top_factors = []
        for i in range(len(X_all)):
            abs_shap = np.abs(sv[i])
            top_idx = abs_shap.argsort()[-3:][::-1]  # top 3
            factors = [self.feature_names[int(j)] for j in top_idx]
            top_factors.append(", ".join(factors))

        result = pd.DataFrame(
            {
                "tenant_id": X_all.index,
                "risk_score": risk_scores,
                "top_risk_factors": top_factors,
            }
        )

        # Attach tenant metadata
        if tenants_idx is not None:
            result["tenant_name"] = result["tenant_id"].map(
                tenants_idx["name"]
            )
            result["category"] = result["tenant_id"].map(
                tenants_idx["category"]
            )

        result = result[
            ["tenant_id", "tenant_name", "category", "risk_score", "top_risk_factors"]
        ]
        return result.sort_values("risk_score", ascending=False).reset_index(drop=True)

    # ------------------------------------------------------------------
    # Per-tenant SHAP explanation
    # ------------------------------------------------------------------

    def explain_tenant(self, tenant_id: int, X: pd.DataFrame | None = None) -> pd.DataFrame:
        """Return SHAP feature contributions for a single tenant.

        Returns a DataFrame with columns: feature, shap_value, abs_shap_value
        sorted by absolute impact descending.
        """
        if X is None:
            X, _, _ = get_feature_matrix()

        row = X.loc[[tenant_id]]
        shap_values = self.explainer.shap_values(row)
        if isinstance(shap_values, list):
            sv = shap_values[1][0]
        elif shap_values.ndim == 3:
            sv = shap_values[0, :, 1]
        else:
            sv = shap_values[0]

        explanation = pd.DataFrame(
            {
                "feature": self.feature_names,
                "shap_value": sv,
                "abs_shap_value": np.abs(sv),
            }
        )
        return explanation.sort_values("abs_shap_value", ascending=False).reset_index(
            drop=True
        )

    # ------------------------------------------------------------------
    # Convenience helpers
    # ------------------------------------------------------------------

    def high_risk_tenants(self, threshold: float | None = None) -> pd.DataFrame:
        """Return tenants whose risk_score >= threshold (default from config)."""
        if threshold is None:
            threshold = CHURN_RISK_THRESHOLD * 100  # config is 0-1, scores are 0-100
        scores = self.predict_risk_scores()
        return scores[scores["risk_score"] >= threshold].reset_index(drop=True)
