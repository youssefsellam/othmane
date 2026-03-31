"""
Auto Deal Finder - Base Scraper
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

from auto_deal_finder.config import get_settings, SourceConfig
from auto_deal_finder.storage.models import CarAd, SourceEnum


logger = logging.getLogger(__name__)


@dataclass
class CarAdData:
    """Data class for car advertisement"""
    # Required fields
    ad_id: str
    source: str
    ad_url: str
    
    # Optional fields
    title: Optional[str] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    trim: Optional[str] = None
    year: Optional[int] = None
    mileage: Optional[int] = None
    fuel_type: Optional[str] = None
    transmission: Optional[str] = None
    engine_capacity: Optional[float] = None
    power: Optional[int] = None
    
    current_price: Optional[float] = None
    starting_price: Optional[float] = None
    highest_bid: Optional[float] = None
    
    auction_end: Optional[datetime] = None
    location: Optional[str] = None
    
    owners_count: Optional[int] = None
    vin: Optional[str] = None
    license_plate: Optional[str] = None
    
    description: Optional[str] = None
    has_damage: bool = False
    damage_details: Optional[str] = None
    vehicle_status: Optional[str] = None
    
    vat_included: bool = False
    vat_amount: Optional[float] = None
    extra_costs: Optional[float] = None
    
    images: List[str] = field(default_factory=list)
    main_image: Optional[str] = None
    
    # Raw data for debugging
    raw_data: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'ad_id': self.ad_id,
            'source': self.source,
            'ad_url': self.ad_url,
            'title': self.title,
            'brand': self.brand,
            'model': self.model,
            'trim': self.trim,
            'year': self.year,
            'mileage': self.mileage,
            'fuel_type': self.fuel_type,
            'transmission': self.transmission,
            'engine_capacity': self.engine_capacity,
            'power': self.power,
            'current_price': self.current_price,
            'starting_price': self.starting_price,
            'highest_bid': self.highest_bid,
            'auction_end': self.auction_end,
            'location': self.location,
            'owners_count': self.owners_count,
            'vin': self.vin,
            'license_plate': self.license_plate,
            'description': self.description,
            'has_damage': self.has_damage,
            'damage_details': self.damage_details,
            'vehicle_status': self.vehicle_status,
            'vat_included': self.vat_included,
            'vat_amount': self.vat_amount,
            'extra_costs': self.extra_costs,
            'images': self.images,
            'main_image': self.main_image,
        }


class BaseScraper(ABC):
    """Base class for all scrapers"""
    
    def __init__(self, config: SourceConfig):
        self.config = config
        self.settings = get_settings()
        self.session = requests.Session()
        self.session.headers.update(self._get_headers())
        
    def _get_headers(self) -> Dict[str, str]:
        """Get HTTP headers"""
        return {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'it-IT,it;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        }
    
    def _make_request(self, url: str, method: str = 'GET', **kwargs) -> Optional[requests.Response]:
        """Make HTTP request with retry logic"""
        @retry(
            stop=stop_after_attempt(self.config.max_retries),
            wait=wait_exponential(multiplier=1, min=2, max=10)
        )
        def _request():
            response = self.session.request(
                method, url,
                timeout=self.config.timeout,
                **kwargs
            )
            response.raise_for_status()
            return response
        
        try:
            return _request()
        except Exception as e:
            logger.error(f"Request failed for {url}: {e}")
            return None
    
    def _parse_html(self, html: str) -> BeautifulSoup:
        """Parse HTML content"""
        return BeautifulSoup(html, 'lxml')
    
    @abstractmethod
    def fetch_ads(self, filters: Optional[Dict] = None) -> List[CarAdData]:
        """Fetch all ads from source"""
        pass
    
    @abstractmethod
    def fetch_ad_details(self, ad_url: str) -> Optional[CarAdData]:
        """Fetch details for a single ad"""
        pass
    
    def login(self) -> bool:
        """Login to source if required"""
        if not self.config.requires_login:
            return True
        
        logger.info(f"Login not implemented for {self.config.name}")
        return False
    
    def _convert_to_db_model(self, ad_data: CarAdData) -> CarAd:
        """Convert CarAdData to database model"""
        # Map source string to enum
        source_map = {
            'clickar': SourceEnum.CLICKAR,
            'auto1': SourceEnum.AUTO1,
            'bca': SourceEnum.BCA,
            'fallco': SourceEnum.FALLCO,
        }
        
        return CarAd(
            ad_id=ad_data.ad_id,
            source=source_map.get(ad_data.source.lower(), SourceEnum.CLICKAR),
            title=ad_data.title,
            brand=ad_data.brand,
            model=ad_data.model,
            trim=ad_data.trim,
            year=ad_data.year,
            mileage=ad_data.mileage,
            fuel_type=ad_data.fuel_type,
            transmission=ad_data.transmission,
            engine_capacity=ad_data.engine_capacity,
            power=ad_data.power,
            current_price=ad_data.current_price,
            starting_price=ad_data.starting_price,
            highest_bid=ad_data.highest_bid,
            auction_end=ad_data.auction_end,
            location=ad_data.location,
            owners_count=ad_data.owners_count,
            vin=ad_data.vin,
            license_plate=ad_data.license_plate,
            description=ad_data.description,
            has_damage=ad_data.has_damage,
            damage_details=ad_data.damage_details,
            vehicle_status=ad_data.vehicle_status,
            vat_included=ad_data.vat_included,
            vat_amount=ad_data.vat_amount,
            extra_costs=ad_data.extra_costs,
            images=','.join(ad_data.images) if ad_data.images else None,
            main_image=ad_data.main_image,
            ad_url=ad_data.ad_url,
        )
    
    def _normalize_fuel_type(self, fuel: str) -> Optional[str]:
        """Normalize fuel type"""
        fuel = fuel.lower() if fuel else ""
        fuel_map = {
            'benzina': 'benzina',
            'gasoline': 'benzina',
            'petrol': 'benzina',
            'diesel': 'diesel',
            'gasolio': 'diesel',
            'hybrid': 'ibrida',
            'ibrida': 'ibrida',
            'electric': 'elettrica',
            'elettrica': 'elettrica',
            'ev': 'elettrica',
            'gpl': 'gpl',
            'lpg': 'gpl',
            'metano': 'metano',
            'cng': 'metano',
        }
        return fuel_map.get(fuel, 'altro')
    
    def _normalize_transmission(self, trans: str) -> Optional[str]:
        """Normalize transmission type"""
        trans = trans.lower() if trans else ""
        if 'auto' in trans:
            return 'automatico'
        return 'manuale'
    
    def _parse_price(self, price_str: str) -> Optional[float]:
        """Parse price string to float"""
        if not price_str:
            return None
        
        # Remove currency symbols and whitespace
        price_str = price_str.replace('€', '').replace('.', '').replace(',', '.').strip()
        
        try:
            return float(price_str)
        except (ValueError, AttributeError):
            return None
    
    def _parse_year(self, year_str: str) -> Optional[int]:
        """Parse year string"""
        if not year_str:
            return None
        
        try:
            year = int(year_str)
            if 1900 <= year <= datetime.now().year + 1:
                return year
        except (ValueError, TypeError):
            pass
        return None
    
    def _parse_mileage(self, mileage_str: str) -> Optional[int]:
        """Parse mileage string"""
        if not mileage_str:
            return None
        
        # Remove whitespace and units
        mileage_str = mileage_str.replace('km', '').replace('.', '').strip()
        
        try:
            return int(mileage_str)
        except (ValueError, TypeError):
            return None