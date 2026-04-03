"""Gercekci sentetik veri uretici - Turk marka isimleri ile."""

import random
import math
from datetime import date, timedelta

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from config.settings import CATEGORIES, ENTRANCES, SEED_START_YEAR, SEED_END_YEAR
from src.database.connection import get_engine
from src.database.schema import (
    Base, Tenant, MonthlyRevenue, FootTraffic, ExternalFactor, MarketBenchmark,
    create_all_tables,
)
from src.utils.turkish_calendar import (
    is_ramadan_month, is_bayram_month, is_school_holiday, MONTHLY_AVG_TEMP,
)

random.seed(42)
np.random.seed(42)

# Gercek Turk marka isimleri kategoriye gore
BRANDS = {
    "Giyim": [
        "LC Waikiki", "Mavi", "Koton", "DeFacto", "Vakko", "Beymen",
        "Ipekyol", "Twist", "Colin's", "US Polo Assn", "Pierre Cardin",
        "Network", "Damat Tween",
    ],
    "Yiyecek-Icecek": [
        "Burger King", "McDonald's", "Starbucks", "Popeyes", "Sbarro",
        "Big Chefs", "Midpoint", "Kahve Dunyasi", "Mado", "Baydoner",
        "Tavuk Dunyasi", "Simit Sarayi",
    ],
    "Elektronik": [
        "Teknosa", "MediaMarkt", "Vodafone", "Turk Telekom", "Samsung",
        "Apple Premium Reseller", "Xiaomi",
    ],
    "Eglence": [
        "Cinemaximum", "Podyum Park", "Funlab", "Kidzania",
    ],
    "Kozmetik": [
        "Gratis", "Watsons", "MAC", "Sephora", "Flormar", "Golden Rose",
    ],
    "Spor": [
        "Nike", "Adidas", "Decathlon", "Under Armour", "Intersport",
    ],
    "Ev-Yasam": [
        "English Home", "Karaca", "Bernardo", "Jumbo", "Koçtaş",
    ],
}

# Kategori bazli parametreler
CATEGORY_PARAMS = {
    "Giyim": {"base_revenue": 800_000, "seasonality": 0.30, "volatility": 0.15, "area_range": (80, 300), "rent_sqm": (200, 400), "share_pct": (0.06, 0.10)},
    "Yiyecek-Icecek": {"base_revenue": 500_000, "seasonality": 0.10, "volatility": 0.08, "area_range": (40, 150), "rent_sqm": (250, 500), "share_pct": (0.07, 0.12)},
    "Elektronik": {"base_revenue": 1_500_000, "seasonality": 0.20, "volatility": 0.12, "area_range": (100, 500), "rent_sqm": (150, 300), "share_pct": (0.04, 0.07)},
    "Eglence": {"base_revenue": 600_000, "seasonality": 0.25, "volatility": 0.10, "area_range": (200, 1000), "rent_sqm": (100, 200), "share_pct": (0.08, 0.12)},
    "Kozmetik": {"base_revenue": 400_000, "seasonality": 0.15, "volatility": 0.10, "area_range": (30, 100), "rent_sqm": (300, 600), "share_pct": (0.07, 0.10)},
    "Spor": {"base_revenue": 700_000, "seasonality": 0.20, "volatility": 0.12, "area_range": (80, 250), "rent_sqm": (180, 350), "share_pct": (0.05, 0.08)},
    "Ev-Yasam": {"base_revenue": 350_000, "seasonality": 0.15, "volatility": 0.10, "area_range": (60, 200), "rent_sqm": (150, 300), "share_pct": (0.06, 0.09)},
}

# Aylik mevsimsellik carpanlari (Giyim ornegi - diger kategoriler scale edilir)
MONTHLY_SEASONALITY = {
    1: 0.80,  # Ocak - dusuk
    2: 0.75,  # Subat - en dusuk
    3: 0.90,  # Mart
    4: 0.95,  # Nisan
    5: 1.00,  # Mayis
    6: 1.15,  # Haziran - yaz indirimleri
    7: 1.10,  # Temmuz
    8: 0.95,  # Agustos
    9: 1.10,  # Eylul - okul acilisi
    10: 1.05, # Ekim
    11: 1.10, # Kasim - Black Friday
    12: 1.25, # Aralik - yilbasi
}

# Asgari ucret (brut, TL)
MIN_WAGE = {
    2023: {1: 10008, 7: 13414},
    2024: {1: 17002, 7: 20002},
    2025: {1: 22104, 7: 26000},
}

# USD/TRY ortalama kur
USD_TRY = {
    (2023, 1): 18.8, (2023, 2): 18.9, (2023, 3): 19.1, (2023, 4): 19.3,
    (2023, 5): 19.7, (2023, 6): 23.5, (2023, 7): 26.9, (2023, 8): 27.0,
    (2023, 9): 27.0, (2023, 10): 27.5, (2023, 11): 28.5, (2023, 12): 29.0,
    (2024, 1): 30.0, (2024, 2): 30.8, (2024, 3): 31.5, (2024, 4): 32.2,
    (2024, 5): 32.5, (2024, 6): 32.7, (2024, 7): 33.0, (2024, 8): 33.5,
    (2024, 9): 34.0, (2024, 10): 34.3, (2024, 11): 34.5, (2024, 12): 35.0,
    (2025, 1): 35.5, (2025, 2): 36.0, (2025, 3): 36.3, (2025, 4): 36.8,
    (2025, 5): 37.0, (2025, 6): 37.5, (2025, 7): 38.0, (2025, 8): 38.5,
    (2025, 9): 39.0, (2025, 10): 39.3, (2025, 11): 39.8, (2025, 12): 40.0,
}

# Aylik TUFE (%)
INFLATION = {
    (2023, 1): 6.6, (2023, 2): 3.2, (2023, 3): 2.3, (2023, 4): 2.4,
    (2023, 5): 0.0, (2023, 6): 3.9, (2023, 7): 9.5, (2023, 8): 9.1,
    (2023, 9): 4.8, (2023, 10): 3.4, (2023, 11): 3.3, (2023, 12): 2.9,
    (2024, 1): 6.7, (2024, 2): 4.5, (2024, 3): 3.2, (2024, 4): 3.2,
    (2024, 5): 3.4, (2024, 6): 1.6, (2024, 7): 3.2, (2024, 8): 2.5,
    (2024, 9): 3.0, (2024, 10): 2.9, (2024, 11): 2.2, (2024, 12): 1.0,
    (2025, 1): 5.0, (2025, 2): 3.5, (2025, 3): 2.8, (2025, 4): 2.5,
    (2025, 5): 2.2, (2025, 6): 2.0, (2025, 7): 2.5, (2025, 8): 2.3,
    (2025, 9): 2.0, (2025, 10): 1.8, (2025, 11): 1.5, (2025, 12): 1.2,
}


def _get_min_wage(year: int, month: int) -> float:
    wages = MIN_WAGE.get(year, {})
    result = 10008
    for m, w in sorted(wages.items()):
        if month >= m:
            result = w
    return float(result)


def _pick_tenants() -> list[dict]:
    """Her kategoriden rastgele kiracilari sec."""
    tenants = []
    tenant_id = 0
    for category in CATEGORIES:
        brands = BRANDS[category]
        # Her kategoriden 5-10 marka sec (toplam ~60-70)
        max_count = min(10, len(brands))
        min_count = min(5, max_count)
        count = random.randint(min_count, max_count) if min_count < max_count else max_count
        selected = random.sample(brands, count)
        params = CATEGORY_PARAMS[category]

        for name in selected:
            tenant_id += 1
            area = random.randint(*params["area_range"])
            rent_per_sqm = random.uniform(*params["rent_sqm"])
            share_pct = random.uniform(*params["share_pct"])
            floor = random.choices([0, 1, 2, 3], weights=[0.35, 0.30, 0.25, 0.10])[0]

            # Sozlesme sureleri
            lease_start = date(
                random.choice([2021, 2022, 2023]),
                random.randint(1, 12),
                1,
            )
            lease_years = random.choice([3, 5, 7, 10])
            lease_end = date(
                min(lease_start.year + lease_years, 2028),
                lease_start.month,
                1,
            )

            tenants.append({
                "tenant_id": tenant_id,
                "name": name,
                "category": category,
                "floor": floor,
                "area_sqm": area,
                "lease_start": lease_start,
                "lease_end": lease_end,
                "fixed_rent_tl": round(area * rent_per_sqm, -2),  # yuvarla
                "revenue_share_pct": round(share_pct, 3),
                "status": "active",
                # Dahili parametreler (DB'ye yazilmaz)
                "_base_revenue": params["base_revenue"] * (area / np.mean(params["area_range"])),
                "_seasonality": params["seasonality"],
                "_volatility": params["volatility"],
                "_is_churning": False,
            })

    # 6-8 kiraciya churn sinyali ekle
    churn_count = random.randint(6, 8)
    churn_ids = random.sample(range(len(tenants)), churn_count)
    for idx in churn_ids:
        tenants[idx]["_is_churning"] = True
        tenants[idx]["status"] = "at_risk"

    return tenants


def _generate_revenue(tenant: dict, year: int, month: int, month_idx: int) -> dict:
    """Bir kiraci icin bir aylik ciro verisi uret."""
    base = tenant["_base_revenue"]

    # Yillik enflasyon bazli buyume (~%40-50 nominal)
    yearly_growth = 1 + 0.04 * month_idx  # aylik ~%4 kumulatif nominal buyume
    base *= (1 + yearly_growth * 0.01)

    # Mevsimsellik
    season_factor = MONTHLY_SEASONALITY[month]
    season_strength = tenant["_seasonality"]
    seasonal = 1 + (season_factor - 1) * season_strength

    # Ramazan etkisi (yeme-icme duser, giyim artar bayramda)
    ramadan_factor = 1.0
    if is_ramadan_month(year, month):
        if tenant["category"] == "Yiyecek-Icecek":
            ramadan_factor = 0.85
        elif tenant["category"] == "Giyim":
            ramadan_factor = 1.05
    if is_bayram_month(year, month):
        ramadan_factor *= 1.15  # Bayram alisverisi

    # Okul tatili etkisi
    school_factor = 1.0
    if is_school_holiday(month):
        if tenant["category"] == "Eglence":
            school_factor = 1.25
        elif tenant["category"] in ("Giyim", "Spor"):
            school_factor = 1.05

    # Churn sinyali: son 12 ayda giderek dusen ciro
    churn_factor = 1.0
    if tenant["_is_churning"] and month_idx > 20:
        decline_months = month_idx - 20
        churn_factor = max(0.4, 1 - decline_months * 0.04)

    # Rastgele gurultu
    noise = np.random.normal(1.0, tenant["_volatility"])

    gross_revenue = base * seasonal * ramadan_factor * school_factor * churn_factor * noise
    gross_revenue = max(gross_revenue * 0.3, gross_revenue)  # minimum sinir

    # Kira hesapla: max(sabit, ciro payi)
    fixed = tenant["fixed_rent_tl"]
    share = gross_revenue * tenant["revenue_share_pct"]
    rent = max(fixed, share)

    # Gecikme gunu: churn olanlarda artan gecikme
    if tenant["_is_churning"] and month_idx > 22:
        days_late = random.choices(
            [0, 5, 10, 15, 25, 35],
            weights=[0.1, 0.15, 0.2, 0.25, 0.2, 0.1],
        )[0]
    else:
        days_late = random.choices(
            [0, 0, 0, 0, 0, 3, 5, 10],
            weights=[0.5, 0.1, 0.1, 0.05, 0.05, 0.1, 0.05, 0.05],
        )[0]

    return {
        "tenant_id": tenant["tenant_id"],
        "year_month": f"{year:04d}-{month:02d}",
        "gross_revenue_tl": round(gross_revenue, 2),
        "rent_collected_tl": round(rent, 2),
        "days_late_payment": days_late,
        "is_open": True,
    }


def _generate_foot_traffic(year: int, month: int) -> list[dict]:
    """Bir ay icin gunluk saatlik trafik verisi uret."""
    rows = []
    month_start = date(year, month, 1)
    if month == 12:
        month_end = date(year + 1, 1, 1)
    else:
        month_end = date(year, month + 1, 1)

    current = month_start
    while current < month_end:
        weekday = current.weekday()  # 0=Pazartesi
        is_weekend = weekday >= 5

        for hour in range(10, 23):  # AVM 10:00-22:00
            # Baz trafik profili (saatlik)
            if hour < 12:
                base = 200
            elif hour < 14:
                base = 500  # ogle
            elif hour < 17:
                base = 400
            elif hour < 20:
                base = 600  # aksam pik
            else:
                base = 300

            if is_weekend:
                base = int(base * 1.6)

            # Mevsimsellik
            base = int(base * MONTHLY_SEASONALITY.get(month, 1.0))

            for entrance in ENTRANCES:
                entrance_weight = {
                    "ana_giris": 0.40,
                    "otopark_kuzey": 0.25,
                    "otopark_guney": 0.15,
                    "metro": 0.20,
                }[entrance]
                count = int(base * entrance_weight * np.random.uniform(0.8, 1.2))
                rows.append({
                    "date": current,
                    "hour": hour,
                    "entrance_id": entrance,
                    "visitor_count": max(0, count),
                })

        current += timedelta(days=1)

    return rows


def _generate_external_factors() -> list[dict]:
    """Makroekonomik ve takvim verileri."""
    rows = []
    for year in range(SEED_START_YEAR, SEED_END_YEAR + 1):
        for month in range(1, 13):
            ym = f"{year:04d}-{month:02d}"
            rows.append({
                "year_month": ym,
                "is_ramadan": is_ramadan_month(year, month),
                "is_bayram": is_bayram_month(year, month),
                "school_holiday": is_school_holiday(month),
                "min_wage_tl": _get_min_wage(year, month),
                "usd_try_rate": USD_TRY.get((year, month), 35.0),
                "inflation_pct": INFLATION.get((year, month), 2.5),
                "avg_temperature": MONTHLY_AVG_TEMP.get(month, 15.0),
            })
    return rows


def _generate_market_benchmarks() -> list[dict]:
    """Sektor karsilastirma verileri."""
    rows = []
    for year in range(SEED_START_YEAR, SEED_END_YEAR + 1):
        year_mult = 1 + (year - SEED_START_YEAR) * 0.40  # yillik %40 enflasyon etkisi
        for category in CATEGORIES:
            params = CATEGORY_PARAMS[category]
            avg_area = np.mean(params["area_range"])
            rows.append({
                "year": year,
                "category": category,
                "avg_rent_per_sqm": round(np.mean(params["rent_sqm"]) * year_mult, 2),
                "avg_occupancy_pct": round(random.uniform(0.85, 0.95), 3),
                "avg_revenue_per_sqm": round(
                    params["base_revenue"] / avg_area * year_mult * random.uniform(0.9, 1.1), 2
                ),
            })
    return rows


def seed_database():
    """Ana seed fonksiyonu - tum tablolari doldurur."""
    engine = get_engine()
    create_all_tables(engine)

    from sqlalchemy.orm import Session as SessionClass
    session = SessionClass(bind=engine)

    # Mevcut verileri temizle
    session.query(MonthlyRevenue).delete()
    session.query(FootTraffic).delete()
    session.query(ExternalFactor).delete()
    session.query(MarketBenchmark).delete()
    session.query(Tenant).delete()
    session.commit()

    print("Kiracilari olusturuluyor...")
    tenants = _pick_tenants()
    for t in tenants:
        db_tenant = Tenant(
            tenant_id=t["tenant_id"],
            name=t["name"],
            category=t["category"],
            floor=t["floor"],
            area_sqm=t["area_sqm"],
            lease_start=t["lease_start"],
            lease_end=t["lease_end"],
            fixed_rent_tl=t["fixed_rent_tl"],
            revenue_share_pct=t["revenue_share_pct"],
            status=t["status"],
        )
        session.add(db_tenant)
    session.commit()
    print(f"  {len(tenants)} kiraci olusturuldu.")

    print("Aylik ciro verileri olusturuluyor...")
    month_idx = 0
    revenue_count = 0
    for year in range(SEED_START_YEAR, SEED_END_YEAR + 1):
        for month in range(1, 13):
            for t in tenants:
                rev = _generate_revenue(t, year, month, month_idx)
                session.add(MonthlyRevenue(**rev))
                revenue_count += 1
            month_idx += 1
    session.commit()
    print(f"  {revenue_count} ciro kaydi olusturuldu.")

    print("Yaya trafigi verileri olusturuluyor...")
    traffic_count = 0
    for year in range(SEED_START_YEAR, SEED_END_YEAR + 1):
        for month in range(1, 13):
            rows = _generate_foot_traffic(year, month)
            for r in rows:
                session.add(FootTraffic(**r))
                traffic_count += 1
            # Her ay commit (bellek tasarruf)
            session.commit()
    print(f"  {traffic_count} trafik kaydi olusturuldu.")

    print("Dis faktorler olusturuluyor...")
    for ef in _generate_external_factors():
        session.add(ExternalFactor(**ef))
    session.commit()
    print(f"  {len(_generate_external_factors())} dis faktor kaydi olusturuldu.")

    print("Pazar benchmark verileri olusturuluyor...")
    benchmarks = _generate_market_benchmarks()
    for bm in benchmarks:
        session.add(MarketBenchmark(**bm))
    session.commit()
    print(f"  {len(benchmarks)} benchmark kaydi olusturuldu.")

    session.close()
    print("\nSeed tamamlandi!")


if __name__ == "__main__":
    seed_database()
