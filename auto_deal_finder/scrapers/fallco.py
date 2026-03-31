"""
Auto Deal Finder - Fallco Aste Scraper
"""

import json
import logging
from datetime import datetime
from typing import List, Optional, Dict

from auto_deal_finder.scrapers.base import BaseScraper, CarAdData
from auto_deal_finder.config import get_settings


logger = logging.getLogger(__name__)


class FallcoScraper(BaseScraper):
    """Scraper for Fallco Aste (judicial auctions)"""
    
    def __init__(self):
        settings = get_settings()
        super().__init__(settings.sources.fallco)
        self.base_url = settings.sources.fallco.base_url
    
    def login(self) -> bool:
        """Login to Fallco Aste"""
        # Fallco Aste typically doesn't require login for viewing
        return True
    
    def fetch_ads(self, filters: Optional[Dict] = None) -> List[CarAdData]:
        """Fetch all available ads from Fallco Aste"""
        ads = []
        
        try:
            # Try different endpoints
            endpoints = [
                f"{self.base_url}/aste/veicoli",
                f"{self.base_url}/api/aste",
                f"{self.base_url}/veicoli",
            ]
            
            for endpoint in endpoints:
                response = self._make_request(endpoint)
                if response:
                    try:
                        data = response.json()
                        parsed_ads = self._parse_api_response(data)
                        if parsed_ads:
                            ads = parsed_ads
                            break
                    except json.JSONDecodeError:
                        logger.info(f"Trying HTML parsing for {endpoint}")
                        ads = self._parse_html_listings(response.text)
                        if ads:
                            break
        except Exception as e:
            logger.error(f"Error fetching Fallco Aste ads: {e}")
        
        logger.info(f"Found {len(ads)} ads from Fallco Aste")
        return ads
    
    def _parse_api_response(self, data: Dict) -> List[CarAdData]:
        """Parse JSON API response"""
        ads = []
        
        items = data.get('data', data.get('items', data.get('aste', [])))
        
        for item in items:
            try:
                # Fallco specific fields for judicial auctions
                ad = CarAdData(
                    ad_id=str(item.get('id', item.get('asta_id', ''))),
                    source='fallco',
                    ad_url=f"{self.base_url}/asta/{item.get('id', '')}",
                    title=item.get('titolo', item.get('title', item.get('descrizione', ''))),
                    brand=self._extract_brand(item.get('titolo', '')),
                    model=self._extract_model(item.get('titolo', '')),
                    year=item.get('anno', item.get('anno_immatricolazione')),
                    mileage=item.get('chilometri', item.get('km')),
                    fuel_type=self._normalize_fuel_type(item.get('carburante', item.get('fuel', ''))),
                    transmission=self._normalize_transmission(item.get('cambio', item.get('gearbox', ''))),
                    engine_capacity=item.get('cilindrata'),
                    power=item.get('potenza'),
                    current_price=item.get('prezzo_attuale', item.get('offerta_attuale')),
                    starting_price=item.get('prezzo_base', item.get('base_asta')),
                    highest_bid=item.get('miglior_offerta', item.get('highestBid')),
                    auction_end=self._parse_datetime(item.get('data_scadenza', item.get('end_date'))),
                    location=item.get('luogo', item.get('localita', '')),
                    vin=item.get('telaio', item.get('vin', '')),
                    license_plate=item.get('targa', item.get('license_plate', '')),
                    description=item.get('descrizione', item.get('note', '')),
                    has_damage=item.get('danneggiato', item.get('stato', '') == 'danneggiato'),
                    damage_details=item.get('dettagli_danni', item.get('damage_details')),
                    vehicle_status=item.get('stato_veicolo', item.get('condition', '')),
                    images=[img.get('url', '') for img in item.get('images', []) if img.get('url')],
                    raw_data=item,
                )
                
                if ad.images:
                    ad.main_image = ad.images[0]
                
                ads.append(ad)
            except Exception as e:
                logger.error(f"Error parsing Fallco ad: {e}")
        
        return ads
    
    def _parse_html_listings(self, html: str) -> List[CarAdData]:
        """Parse HTML listings page"""
        ads = []
        soup = self._parse_html(html)
        
        items = soup.select('.asta-item, .veicolo-item, .auction-item, [data-asta-id]')
        
        for item in items:
            try:
                ad = self._parse_single_item(item)
                if ad:
                    ads.append(ad)
            except Exception as e:
                logger.error(f"Error parsing Fallco item: {e}")
        
        return ads
    
    def _parse_single_item(self, item) -> Optional[CarAdData]:
        """Parse a single listing item"""
        ad_id = item.get('data-asta-id') or item.get('data-id', '')
        
        title_elem = item.select_one('.title, h3, h2')
        title = title_elem.get_text(strip=True) if title_elem else ''
        
        price_elem = item.select_one('.price, .prezzo, .current-bid')
        price_str = price_elem.get_text(strip=True) if price_elem else ''
        
        link_elem = item.select_one('a[href]')
        ad_url = link_elem.get('href', '') if link_elem else ''
        if ad_url and not ad_url.startswith('http'):
            ad_url = f"{self.base_url}{ad_url}"
        
        if not ad_id:
            return None
        
        return CarAdData(
            ad_id=str(ad_id),
            source='fallco',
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
            logger.error(f"Error fetching Fallco ad details: {e}")
            return None
    
    def _parse_detail_page(self, soup, ad_url: str) -> Optional[CarAdData]:
        """Parse ad detail page"""
        title_elem = soup.select_one('h1, .asta-title')
        title = title_elem.get_text(strip=True) if title_elem else ''
        
        specs = {}
        for row in soup.select('.specs-table tr, .details-row, .info-row'):
            label = row.select_one('th, .label')
            value = row.select_one('td, .value')
            if label and value:
                specs[label.get_text(strip=True).lower()] = value.get_text(strip=True)
        
        price_elem = soup.select_one('.prezzo-attuale, .current-price')
        price = self._parse_price(price_elem.get_text(strip=True)) if price_elem else None
        
        base_price_elem = soup.select_one('.prezzo-base, .base-price')
        base_price = self._parse_price(base_price_elem.get_text(strip=True)) if base_price_elem else None
        
        images = []
        for img in soup.select('.gallery img, .images img'):
            src = img.get('src') or img.get('data-src')
            if src:
                images.append(src)
        
        # Parse datetime
        auction_end = None
        end_elem = soup.select_one('.scadenza, .end-date, [data-end]')
        if end_elem:
            auction_end = self._parse_datetime(end_elem.get_text(strip=True))
        
        return CarAdData(
            ad_id=ad_url.split('/asta/')[-1].split('/')[0] if '/asta/' in ad_url else ad_url,
            source='fallco',
            ad_url=ad_url,
            title=title,
            brand=self._extract_brand(title),
            model=self._extract_model(title),
            year=self._parse_year(specs.get('anno', specs.get('immatricolazione', ''))),
            mileage=self._parse_mileage(specs.get('chilometri', specs.get('km', ''))),
            fuel_type=self._normalize_fuel_type(specs.get('carburante', specs.get('fuel', ''))),
            transmission=self._normalize_transmission(specs.get('cambio', specs.get('gearbox', ''))),
            engine_capacity=self._parse_engine_capacity(specs.get('cilindrata', '')),
            power=self._parse_power(specs.get('potenza', '')),
            current_price=price,
            starting_price=base_price,
            auction_end=auction_end,
            location=specs.get('luogo', specs.get('località', '')),
            vin=specs.get('telaio', specs.get('vin', '')),
            license_plate=specs.get('targa', ''),
            description=specs.get('descrizione', ''),
            images=images,
            main_image=images[0] if images else None,
        )
    
    def _parse_datetime(self, dt_str: str) -> Optional[datetime]:
        """Parse datetime string"""
        if not dt_str:
            return None
        
        formats = [
            '%d/%m/%Y %H:%M',
            '%d/%m/%Y',
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%d',
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(dt_str.strip(), fmt)
            except ValueError:
                continue
        
        return None
    
    def _parse_engine_capacity(self, capacity_str: str) -> Optional[float]:
        """Parse engine capacity"""
        if not capacity_str:
            return None
        
        import re
        match = re.search(r'(\d+\.?\d*)\s*l?', capacity_str)
        if match:
            return float(match.group(1))
        return None
    
    def _parse_power(self, power_str: str) -> Optional[int]:
        """Parse power (CV)"""
        if not power_str:
            return None
        
        import re
        match = re.search(r'(\d+)\s*(?:cv|kw)', power_str.lower())
        if match:
            return int(match.group(1))
        
        match = re.search(r'(\d+)', power_str)
        if match:
            return int(match.group(1))
        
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