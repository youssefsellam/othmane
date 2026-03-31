"""
Auto Deal Finder - Storage and Database Models
"""

from datetime import datetime
from typing import Optional, List
from enum import Enum

from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, Text, Index, ForeignKey, Enum as SQLEnum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

from auto_deal_finder.config import get_settings

Base = declarative_base()


class SourceEnum(str, Enum):
    """Enum for car sources"""
    CLICKAR = "clickar"
    AUTO1 = "auto1"
    BCA = "bca"
    FALLCO = "fallco"


class FuelType(str, Enum):
    """Fuel types"""
    BENZINA = "benzina"
    DIESEL = "diesel"
    IBRIDA = "ibrida"
    ELETTRICA = "elettrica"
    GPL = "gpl"
    METANO = "metano"
    ALTRO = "altro"


class TransmissionType(str, Enum):
    """Transmission types"""
    MANUALE = "manuale"
    AUTOMATICO = "automatico"
    ALTRO = "altro"


class CarAd(Base):
    """Car advertisement model"""
    __tablename__ = "car_ads"
    
    id = Column(Integer, primary_key=True)
    ad_id = Column(String(255), unique=True, nullable=False, index=True)
    source = Column(SQLEnum(SourceEnum), nullable=False, index=True)
    
    # Basic info
    title = Column(String(500))
    brand = Column(String(100), index=True)
    model = Column(String(100), index=True)
    trim = Column(String(200))  # Allestimento
    
    # Technical specs
    year = Column(Integer, index=True)
    mileage = Column(Integer, index=True)
    fuel_type = Column(SQLEnum(FuelType))
    transmission = Column(SQLEnum(TransmissionType))
    engine_capacity = Column(Float)  # Cilindrata
    power = Column(Integer)  # Potenza in CV
    
    # Price info
    current_price = Column(Float)
    starting_price = Column(Float)  # Base d'asta
    highest_bid = Column(Float)  # Miglior offerta
    
    # Auction info
    auction_end = Column(DateTime)
    location = Column(String(200))
    
    # Additional info
    owners_count = Column(Integer)  # Numero proprietari
    vin = Column(String(50))  # Telaio
    license_plate = Column(String(20))  # Targa
    
    # Condition
    description = Column(Text)
    has_damage = Column(Boolean, default=False)
    damage_details = Column(Text)
    vehicle_status = Column(String(100))  # stato veicolo
    
    # Financial
    vat_included = Column(Boolean, default=False)
    vat_amount = Column(Float)
    extra_costs = Column(Float)
    
    # Media
    images = Column(Text)  # JSON string of image URLs
    main_image = Column(String(500))
    
    # Metadata
    ad_url = Column(String(500), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_checked = Column(DateTime, default=datetime.utcnow)
    
    # Status
    is_active = Column(Boolean, default=True)
    is_notified = Column(Boolean, default=False)
    notification_sent_at = Column(DateTime)
    
    # Relationships
    market_comparisons = relationship("MarketComparison", back_populates="car_ad")
    price_history = relationship("PriceHistory", back_populates="car_ad")
    scores = relationship("DealScore", back_populates="car_ad")
    
    # Indexes
    __table_args__ = (
        Index('idx_source_brand_model', 'source', 'brand', 'model'),
        Index('idx_source_year_mileage', 'source', 'year', 'mileage'),
        Index('idx_active_notified', 'is_active', 'is_notified'),
    )


class MarketComparison(Base):
    """Market comparison data"""
    __tablename__ = "market_comparisons"
    
    id = Column(Integer, primary_key=True)
    car_ad_id = Column(Integer, ForeignKey('car_ads.id'), nullable=False)
    
    # Source
    market_source = Column(String(50), index=True)  # autoscout24, subito
    
    # Search criteria used
    search_brand = Column(String(100))
    search_model = Column(String(100))
    search_year_min = Column(Integer)
    search_year_max = Column(Integer)
    search_mileage_max = Column(Integer)
    search_fuel = Column(String(50))
    search_transmission = Column(String(50))
    
    # Results
    avg_price = Column(Float)
    median_price = Column(Float)
    low_price = Column(Float)
    high_price = Column(Float)
    comparables_count = Column(Integer)
    reliability_score = Column(Float)  # 0-100
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    car_ad = relationship("CarAd", back_populates="market_comparisons")


class PriceHistory(Base):
    """Price history tracking"""
    __tablename__ = "price_history"
    
    id = Column(Integer, primary_key=True)
    car_ad_id = Column(Integer, ForeignKey('car_ads.id'), nullable=False)
    
    price = Column(Float, nullable=False)
    price_type = Column(String(50))  # current_price, highest_bid, etc.
    recorded_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    car_ad = relationship("CarAd", back_populates="price_history")


class DealScore(Base):
    """Deal scoring results"""
    __tablename__ = "deal_scores"
    
    id = Column(Integer, primary_key=True)
    car_ad_id = Column(Integer, ForeignKey('car_ads.id'), nullable=False)
    
    # Scores
    total_score = Column(Integer)  # 0-100
    price_diff_score = Column(Integer)
    market_demand_score = Column(Integer)
    reliability_score = Column(Integer)
    mileage_score = Column(Integer)
    year_score = Column(Integer)
    comparables_score = Column(Integer)
    data_quality_score = Column(Integer)
    auction_expiry_score = Column(Integer)
    
    # Calculations
    estimated_resale_value = Column(Float)
    total_acquisition_cost = Column(Float)
    estimated_margin = Column(Float)
    roi_percent = Column(Float)
    net_margin = Column(Float)
    
    # Classification
    classification = Column(String(50))  # excellent, good, fair, poor
    risk_level = Column(String(50))  # low, medium, high
    
    # Notes
    risk_notes = Column(Text)
    opportunity_notes = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    car_ad = relationship("CarAd", back_populates="scores")


class NotificationLog(Base):
    """Notification sending log"""
    __tablename__ = "notification_log"
    
    id = Column(Integer, primary_key=True)
    car_ad_id = Column(Integer, ForeignKey('car_ads.id'), nullable=False)
    
    # Notification details
    notification_type = Column(String(50))  # immediate, digest, etc.
    channel = Column(String(50))  # telegram
    
    # Status
    sent_successfully = Column(Boolean, default=False)
    error_message = Column(Text)
    
    sent_at = Column(DateTime, default=datetime.utcnow)


class ScraperLog(Base):
    """Scraper execution log"""
    __tablename__ = "scraper_log"
    
    id = Column(Integer, primary_key=True)
    source = Column(String(50), nullable=False, index=True)
    
    # Execution details
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    duration_seconds = Column(Float)
    
    # Results
    ads_found = Column(Integer, default=0)
    new_ads = Column(Integer, default=0)
    errors = Column(Integer, default=0)
    
    # Status
    status = Column(String(50))  # success, partial, failed
    error_details = Column(Text)


# Database engine and session
_engine = None
_Session = None


def get_engine():
    """Get or create database engine"""
    global _engine
    if _engine is None:
        settings = get_settings()
        
        if settings.database.type == "sqlite":
            import os
            db_path = settings.database.path
            os.makedirs(os.path.dirname(db_path), exist_ok=True)
            db_url = f"sqlite:///{db_path}"
        else:
            db_url = (
                f"postgresql://{settings.database.username}:{settings.database.password}"
                f"@{settings.database.host}:{settings.database.port}/{settings.database.database}"
            )
        
        _engine = create_engine(db_url, echo=False)
    
    return _engine


def get_session():
    """Get database session"""
    global _Session
    if _Session is None:
        _Session = sessionmaker(bind=get_engine())
    return _Session()


def init_db():
    """Initialize database tables"""
    engine = get_engine()
    Base.metadata.create_all(engine)


def get_or_create(session, model, defaults=None, **kwargs):
    """Helper to get or create a database object"""
    instance = session.query(model).filter_by(**kwargs).first()
    if instance:
        return instance, False
    else:
        params = {**kwargs, **(defaults or {})}
        instance = model(**params)
        session.add(instance)
        session.commit()
        return instance, True