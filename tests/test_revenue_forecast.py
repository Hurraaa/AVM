"""Ciro tahmin modulu testleri."""

import pytest
import pandas as pd

from src.database.seed import seed_database


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    seed_database()
    yield


def test_build_features():
    from src.revenue_forecast.features import build_features
    df = build_features()
    assert len(df) > 0, "Feature DataFrame bos olmamali"
    assert "gross_revenue_tl" in df.columns


def test_model_train_predict():
    from src.revenue_forecast.model import run_forecast
    forecast = run_forecast()
    assert len(forecast) > 0, "Tahmin sonuclari bos olmamali"
    assert "predicted_revenue" in forecast.columns
    assert "year_month" in forecast.columns
    assert "lower_bound" in forecast.columns
    assert "upper_bound" in forecast.columns


def test_evaluate():
    from src.revenue_forecast.evaluate import run_evaluation
    eval_df = run_evaluation()
    assert len(eval_df) > 0
    assert "mape" in eval_df.columns
