import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "avm.db"
DB_URL = f"sqlite:///{DB_PATH}"

SEED_MONTHS = 36  # 2023-01 through 2025-12
SEED_START_YEAR = 2023
SEED_END_YEAR = 2025

FORECAST_HORIZON_MONTHS = 6

CATEGORIES = [
    "Giyim",
    "Yiyecek-Icecek",
    "Elektronik",
    "Eglence",
    "Kozmetik",
    "Spor",
    "Ev-Yasam",
]

ENTRANCES = ["ana_giris", "otopark_kuzey", "otopark_guney", "metro"]

CHURN_RISK_THRESHOLD = 0.70
OCCUPANCY_COST_DANGER = 0.15  # rent/revenue ratio danger zone
