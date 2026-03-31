"""
Auto Deal Finder - Utility Functions
"""

import re
import json
import csv
from typing import List, Dict, Any
from datetime import datetime
from pathlib import Path

from auto_deal_finder.scrapers.base import CarAdData
from auto_deal_finder.deal_scoring import DealScoringResult


def export_to_csv(
    deals: List[tuple[CarAdData, DealScoringResult]],
    output_path: str
):
    """Export deals to CSV file"""
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        
        # Header
        writer.writerow([
            'Source', 'Brand', 'Model', 'Year', 'Mileage',
            'Fuel Type', 'Transmission', 'Current Price',
            'Est. Market Value', 'Net Margin', 'ROI %',
            'Score', 'Classification', 'Risk Level', 'URL'
        ])
        
        # Data
        for car_ad, score in deals:
            writer.writerow([
                car_ad.source,
                car_ad.brand,
                car_ad.model,
                car_ad.year,
                car_ad.mileage,
                car_ad.fuel_type,
                car_ad.transmission,
                car_ad.current_price,
                score.estimated_resale_value,
                score.net_margin,
                f"{score.roi_percent:.1f}",
                score.total_score,
                score.classification.value,
                score.risk_level.value,
                car_ad.ad_url,
            ])
    
    print(f"Exported {len(deals)} deals to {output_path}")


def export_to_json(
    deals: List[tuple[CarAdData, DealScoringResult]],
    output_path: str
):
    """Export deals to JSON file"""
    data = []
    
    for car_ad, score in deals:
        data.append({
            'source': car_ad.source,
            'brand': car_ad.brand,
            'model': car_ad.model,
            'year': car_ad.year,
            'mileage': car_ad.mileage,
            'fuel_type': car_ad.fuel_type,
            'transmission': car_ad.transmission,
            'current_price': car_ad.current_price,
            'market_value': score.estimated_resale_value,
            'net_margin': score.net_margin,
            'roi_percent': score.roi_percent,
            'total_score': score.total_score,
            'classification': score.classification.value,
            'risk_level': score.risk_level.value,
            'url': car_ad.ad_url,
            'images': car_ad.images,
        })
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f"Exported {len(deals)} deals to {output_path}")


def clean_text(text: str) -> str:
    """Clean and normalize text"""
    if not text:
        return ""
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove special characters
    text = text.strip()
    
    return text


def parse_specs_from_text(text: str) -> Dict[str, str]:
    """Parse specifications from description text"""
    specs = {}
    
    # Common patterns
    patterns = {
        'anno': r'(\d{4})',
        'chilometri': r'(\d{1,3}(?:\.\d{3})?)\s*km',
        'potenza': r'(\d+)\s*(?:cv|kw)',
        'cilindrata': r'(\d+\.?\d*)\s*l?',
    }
    
    for key, pattern in patterns.items():
        match = re.search(pattern, text.lower())
        if match:
            specs[key] = match.group(1)
    
    return specs


def format_currency(amount: float) -> str:
    """Format amount as currency"""
    return f"€{amount:,.0f}"


def format_roi(roi: float) -> str:
    """Format ROI percentage"""
    return f"{roi:.1f}%"


def get_classification_emoji(classification: str) -> str:
    """Get emoji for classification"""
    emoji_map = {
        'excellent': '🔥',
        'good': '💎',
        'fair': '⚠️',
        'poor': '❌',
    }
    return emoji_map.get(classification, '❓')


def get_risk_emoji(risk: str) -> str:
    """Get emoji for risk level"""
    emoji_map = {
        'low': '🟢',
        'medium': '🟡',
        'high': '🔴',
    }
    return emoji_map.get(risk, '❓')


def is_valid_url(url: str) -> bool:
    """Check if URL is valid"""
    if not url:
        return False
    
    url_pattern = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain
        r'localhost|'  # localhost
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # IP
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    
    return bool(url_pattern.match(url))


def validate_car_ad(ad: CarAdData) -> tuple[bool, List[str]]:
    """Validate car ad data"""
    errors = []
    
    if not ad.ad_id:
        errors.append("Missing ad_id")
    if not ad.brand:
        errors.append("Missing brand")
    if not ad.model:
        errors.append("Missing model")
    if not ad.current_price:
        errors.append("Missing current_price")
    if not is_valid_url(ad.ad_url):
        errors.append("Invalid ad_url")
    
    # Check for unrealistic values
    if ad.year and (ad.year < 1900 or ad.year > datetime.now().year + 2):
        errors.append(f"Unrealistic year: {ad.year}")
    
    if ad.mileage and ad.mileage > 500000:
        errors.append(f"Unrealistic mileage: {ad.mileage}")
    
    if ad.current_price and (ad.current_price < 100 or ad.current_price > 500000):
        errors.append(f"Unrealistic price: {ad.current_price}")
    
    return len(errors) == 0, errors


def calculate_days_until_expiry(auction_end: datetime) -> int:
    """Calculate days until auction expiry"""
    if not auction_end:
        return -1
    
    now = datetime.now()
    delta = auction_end - now
    
    return max(0, delta.days)


__all__ = [
    'export_to_csv',
    'export_to_json',
    'clean_text',
    'parse_specs_from_text',
    'format_currency',
    'format_roi',
    'get_classification_emoji',
    'get_risk_emoji',
    'is_valid_url',
    'validate_car_ad',
    'calculate_days_until_expiry',
]