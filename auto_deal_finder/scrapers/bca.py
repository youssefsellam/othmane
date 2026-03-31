"""
Auto Deal Finder - BCA Scraper
"""

import json
import logging
from typing import List, Optional, Dict

from auto_deal_finder.scrapers.base import BaseScraper, CarAdData
from auto_deal_finder.config import get_settings


logger = logging.getLogger(__name__)


class BCAScraper(BaseScraper):
    """Scraper for BCA (British Car Auctions) Italy"""
    
    def __init__(self):
        settings = get_settings()
        super().__init__(settings.sources.bca)
        self.base_url = settings.sources.bca.base_url
    
    def login(self) -> bool:
        """Login to BCA"""
        if not self.config.requires_login:
            return True
        
        login_url = f"{self.base_url}/login"
        
        logger.warning("BCA login requires credentials - using public access if available")
        
        try:
            response = self._make_request(login_url)
            return response is not None
        except Exception as e:
            logger.error(f"BCA login failed: {e}")
            return False
    
    def fetch_ads(self, filters: Optional[Dict] = None) -> List[CarAdData]:
        """Fetch all available ads from BCA"""
        ads = []
        
        try:
            # BCA auction listings
            api_url = f"{self.base_url}/api/auctions/live"
            
            response = self._make_request(api_url)
            if response:
                try:
                    data = response.json()
                    ads = self._parse_api_response(data)
                except json.JSONDecodeError:
                    logger.warning("BCA API response is not JSON, trying HTML parsing")
                    ads = self._parse_html_listings(response.text)
        except Exception as e:
            logger.error(f"Error fetching BCA ads: {e}")
        
        logger.info(f"Found {len(ads)} ads from BCA")
        return ads
    
    def _parse_api_response(self, data: Dict) -> List[CarAdData]:
        """Parse JSON API response"""
        ads = []
        
        items = data.get('data', data.get('items', data.get('lots', [])))
        
        for item in items:
            try:
                ad = CarAdData(
                    ad_id=str(item.get('lotNumber', item.get('id', ''))),
                    source='bca',
                    ad_url=f"{self.base_url}/lot/{item.get('lotNumber', item.get('id', ''))}",
                    title=item.get('title', item.get('description', '')),
                    brand=self._extract_brand(item.get('title', '')),
                    model=self._extract_model(item.get('title', '')),
                    year=item.get('year', item.get('registrationYear')),
                    mileage=item.get('mileage', item.get('odometerReading')),
                    fuel_type=self._normalize_fuel_type(item.get('fuel', item.get('fuelType', ''))),
                    transmission=self._normalize_transmission(item.get('gearbox', item.get('transmission', ''))),
                    engine_capacity=item.get('engineSize'),
                    power=item.get('power'),
                    current_price=item.get('currentBid', item.get('bid')),
                    starting_price=item.get('reservePrice', item.get('startingPrice')),
                    highest_bid=item.get('currentBid', item.get('highestBid')),
                    location=item.get('location', item.get('auctionHouse', '')),
                    images=[img.get('url', '') for img in item.get('images', []) if img.get('url')],
                    has_damage=item.get('damaged', item.get('condition') != 'good'),
                    description=item.get('notes', item.get('description', '')),
                    raw_data=item,
                )
                
                if ad.images:
                    ad.main_image = ad.images[0]
                
                ads.append(ad)
            except Exception as e:
                logger.error(f"Error parsing BCA ad: {e}")
        
        return ads
    
    def _parse_html_listings(self, html: str) -> List[CarAdData]:
        """Parse HTML listings page"""
        ads = []
        soup = self._parse_html(html)
        
        items = soup.select('.lot-item, .auction-item, [data-lot]')
        
        for item in items:
            try:
                ad = self._parse_single_item(item)
                if ad:
                    ads.append(ad)
            except Exception as e:
                logger.error(f"Error parsing BCA item: {e}")
        
        return ads
    
    def _parse_single_item(self, item) -> Optional[CarAdData]:
        """Parse a single listing item"""
        ad_id = item.get('data-lot') or item.get('data-id', '')
        
        title_elem = item.select_one('.title, h3, .lot-title')
        title = title_elem.get_text(strip=True) if title_elem else ''
        
        price_elem = item.select_one('.bid, .current-bid')
        price_str = price_elem.get_text(strip=True) if price_elem else ''
        
        link_elem = item.select_one('a[href]')
        ad_url = link_elem.get('href', '') if link_elem else ''
        if ad_url and not ad_url.startswith('http'):
            ad_url = f"{self.base_url}{ad_url}"
        
        if not ad_id:
            return None
        
        return CarAdData(
            ad_id=str(ad_id),
            source='bca',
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
            logger.error(f"Error fetching BCA ad details: {e}")
            return None
    
    def _parse_detail_page(self, soup, ad_url: str) -> Optional[CarAdData]:
        """Parse ad detail page"""
        title_elem = soup.select_one('h1, .lot-title')
        title = title_elem.get_text(strip=True) if title_elem else ''
        
        specs = {}
        for row in soup.select('.specs-table tr, .lot-details .detail'):
            label = row.select_one('th, .label')
            value = row.select_one('td, .value')
            if label and value:
                specs[label.get_text(strip=True).lower()] = value.get_text(strip=True)
        
        price_elem = soup.select_one('.current-bid, .bid')
        price = self._parse_price(price_elem.get_text(strip=True)) if price_elem else None
        
        images = []
        for img in soup.select('.gallery img, .lot-images img'):
            src = img.get('src') or img.get('data-src')
            if src:
                images.append(src)
        
        return CarAdData(
            ad_id=ad_url.split('/lot/')[-1].split('/')[0] if '/lot/' in ad_url else ad_url,
            source='bca',
            ad_url=ad_url,
            title=title,
            brand=self._extract_brand(title),
            model=self._extract_model(title),
            year=self._parse_year(specs.get('anno', specs.get('registration', ''))),
            mileage=self._parse_mileage(specs.get('chilometri', specs.get('mileage', ''))),
            fuel_type=self._normalize_fuel_type(specs.get('carburante', specs.get('fuel', ''))),
            transmission=self._normalize_transmission(specs.get('cambio', specs.get('gearbox', ''))),
            current_price=price,
            location=specs.get('sede', specs.get('location', '')),
            images=images,
            main_image=images[0] if images else None,
            description=specs.get('note', ''),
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