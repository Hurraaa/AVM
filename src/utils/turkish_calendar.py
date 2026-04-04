"""Turk tatil takvimi ve ozel gunler."""

from datetime import date

# Ramazan bayrami baslangic tarihleri (1. gun)
RAMADAN_MONTHS = {
    2023: [(3, 23), (4, 21)],   # Ramazan: Mart-Nisan, Bayram: Nisan
    2024: [(3, 12), (4, 10)],
    2025: [(3, 1), (3, 30)],
    2026: [(2, 18), (3, 20)],
}

# Kurban bayrami baslangic tarihleri
EIDALADHA_DATES = {
    2023: (6, 28),
    2024: (6, 17),
    2025: (6, 6),
    2026: (5, 27),
}

# Okul tatil aylari (yaz tatili: Haziran ortasi - Eylul ortasi, yariyil: Ocak sonu - Subat)
SCHOOL_HOLIDAY_MONTHS = {1, 2, 6, 7, 8}


def is_ramadan_month(year: int, month: int) -> bool:
    dates = RAMADAN_MONTHS.get(year, [])
    return any(m == month for m, _ in dates)


def is_bayram_month(year: int, month: int) -> bool:
    dates = RAMADAN_MONTHS.get(year, [])
    eid = EIDALADHA_DATES.get(year)
    bayram_months = set()
    if dates:
        # Ramazan bayrami - Ramazan'in son gunu civari
        bayram_months.add(dates[-1][0])
    if eid:
        bayram_months.add(eid[0])
    return month in bayram_months


def is_school_holiday(month: int) -> bool:
    return month in SCHOOL_HOLIDAY_MONTHS


def get_turkish_holidays(year: int) -> list[date]:
    """Yilin resmi tatil gunlerini dondurur."""
    holidays = [
        date(year, 1, 1),    # Yilbasi
        date(year, 4, 23),   # Ulusal Egemenlik
        date(year, 5, 1),    # Isci Bayrami
        date(year, 5, 19),   # Ataturk'u Anma
        date(year, 7, 15),   # Demokrasi Bayrami
        date(year, 8, 30),   # Zafer Bayrami
        date(year, 10, 29),  # Cumhuriyet Bayrami
    ]
    return holidays


# Istanbul icin ortalama aylik sicakliklar (Celsius)
MONTHLY_AVG_TEMP = {
    1: 6.0, 2: 6.5, 3: 8.5, 4: 13.0, 5: 17.5, 6: 22.5,
    7: 25.0, 8: 25.0, 9: 21.5, 10: 16.5, 11: 12.0, 12: 8.0,
}
