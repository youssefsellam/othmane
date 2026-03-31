"""
Auto Deal Finder - AutoScout24 Market Scraper
"""

import json
import logging
from typing import List, Optional, Dict
from dataclasses import dataclass

from auto_deal_finder.scrapers.base import BaseScraper, CarAdData
from auto_deal_finder.config import get_settings


logger = logging.getLogger(__name__)


@dataclass
class MarketComparisonResult:
    """Result of market comparison search"""
    market_source: str
    search_brand: str
    search_model: str
    search_year_min: Optional[int] = None
    search_year_max: Optional[int] = None
    search_mileage_max: Optional[int] = None
    search_fuel: Optional[str] = None
    search_transmission: Optional[str] = None
    
    avg_price: Optional[float] = None
    median_price: Optional[float] = None
    low_price: Optional[float] = None
    high_price: Optional[float] = None
    comparables_count: int = 0
    reliability_score: float = 0.0
    
    # Individual listings found
    listings: List[CarAdData] = None
    
    def __post_init__(self):
        if self.listings is None:
            self.listings = []


class AutoScout24Scraper(BaseScraper):
    """Scraper for AutoScout24 market data"""
    
    def __init__(self):
        settings = get_settings()
        super().__init__(settings.market_sources.autoscout24)
        self.base_url = settings.market_sources.autoscout24.base_url
    
    def search_comparables(
        self,
        brand: str,
        model: str,
        year: Optional[int] = None,
        mileage: Optional[int] = None,
        fuel_type: Optional[str] = None,
        transmission: Optional[str] = None,
        max_results: int = 50
    ) -> MarketComparisonResult:
        """Search for comparable vehicles on AutoScout24"""
        result = MarketComparisonResult(
            market_source='autoscout24',
            search_brand=brand,
            search_model=model,
        )
        
        if not brand or not model:
            logger.warning("Brand and model required for market search")
            return result
        
        try:
            # Build search URL
            search_url = self._build_search_url(
                brand, model, year, mileage, fuel_type, transmission
            )
            
            logger.info(f"Searching AutoScout24: {search_url}")
            
            response = self._make_request(search_url)
            if not response:
                return result
            
            # Parse response
            listings = self._parse_listings(response.text)
            
            if listings:
                result.listings = listings
                result.comparables_count = len(listings)
                
                # Calculate statistics
                prices = [ad.current_price for ad in listings if ad.current_price]
                if prices:
                    result.avg_price = sum(prices) / len(prices)
                    result.median_price = self._calculate_median(prices)
                    result.low_price = min(prices)
                    result.max_price = max(prices)
                    
                    # Calculate reliability based on number of comparables
                    result.reliability_score = self._calculate_reliability(
                        len(prices), year, mileage
                    )
                
                # Set search parameters
                result.search_year_min = year - 2 if year else None
                result.search_year_max = year + 2 if year else None
                result.search_mileage_max = mileage + 20000 if mileage else None
                result.search_fuel = fuel_type
                result.search_transmission = transmission
                
        except Exception as e:
            logger.error(f"Error searching AutoScout24: {e}")
        
        return result
    
    def _build_search_url(
        self,
        brand: str,
        model: str,
        year: Optional[int],
        mileage: Optional[int],
        fuel_type: Optional[str],
        transmission: Optional[str]
    ) -> str:
        """Build search URL with parameters"""
        # Build base URL
        url = f"{self.base_url}/auto/"
        
        # Add brand and model
        brand_model = f"{brand.lower()}-{model.lower().replace(' ', '-')}"
        url += brand_model
        
        # Add query parameters
        params = []
        
        if year:
            params.append(f"ymin={year-2}")
            params.append(f"ymax={year+2}")
        
        if mileage:
            params.append(f"km={mileage-10000},{mileage+10000}")
        
        if fuel_type:
            fuel_map = {
                'benzina': '1',
                'diesel': '2',
                'ibrida': '3',
                'elettrica': '4',
                'gpl': '5',
                'metano': '6',
            }
            fuel_id = fuel_map.get(fuel_type.lower())
            if fuel_id:
                params.append(f"fuel={fuel_id}")
        
        if transmission:
            trans_map = {
                'manuale': '1',
                'automatico': '2',
            }
            trans_id = trans_map.get(transmission.lower())
            if trans_id:
                params.append(f"gear={trans_id}")
        
        if params:
            url += '?' + '&'.join(params)
        
        return url
    
    def _parse_listings(self, html: str) -> List[CarAdData]:
        """Parse search results"""
        listings = []
        soup = self._parse_html(html)
        
        # Find listing items - adjust selector based on actual site
        items = soup.select('.listing-item, .cld-brief-item, [data-listing-id]')
        
        for item in items[:50]:  # Limit to 50 results
            try:
                listing = self._parse_single_listing(item)
                if listing and listing.current_price:
                    listings.append(listing)
            except Exception as e:
                logger.debug(f"Error parsing AutoScout24 listing: {e}")
        
        return listings
    
    def _parse_single_listing(self, item) -> Optional[CarAdData]:
        """Parse a single listing item"""
        # Try different selectors for different page versions
        ad_id = (
            item.get('data-listing-id') or 
            item.get('data-id') or
            item.select_one('a[data-link]')
        )
        
        # Get title
        title_elem = item.select_one('.cld-title, .title, h3')
        title = title_elem.get_text(strip=True) if title_elem else ''
        
        # Get price
        price_elem = item.select_one('.cld-price, .price, [data-price]')
        price_str = price_elem.get_text(strip=True) if price_elem else ''
        
        # Get details
        details = {}
        for detail in item.select('.cld-details-item, .detail-item'):
            label = detail.select_one('.label')
            value = detail.select_one('.value')
            if label and value:
                details[label.get_text(strip=True).lower()] = value.get_text(strip=True)
        
        # Get link
        link_elem = item.select_one('a[href]')
        ad_url = link_elem.get('href', '') if link_elem else ''
        if ad_url and not ad_url.startswith('http'):
            ad_url = f"{self.base_url}{ad_url}"
        
        return CarAdData(
            ad_id=str(ad_id) if ad_id else title[:20],
            source='autoscout24',
            ad_url=ad_url,
            title=title,
            brand=self._extract_brand(title),
            model=self._extract_model(title),
            year=self._parse_year(details.get('anno', details.get('year', ''))),
            mileage=self._parse_mileage(details.get('chilometri', details.get('km', ''))),
            fuel_type=self._normalize_fuel_type(details.get('carburante', '')),
            transmission=self._normalize_transmission(details.get('cambio', '')),
            current_price=self._parse_price(price_str),
            main_image=item.select_one('img[data-src], img[src]').get('src') if item.select_one('img') else None,
        )
    
    def _calculate_median(self, prices: List[float]) -> float:
        """Calculate median price"""
        if not prices:
            return 0.0
        
        sorted_prices = sorted(prices)
        n = len(sorted_prices)
        
        if n % 2 == 0:
            return (sorted_prices[n//2 - 1] + sorted_prices[n//2]) / 2
        else:
            return sorted_prices[n//2]
    
    def _calculate_reliability(
        self,
        num_comparables: int,
        year: Optional[int],
        mileage: Optional[int]
    ) -> float:
        """Calculate reliability score based on comparables"""
        # Base score from number of comparables
        if num_comparables >= 20:
            base_score = 90
        elif num_comparables >= 10:
            base_score = 75
        elif num_comparables >= 5:
            base_score = 60
        else:
            base_score = 40
        
        # Adjust for search specificity
        if year and mileage:
            base_score += 10  # More specific search
        
        return min(base_score, 100)
    
    def fetch_ads(self, filters: Optional[Dict] = None) -> List[CarAdData]:
        """Fetch ads - not used for market comparison"""
        return []
    
    def fetch_ad_details(self, ad_url: str) -> Optional[CarAdData]:
        """Fetch ad details - not used for market comparison"""
        return None
    
    def _extract_brand(self, title: str) -> Optional[str]:
        """Extract brand from title"""
        brands = [
            'alfa romeo', 'audi', 'bmw', 'citroen', 'fiat', 'ford', 'honda',
            'hyundai', 'jaguar', 'jeep', 'kia', 'lancia', 'land rover', 'lexus',
            'maserati', 'mercedes', 'mini', 'nissan', 'opel', 'peugeot',
            'porsche', 'renault', 'saab', 'seat', 'skoda', 'smart', 'suzuki',
            'tesla', 'toyota', 'volkswagen', 'volvo'
        ]
        
        title_lower = title.lower()
        for brand in brands:
            if brand in title_lower:
                return brand.title()
        
        return None
    
    def _extract_model(self, title: str) -> Optional[str]:
        """Extract model from title"""
        parts = title.split()
        if len(parts) >= 2:
            return ' '.join(parts[1:3])
        return None