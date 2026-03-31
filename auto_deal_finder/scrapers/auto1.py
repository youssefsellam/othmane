"""
Auto Deal Finder - AUTO1 Scraper
"""

import json
import logging
from typing import List, Optional, Dict

from auto_deal_finder.scrapers.base import BaseScraper, CarAdData
from auto_deal_finder.config import get_settings


logger = logging.getLogger(__name__)


class AUTO1Scraper(BaseScraper):
    """Scraper for AUTO1 wholesale platform"""
    
    def __init__(self):
        settings = get_settings()
        super().__init__(settings.sources.auto1)
        self.base_url = settings.sources.auto1.base_url
    
    def login(self) -> bool:
        """Login to AUTO1"""
        if not self.config.requires_login:
            return True
        
        login_url = f"{self.base_url}/auth/login"
        
        # Note: AUTO1 requires authentication for wholesale access
        # Credentials should be in .env file
        logger.warning("AUTO1 login requires credentials - using public access if available")
        
        try:
            response = self._make_request(login_url)
            return response is not None
        except Exception as e:
            logger.error(f"AUTO1 login failed: {e}")
            return False
    
    def fetch_ads(self, filters: Optional[Dict] = None) -> List[CarAdData]:
        """Fetch all available ads from AUTO1"""
        ads = []
        
        try:
            # AUTO1 typically uses an API endpoint for listings
            api_url = f"{self.base_url}/api/v1/vehicles"
            
            # Add filters if provided
            if filters:
                params = self._build_search_params(filters)
                response = self._make_request(api_url, params=params)
            else:
                response = self._make_request(api_url)
            
            if response:
                try:
                    data = response.json()
                    ads = self._parse_api_response(data)
                except json.JSONDecodeError:
                    logger.warning("AUTO1 API response is not JSON, trying HTML parsing")
                    ads = self._parse_html_listings(response.text)
        except Exception as e:
            logger.error(f"Error fetching AUTO1 ads: {e}")
        
        logger.info(f"Found {len(ads)} ads from AUTO1")
        return ads
    
    def _build_search_params(self, filters: Dict) -> Dict:
        """Build search parameters from filters"""
        params = {}
        
        if filters.get('brand'):
            params['make'] = filters['brand']
        if filters.get('model'):
            params['model'] = filters['model']
        if filters.get('max_price'):
            params['maxPrice'] = filters['max_price']
        if filters.get('max_mileage'):
            params['mileageMax'] = filters['max_mileage']
        if filters.get('min_year'):
            params['yearMin'] = filters['min_year']
        
        return params
    
    def _parse_api_response(self, data: Dict) -> List[CarAdData]:
        """Parse JSON API response"""
        ads = []
        
        items = data.get('data', data.get('items', data.get('results', [])))
        
        for item in items:
            try:
                ad = CarAdData(
                    ad_id=str(item.get('id', '')),
                    source='auto1',
                    ad_url=f"{self.base_url}/vehicle/{item.get('id', '')}",
                    title=item.get('title', item.get('fullName', '')),
                    brand=item.get('make', item.get('brand', '')),
                    model=item.get('model', ''),
                    trim=item.get('trim', item.get('version', '')),
                    year=item.get('firstRegistration', item.get('year')),
                    mileage=item.get('mileage', item.get('kilometers')),
                    fuel_type=self._normalize_fuel_type(item.get('fuelType', item.get('fuel', ''))),
                    transmission=self._normalize_transmission(item.get('transmission', '')),
                    engine_capacity=item.get('engineCapacity', item.get('displacement')),
                    power=item.get('power', item.get('powerCV')),
                    current_price=item.get('price', item.get('netPrice', item.get('currentPrice'))),
                    starting_price=item.get('startingPrice', item.get('reservePrice')),
                    location=item.get('location', {}).get('name') if isinstance(item.get('location'), dict) else item.get('location'),
                    images=[img.get('url', '') for img in item.get('images', []) if img.get('url')],
                    has_damage=item.get('damaged', item.get('hasDamage', False)),
                    description=item.get('description', ''),
                    raw_data=item,
                )
                
                if ad.images:
                    ad.main_image = ad.images[0]
                
                ads.append(ad)
            except Exception as e:
                logger.error(f"Error parsing AUTO1 ad: {e}")
        
        return ads
    
    def _parse_html_listings(self, html: str) -> List[CarAdData]:
        """Parse HTML listings page"""
        ads = []
        soup = self._parse_html(html)
        
        # Find ad items - adjust selector based on actual site structure
        items = soup.select('.vehicle-item, .listing-item, [data-vehicle-id]')
        
        for item in items:
            try:
                ad = self._parse_single_item(item)
                if ad:
                    ads.append(ad)
            except Exception as e:
                logger.error(f"Error parsing AUTO1 item: {e}")
        
        return ads
    
    def _parse_single_item(self, item) -> Optional[CarAdData]:
        """Parse a single listing item"""
        ad_id = item.get('data-vehicle-id') or item.get('data-id', '')
        
        title_elem = item.select_one('.title, h3, .vehicle-title')
        title = title_elem.get_text(strip=True) if title_elem else ''
        
        price_elem = item.select_one('.price, .vehicle-price')
        price_str = price_elem.get_text(strip=True) if price_elem else ''
        
        link_elem = item.select_one('a[href]')
        ad_url = link_elem.get('href', '') if link_elem else ''
        if ad_url and not ad_url.startswith('http'):
            ad_url = f"{self.base_url}{ad_url}"
        
        if not ad_id:
            return None
        
        return CarAdData(
            ad_id=str(ad_id),
            source='auto1',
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
            logger.error(f"Error fetching AUTO1 ad details: {e}")
            return None
    
    def _parse_detail_page(self, soup, ad_url: str) -> Optional[CarAdData]:
        """Parse ad detail page"""
        title_elem = soup.select_one('h1, .vehicle-title')
        title = title_elem.get_text(strip=True) if title_elem else ''
        
        specs = {}
        for row in soup.select('.specs-table tr, .vehicle-specs .spec'):
            label = row.select_one('th, .label')
            value = row.select_one('td, .value')
            if label and value:
                specs[label.get_text(strip=True).lower()] = value.get_text(strip=True)
        
        price_elem = soup.select_one('.price, .vehicle-price')
        price = self._parse_price(price_elem.get_text(strip=True)) if price_elem else None
        
        images = []
        for img in soup.select('.gallery img, .vehicle-images img'):
            src = img.get('src') or img.get('data-src')
            if src:
                images.append(src)
        
        return CarAdData(
            ad_id=ad_url.split('/vehicle/')[-1].split('/')[0] if '/vehicle/' in ad_url else ad_url,
            source='auto1',
            ad_url=ad_url,
            title=title,
            brand=self._extract_brand(title),
            model=self._extract_model(title),
            year=self._parse_year(specs.get('anno', specs.get('first registration', ''))),
            mileage=self._parse_mileage(specs.get('chilometri', specs.get('mileage', ''))),
            fuel_type=self._normalize_fuel_type(specs.get('carburante', specs.get('fuel', ''))),
            transmission=self._normalize_transmission(specs.get('cambio', specs.get('gearbox', ''))),
            current_price=price,
            location=specs.get('luogo', specs.get('location', '')),
            images=images,
            main_image=images[0] if images else None,
            description=specs.get('descrizione', ''),
        )
    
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