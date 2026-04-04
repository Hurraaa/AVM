"""Churn tahmin modulu testleri."""

import pytest
import pandas as pd

from src.database.seed import seed_database


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    seed_database()
    yield


def test_get_feature_matrix():
    from src.churn_prediction.features import get_feature_matrix
    X, y, tenants = get_feature_matrix()
    assert len(X) > 0, "Feature matrix bos olmamali"
    assert len(y) == len(X), "Label sayisi feature sayisina esit olmali"
    assert len(tenants) > 0


def test_churn_model():
    from src.churn_prediction.model import ChurnModel
    model = ChurnModel()
    model.train()
    risk_df = model.predict_risk_scores()

    assert len(risk_df) > 0
    assert "risk_score" in risk_df.columns
    assert risk_df["risk_score"].max() <= 100
    assert risk_df["risk_score"].min() >= 0


def test_churn_evaluate():
    from src.churn_prediction.model import ChurnModel
    from src.churn_prediction.evaluate import evaluate_churn_model

    model = ChurnModel()
    model.train()
    metrics = evaluate_churn_model(model)
    assert "roc_auc" in metrics
    assert 0 <= metrics["roc_auc"] <= 1
