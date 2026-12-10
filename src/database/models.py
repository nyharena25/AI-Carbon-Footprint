"""
Database models — SQLAlchemy ORM + Pydantic schemas
Supports PostgreSQL (prod) and SQLite (dev/test)
"""

from __future__ import annotations
import os
from datetime import datetime
from typing import Optional, Any

from sqlalchemy import (
    create_engine, Column, String, Float, Integer,
    DateTime, JSON, ForeignKey, Text, Index
)
from sqlalchemy.orm import DeclarativeBase, relationship, sessionmaker
from pydantic import BaseModel, Field, ConfigDict


# ─── Engine Setup ─────────────────────────────────────────────────────────────

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./carbon_footprint.db"
)

# SQLite needs check_same_thread=False for FastAPI
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


# ─── ORM Models ───────────────────────────────────────────────────────────────

class CompanyORM(Base):
    __tablename__ = "companies"

    id            = Column(String(36), primary_key=True)
    name          = Column(String(255), nullable=False, unique=True)
    sector        = Column(String(100))
    country       = Column(String(10))
    employees     = Column(Integer)
    revenue_usd   = Column(Float)
    created_at    = Column(DateTime, default=datetime.utcnow)
    updated_at    = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    reports   = relationship("FootprintReportORM", back_populates="company",
                              cascade="all, delete-orphan")

    __table_args__ = (Index("ix_companies_name", "name"),)


class FootprintReportORM(Base):
    __tablename__ = "footprint_reports"

    id             = Column(String(36), primary_key=True)
    company_id     = Column(String(36), ForeignKey("companies.id"), nullable=False)
    reporting_year = Column(Integer, nullable=False)
    total_kgco2e   = Column(Float, default=0.0)
    scope1_kgco2e  = Column(Float, default=0.0)
    scope2_kgco2e  = Column(Float, default=0.0)
    scope3_kgco2e  = Column(Float, default=0.0)
    methodology    = Column(String(50), default="GHG Protocol")
    status         = Column(String(20), default="draft")   # draft | submitted | verified
    notes          = Column(Text)
    created_at     = Column(DateTime, default=datetime.utcnow)

    company    = relationship("CompanyORM", back_populates="reports")
    emissions  = relationship("EmissionEntryORM", back_populates="report",
                               cascade="all, delete-orphan")

    __table_args__ = (Index("ix_reports_company_year", "company_id", "reporting_year"),)


class EmissionEntryORM(Base):
    __tablename__ = "emission_entries"

    id               = Column(String(36), primary_key=True)
    report_id        = Column(String(36), ForeignKey("footprint_reports.id"), nullable=False)
    scope            = Column(Integer, nullable=False)     # 1, 2, or 3
    category         = Column(String(200), nullable=False)
    value_kgco2e     = Column(Float, nullable=False)
    unit             = Column(String(50))
    source           = Column(String(100), default="manual")  # manual | api_climatiq | api_carboninterface
    emission_factor  = Column(Float)
    quantity         = Column(Float)
    extra_metadata   = Column(JSON)
    created_at       = Column(DateTime, default=datetime.utcnow)

    report = relationship("FootprintReportORM", back_populates="emissions")


class DecarbonizationGoalORM(Base):
    __tablename__ = "decarbonization_goals"

    id             = Column(String(36), primary_key=True)
    company_id     = Column(String(36), ForeignKey("companies.id"), nullable=False)
    target_year    = Column(Integer, nullable=False)
    baseline_year  = Column(Integer, nullable=False)
    baseline_tco2e = Column(Float)
    target_tco2e   = Column(Float)
    reduction_pct  = Column(Float)        # e.g. 50.0 for 50% reduction
    framework      = Column(String(50))   # SBTi | Paris 1.5°C | Net Zero | Custom
    status         = Column(String(20), default="active")
    created_at     = Column(DateTime, default=datetime.utcnow)


def create_tables():
    Base.metadata.create_all(bind=engine)


def get_db():
    """FastAPI dependency — yields DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ─── Pydantic Schemas ─────────────────────────────────────────────────────────

class CompanyCreate(BaseModel):
    name: str
    sector: Optional[str] = None
    country: Optional[str] = "WORLD"
    employees: Optional[int] = None
    revenue_usd: Optional[float] = None


class CompanyRead(CompanyCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    created_at: datetime


class EmissionEntryCreate(BaseModel):
    scope: int = Field(..., ge=1, le=3)
    category: str
    value_kgco2e: float = Field(..., gt=0)
    unit: str
    source: str = "manual"
    emission_factor: Optional[float] = None
    quantity: Optional[float] = None
    extra_metadata: Optional[dict[str, Any]] = None


class FootprintReportCreate(BaseModel):
    company_id: str
    reporting_year: int = Field(..., ge=1990, le=2100)
    methodology: str = "GHG Protocol"
    notes: Optional[str] = None


class FootprintReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    company_id: str
    reporting_year: int
    total_kgco2e: float
    scope1_kgco2e: float
    scope2_kgco2e: float
    scope3_kgco2e: float
    methodology: str
    status: str
    created_at: datetime


# ─── Calculation Input Schemas ────────────────────────────────────────────────

class ElectricityInput(BaseModel):
    kwh: float = Field(..., gt=0, description="Energy consumed in kWh")
    country_code: str = Field("WORLD", description="ISO 3166-1 alpha-2 country code")
    method: str = Field("location_based", description="location_based or market_based")
    renewable_pct: float = Field(0.0, ge=0, le=100, description="Certified renewable share (%) for market_based")


class FuelInput(BaseModel):
    fuel_type: str = Field(..., description="petrol|diesel|natural_gas|lpg|coal|heating_oil|jet_fuel|wood_pellets")
    quantity: float = Field(..., gt=0, description="Quantity in native unit (litre/m3/kg)")


class RefrigerantInput(BaseModel):
    refrigerant: str = Field(..., description="R-410A|R-134a|R-32|R-404A|R-407C|R-290|CO2_R744")
    kg_leaked: float = Field(..., gt=0)


class FlightInput(BaseModel):
    distance_km: float = Field(..., gt=0)
    passengers: int = Field(1, ge=1)
    flight_class: str = Field("economy", description="economy|premium_economy|business|first")
    trips_per_year: int = Field(1, ge=1)
    include_radiative_forcing: bool = True


class TransportInput(BaseModel):
    vehicle_type: str
    km: float = Field(..., gt=0)
    occupancy: int = Field(1, ge=1)
    scope: Optional[int] = Field(None, ge=1, le=3)


class FreightInput(BaseModel):
    mode: str = Field(..., description="cargo_truck_full|cargo_rail|cargo_ship|cargo_air")
    tonne_km: float = Field(..., gt=0)


class CommuteInput(BaseModel):
    vehicle_type: str
    km_per_day: float = Field(..., gt=0)
    working_days: int = Field(220, ge=1, le=366)
    employees: int = Field(1, ge=1)


class CloudComputeInput(BaseModel):
    provider: str = Field("generic", description="aws|gcp|azure|generic")
    cpu_hours: float = Field(..., ge=0)
    gpu_type: Optional[str] = None
    gpu_hours: float = Field(0.0, ge=0)
    region_country: str = "WORLD"


class WasteInput(BaseModel):
    waste_kg: float = Field(..., gt=0)
    waste_type: str = Field("mixed", description="mixed|paper|food|plastic|electronic|glass|metal|compost|recycled")


class SpendInput(BaseModel):
    category: str
    amount_usd: float = Field(..., gt=0)


class DietInput(BaseModel):
    diet_type: str = Field(..., description="vegan|vegetarian|pescatarian|low_meat|average_meat|high_meat")
    adult_equivalents: float = Field(1.0, gt=0)


class LifestyleGoodsInput(BaseModel):
    level: str = Field("moderate", description="minimalist|moderate|frequent")
    adult_equivalents: float = Field(1.0, gt=0)


class CustomEmissionInput(BaseModel):
    scope: int = Field(..., ge=1, le=3)
    category: str
    value_kgco2e: float = Field(..., gt=0)
    unit: str = "kgCO2e"
    metadata: dict[str, Any] = Field(default_factory=dict)


class FullCalculationInput(BaseModel):
    company_name: str = ""
    reporting_year: int = 2025
    electricity: Optional[list[ElectricityInput]] = None
    fuels: Optional[list[FuelInput]] = None
    refrigerants: Optional[list[RefrigerantInput]] = None
    flights: Optional[list[FlightInput]] = None
    transport: Optional[list[TransportInput]] = None
    freight: Optional[list[FreightInput]] = None
    commute: Optional[list[CommuteInput]] = None
    cloud_compute: Optional[list[CloudComputeInput]] = None
    waste: Optional[list[WasteInput]] = None
    purchased_goods: Optional[list[SpendInput]] = None
    diet: Optional[list[DietInput]] = None
    lifestyle_goods: Optional[list[LifestyleGoodsInput]] = None
    custom_emissions: Optional[list[CustomEmissionInput]] = None


class CalculationResponse(BaseModel):
    company_name: str
    reporting_year: int
    total_kgco2e: float
    total_tco2e: float
    scope1_kgco2e: float
    scope2_kgco2e: float
    scope3_kgco2e: float
    scope1_pct: float
    scope2_pct: float
    scope3_pct: float
    equivalents: dict
    emissions: list[dict]
