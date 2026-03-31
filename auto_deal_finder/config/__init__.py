"""
Auto Deal Finder - Configuration Module
"""

from pathlib import Path
from typing import List, Optional
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings
from functools import lru_cache


# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent


class DatabaseConfig(BaseModel):
    """Database configuration"""
    type: str = "sqlite"  # sqlite or postgresql
    path: str = str(PROJECT_ROOT / "data" / "auto_deal_finder.db")
    host: Optional[str] = None
    port: Optional[int] = None
    username: Optional[str] = None
    password: Optional[str] = None
    database: Optional[str] = None


class TelegramConfig(BaseModel):
    """Telegram notification configuration"""
    enabled: bool = True
    bot_token: str = ""
    chat_id: str = ""
    notify_immediately: bool = True
    notify_daily_digest: bool = True
    digest_time: str = "09:00"
    min_score_for_immediate: int = 75
    top_deals_count: int = 10


class SourceConfig(BaseModel):
    """Configuration for a single source"""
    enabled: bool = True
    name: str
    base_url: str
    requires_login: bool = False
    username: Optional[str] = None
    password: Optional[str] = None
    use_playwright: bool = False
    timeout: int = 30
    max_retries: int = 3


class SourcesConfig(BaseModel):
    """All source configurations"""
    clickar: SourceConfig = SourceConfig(
        name="Clickar",
        base_url="https://www.clickar.com",
        requires_login=True,
        use_playwright=True
    )
    auto1: SourceConfig = SourceConfig(
        name="AUTO1",
        base_url="https://www.auto1.com",
        requires_login=True,
        use_playwright=True
    )
    bca: SourceConfig = SourceConfig(
        name="BCA",
        base_url="https://www.bca-aste.it",
        requires_login=True,
        use_playwright=True
    )
    fallco: SourceConfig = SourceConfig(
        name="Fallco Aste",
        base_url="https://www.fallcoaste.it",
        requires_login=False,
        use_playwright=False
    )


class MarketSourceConfig(BaseModel):
    """Configuration for market comparison sources"""
    autoscout24: SourceConfig = SourceConfig(
        name="AutoScout24",
        base_url="https://www.autoscout24.it",
        requires_login=False,
        use_playwright=True
    )
    subito: SourceConfig = SourceConfig(
        name="Subito",
        base_url="https://www.subito.it",
        requires_login=False,
        use_playwright=False
    )


class FilterConfig(BaseModel):
    """Filter configuration for car searches"""
    # Brands and models
    preferred_brands: List[str] = []
    preferred_models: List[str] = []
    excluded_models: List[str] = []
    
    # Price and mileage
    max_price: Optional[float] = None
    max_mileage: Optional[int] = None
    min_year: Optional[int] = None
    
    # Fuel and transmission
    preferred_fuel_types: List[str] = []  # benzina, diesel, ibrida, elettrica
    preferred_transmission: List[str] = []  # manuale, automatico
    
    # Profit filters
    min_expected_margin: float = 500
    min_expected_roi: float = 5.0
    
    # Exclusions
    exclude_damaged: bool = True
    exclude_incomplete: bool = True
    exclude_with_loan: bool = True
    
    # Priority brands (higher weight in scoring)
    priority_brands: List[str] = []


class ScoringConfig(BaseModel):
    """Scoring configuration"""
    # Weights for different factors (must sum to 100)
    price_diff_weight: int = 30
    market_demand_weight: int = 15
    reliability_weight: int = 15
    mileage_weight: int = 10
    year_weight: int = 10
    comparables_weight: int = 10
    data_quality_weight: int = 5
    auction_expiry_weight: int = 5
    
    # Score thresholds
    excellent_threshold: int = 90
    good_threshold: int = 75
    fair_threshold: int = 60
    
    # Risk assessment
    high_risk_indicators: List[str] = [
        "incidentato",
        "danneggiato",
        "problemi documentali",
        "targa non disponibile"
    ]


class SchedulerConfig(BaseModel):
    """Scheduler configuration"""
    enabled: bool = True
    interval_minutes: int = 30
    max_concurrent_scrapers: int = 2
    
    # Market comparison schedule (less frequent)
    market_check_interval_hours: int = 2


class LoggingConfig(BaseModel):
    """Logging configuration"""
    level: str = "INFO"
    format: str = "%(asctime)s | %(name)s | %(levelname)s | %(message)s"
    file_path: str = str(PROJECT_ROOT / "logs" / "app.log")
    max_file_size_mb: int = 10
    backup_count: int = 5
    console_output: bool = True


class Settings(BaseSettings):
    """Main application settings"""
    app_name: str = "Auto Deal Finder"
    version: str = "1.0.0"
    environment: str = "development"  # development, production
    
    database: DatabaseConfig = DatabaseConfig()
    telegram: TelegramConfig = TelegramConfig()
    sources: SourcesConfig = SourcesConfig()
    market_sources: MarketSourceConfig = MarketSourceConfig()
    filters: FilterConfig = FilterConfig()
    scoring: ScoringConfig = ScoringConfig()
    scheduler: SchedulerConfig = SchedulerConfig()
    logging: LoggingConfig = LoggingConfig()
    
    class Config:
        env_file = ".env"
        env_nested_delimiter = "__"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()