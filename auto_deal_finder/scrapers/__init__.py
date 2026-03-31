"""
Auto Deal Finder - Scrapers Module
"""

from auto_deal_finder.scrapers.clickar import ClickarScraper
from auto_deal_finder.scrapers.auto1 import AUTO1Scraper
from auto_deal_finder.scrapers.bca import BCAScraper
from auto_deal_finder.scrapers.fallco import FallcoScraper


def get_scraper(source: str):
    """Get scraper instance by source name"""
    scrapers = {
        'clickar': ClickarScraper,
        'auto1': AUTO1Scraper,
        'bca': BCAScraper,
        'fallco': FallcoScraper,
    }
    
    scraper_class = scrapers.get(source.lower())
    if scraper_class:
        return scraper_class()
    return None


def get_all_scrapers():
    """Get all enabled scrapers"""
    from auto_deal_finder.config import get_settings
    
    settings = get_settings()
    scrapers = []
    
    for source_name in ['clickar', 'auto1', 'bca', 'fallco']:
        source_config = getattr(settings.sources, source_name)
        if source_config.enabled:
            scraper = get_scraper(source_name)
            if scraper:
                scrapers.append(scraper)
    
    return scrapers


__all__ = [
    'ClickarScraper',
    'AUTO1Scraper', 
    'BCAScraper',
    'FallcoScraper',
    'get_scraper',
    'get_all_scrapers',
]