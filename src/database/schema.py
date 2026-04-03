from sqlalchemy import (
    Column, Integer, Float, Text, Boolean, Date, ForeignKey,
    create_engine,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Tenant(Base):
    __tablename__ = "tenants"

    tenant_id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(Text, nullable=False)
    category = Column(Text, nullable=False)
    floor = Column(Integer, nullable=False)
    area_sqm = Column(Float, nullable=False)
    lease_start = Column(Date, nullable=False)
    lease_end = Column(Date, nullable=False)
    fixed_rent_tl = Column(Float, nullable=False)
    revenue_share_pct = Column(Float, nullable=False)
    status = Column(Text, nullable=False, default="active")

    revenues = relationship("MonthlyRevenue", back_populates="tenant")


class MonthlyRevenue(Base):
    __tablename__ = "monthly_revenue"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.tenant_id"), nullable=False)
    year_month = Column(Text, nullable=False)
    gross_revenue_tl = Column(Float, nullable=False)
    rent_collected_tl = Column(Float, nullable=False)
    days_late_payment = Column(Integer, nullable=False, default=0)
    is_open = Column(Boolean, nullable=False, default=True)

    tenant = relationship("Tenant", back_populates="revenues")


class FootTraffic(Base):
    __tablename__ = "foot_traffic"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False)
    hour = Column(Integer, nullable=False)
    entrance_id = Column(Text, nullable=False)
    visitor_count = Column(Integer, nullable=False)


class ExternalFactor(Base):
    __tablename__ = "external_factors"

    year_month = Column(Text, primary_key=True)
    is_ramadan = Column(Boolean, nullable=False, default=False)
    is_bayram = Column(Boolean, nullable=False, default=False)
    school_holiday = Column(Boolean, nullable=False, default=False)
    min_wage_tl = Column(Float, nullable=False)
    usd_try_rate = Column(Float, nullable=False)
    inflation_pct = Column(Float, nullable=False)
    avg_temperature = Column(Float, nullable=False)


class MarketBenchmark(Base):
    __tablename__ = "market_benchmarks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    year = Column(Integer, nullable=False)
    category = Column(Text, nullable=False)
    avg_rent_per_sqm = Column(Float, nullable=False)
    avg_occupancy_pct = Column(Float, nullable=False)
    avg_revenue_per_sqm = Column(Float, nullable=False)


def create_all_tables(engine):
    Base.metadata.create_all(engine)
