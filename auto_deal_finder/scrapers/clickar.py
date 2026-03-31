"""
Auto Deal Finder - Clickar Scraper
"""

import json
import logging
import re
from datetime import datetime
from typing import List, Optional, Dict

from auto_deal_finder.scrapers.base import BaseScraper, CarAdData
from auto_deal_finder.config import get_settings


logger = logging.getLogger(__name__)


class ClickarScraper(BaseScraper):
    """Scraper for Clickar auctions"""
    
    def __init__(self):
        settings = get_settings()
        super().__init__(settings.sources.clickar)
        self.base_url = settings.sources.clickar.base_url
    
    def login(self) -> bool:
        """Login to Clickar"""
        if not self.config.requires_login:
            return True
        
        login_url = f"{self.base_url}/login"
        
        # Note: In production, implement proper login with credentials
        # For now, return False and scraper will work with public listings
        logger.warning("Clickar login not fully implemented - using public access")
        
        try:
            response = self._make_request(login_url)
            return response is not None
        except Exception as e:
            logger.error(f"Clickar login failed: {e}")
            return False
    
    def fetch_ads(self, filters: Optional[Dict] = None) -> List[CarAdData]:
        """Fetch all available ads from Clickar"""
        ads = []
        
        # Clickar uses dynamic content, so we'll try the API endpoint
        # In production, use Playwright for proper scraping
        try:
            # Try API endpoint for listings
            api_url = f"{self.base_url}/api/auctions"
            
            response = self._make_request(api_url)
            if response:
                try:
                    data = response.json()
                    ads = self._parse_api_response(data)
                except json.JSONDecodeError:
                    logger.warning("Clickar API response is not JSON, trying HTML parsing")
                    ads = self._parse_html_listings(response.text)
        except Exception as e:
            logger.error(f"Error fetching Clickar ads: {e}")
        
        logger.info(f"Found {len(ads)} ads from Clickar")
        return ads
    
    def _parse_api_response(self, data: Dict) -> List[CarAdData]:
        """Parse JSON API response"""
        ads = []
        
        # Adjust based on actual Clickar API structure
        items = data.get('data', data.get('items', []))
        
        for item in items:
            try:
                ad = CarAdData(
                    ad_id=str(item.get('id', '')),
                    source='clickar',
                    ad_url=f"{self.base_url}/asta/{item.get('id', '')}",
                    title=item.get('title', ''),
                    brand=self._extract_brand(item.get('title', '')),
                    model=self._extract_model(item.get('title', '')),
                    year=item.get('year'),
                    mileage=item.get('mileage'),
                    current_price=item.get('current_price') or item.get('starting_price'),
                    starting_price=item.get('starting_price'),
                    highest_bid=item.get('current_bid'),
                    location=item.get('location', {}).get('name') if isinstance(item.get('location'), dict) else item.get('location'),
                    images=[img.get('url', '') for img in item.get('images', []) if img.get('url')],
                    has_damage=item.get('damaged', False),
                    raw_data=item,
                )
                
                if ad.images:
                    ad.main_image = ad.images[0]
                
                ads.append(ad)
            except Exception as e:
                logger.error(f"Error parsing Clickar ad: {e}")
        
        return ads
    
    def _parse_html_listings(self, html: str) -> List[CarAdData]:
        """Parse HTML listings page"""
        ads = []
        soup = self._parse_html(html)
        
        # Find ad items - adjust selector based on actual site structure
        items = soup.select('.auction-item, .listing-item, [data-auction-id]')
        
        for item in items:
            try:
                ad = self._parse_single_item(item)
                if ad:
                    ads.append(ad)
            except Exception as e:
                logger.error(f"Error parsing Clickar item: {e}")
        
        return ads
    
    def _parse_single_item(self, item) -> Optional[CarAdData]:
        """Parse a single listing item"""
        # Extract data from HTML element
        # Adjust selectors based on actual site structure
        
        # Try to get ID
        ad_id = item.get('data-auction-id') or item.get('data-id', '')
        
        # Try to get title
        title_elem = item.select_one('.title, h3, .vehicle-title')
        title = title_elem.get_text(strip=True) if title_elem else ''
        
        # Try to get price
        price_elem = item.select_one('.price, .current-price, [data-price]')
        price_str = price_elem.get_text(strip=True) if price_elem else ''
        
        # Try to get link
        link_elem = item.select_one('a[href]')
        ad_url = link_elem.get('href', '') if link_elem else ''
        if ad_url and not ad_url.startswith('http'):
            ad_url = f"{self.base_url}{ad_url}"
        
        if not ad_id:
            return None
        
        return CarAdData(
            ad_id=str(ad_id),
            source='clickar',
            ad_url=ad_url,
            title=title,
            brand=self._extract_brand(title),
            model=self._extract_model(title),
            current_price=self._parse_price(price_str),
            raw_data={'html': str(item)},
        )
    
    def fetch_ad_details(self, ad_url: str) -> Optional[CarAdData]:
        """Fetch details for a single ad"""
        try:
            response = self._make_request(ad_url)
            if not response:
                return None
            
            soup = self._parse_html(response.text)
            return self._parse_detail_page(soup, ad_url)
        except Exception as e:
            logger.error(f"Error fetching Clickar ad details: {e}")
            return None
    
    def _parse_detail_page(self, soup, ad_url: str) -> Optional[CarAdData]:
        """Parse ad detail page"""
        # Extract data from detail page
        # Adjust based on actual page structure
        
        title_elem = soup.select_one('h1, .vehicle-title')
        title = title_elem.get_text(strip=True) if title_elem else ''
        
        # Extract specs from details table
        specs = {}
        for row in soup.select('.specs-table tr, .details-row'):
            label = row.select_one('th, .label')
            value = row.select_one('td, .value')
            if label and value:
                specs[label.get_text(strip=True).lower()] = value.get_text(strip=True)
        
        # Extract price
        price_elem = soup.select_one('.price, .current-price, [data-price]')
        price = self._parse_price(price_elem.get_text(strip=True)) if price_elem else None
        
        # Extract images
        images = []
        for img in soup.select('.gallery img, .vehicle-images img'):
            src = img.get('src') or img.get('data-src')
            if src:
                images.append(src)
        
        return CarAdData(
            ad_id=ad_url.split('/asta/')[-1].split('/')[0] if '/asta/' in ad_url else ad_url,
            source='clickar',
            ad_url=ad_url,
            title=title,
            brand=self._extract_brand(title),
            model=self._extract_model(title),
            year=self._parse_year(specs.get('anno', specs.get('year', ''))),
            mileage=self._parse_mileage(specs.get('chilometri', specs.get('km', ''))),
            fuel_type=self._normalize_fuel_type(specs.get('carburante', specs.get('fuel', ''))),
            transmission=self._normalize_transmission(specs.get('cambio', specs.get('transmission', ''))),
            engine_capacity=self._parse_engine_capacity(specs.get('cilindrata', '')),
            power=self._parse_power(specs.get('potenza', '')),
            current_price=price,
            location=specs.get('luogo', specs.get('location', '')),
            images=images,
            main_image=images[0] if images else None,
            description=specs.get('descrizione', ''),
        )
    
    def _extract_brand(self, title: str) -> Optional[str]:
        """Extract brand from title"""
        # Common brands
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
        # This is a simplified version - in production use more sophisticated parsing
        parts = title.split()
        if len(parts) >= 2:
            return ' '.join(parts[1:3])  # Return 2nd and 3rd word as model
        return None
    
    def _parse_engine_capacity(self, capacity_str: str) -> Optional[float]:
        """Parse engine capacity"""
        if not capacity_str:
            return None
        
        match = re.search(r'(\d+\.?\d*)\s*l?', capacity_str)
        if match:
            return float(match.group(1))
        return None
    
    def _parse_power(self, power_str: str) -> Optional[int]:
        """Parse power (CV)"""
        if not power_str:
            return None
        
        match = re.search(r'(\d+)\s*(?:cv|kw)', power_str.lower())
        if match:
            return int(match.group(1))
        
        # Try just numbers
        match = re.search(r'(\d+)', power_str)
        if match:
            return int(match.group(1))
        
        return None