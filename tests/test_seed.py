"""Sentetik veri uretici testleri."""

import pytest
import pandas as pd
from sqlalchemy import text

from src.database.connection import get_engine
from src.database.schema import create_all_tables
from src.database.seed import seed_database


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    """Test oncesi veritabanini olustur ve seed et."""
    seed_database()
    yield


def test_tenants_count():
    engine = get_engine()
    df = pd.read_sql("SELECT COUNT(*) as cnt FROM tenants", engine)
    assert df["cnt"].iloc[0] >= 30, "En az 30 kiraci olmali"


def test_tenants_categories():
    engine = get_engine()
    df = pd.read_sql("SELECT DISTINCT category FROM tenants", engine)
    assert len(df) >= 5, "En az 5 kategori olmali"


def test_monthly_revenue_exists():
    engine = get_engine()
    df = pd.read_sql("SELECT COUNT(*) as cnt FROM monthly_revenue", engine)
    assert df["cnt"].iloc[0] > 0, "Ciro kayitlari olmali"


def test_revenue_36_months():
    engine = get_engine()
    df = pd.read_sql("SELECT COUNT(DISTINCT year_month) as cnt FROM monthly_revenue", engine)
    assert df["cnt"].iloc[0] == 36, "36 ay veri olmali"


def test_foot_traffic_exists():
    engine = get_engine()
    df = pd.read_sql("SELECT COUNT(*) as cnt FROM foot_traffic", engine)
    assert df["cnt"].iloc[0] > 0, "Trafik kayitlari olmali"


def test_external_factors():
    engine = get_engine()
    df = pd.read_sql("SELECT COUNT(*) as cnt FROM external_factors", engine)
    assert df["cnt"].iloc[0] == 36, "36 ay dis faktor olmali"


def test_market_benchmarks():
    engine = get_engine()
    df = pd.read_sql("SELECT COUNT(*) as cnt FROM market_benchmarks", engine)
    assert df["cnt"].iloc[0] > 0, "Benchmark verisi olmali"


def test_at_risk_tenants():
    engine = get_engine()
    df = pd.read_sql("SELECT COUNT(*) as cnt FROM tenants WHERE status = 'at_risk'", engine)
    assert df["cnt"].iloc[0] >= 5, "En az 5 riskli kiraci olmali"


def test_revenue_values_positive():
    engine = get_engine()
    df = pd.read_sql("SELECT MIN(gross_revenue_tl) as min_rev FROM monthly_revenue", engine)
    assert df["min_rev"].iloc[0] > 0, "Tum cirolar pozitif olmali"
