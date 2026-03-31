"""
Auto Deal Finder - Market Comparison Module
"""

import logging
from typing import List, Optional, Dict
from dataclasses import dataclass, field

from auto_deal_finder.market_comparison.autoscout24 import AutoScout24Scraper, MarketComparisonResult as AS24Result
from auto_deal_finder.market_comparison.subito import SubitoScraper, MarketComparisonResult as SubitoResult
from auto_deal_finder.scrapers.base import CarAdData


logger = logging.getLogger(__name__)


@dataclass
class CombinedMarketData:
    """Combined market data from multiple sources"""
    # Individual results
    autoscout24: Optional[AS24Result] = None
    subito: Optional[SubitoResult] = None
    
    # Aggregated statistics
    avg_price: Optional[float] = None
    median_price: Optional[float] = None
    low_price: Optional[float] = None
    high_price: Optional[float] = None
    
    # Combined reliability
    reliability_score: float = 0.0
    
    # Total comparables
    total_comparables: int = 0
    
    # All listings found
    all_listings: List[CarAdData] = field(default_factory=list)


class MarketComparator:
    """Compare vehicle prices across market sources"""
    
    def __init__(self):
        self.autoscout24 = AutoScout24Scraper()
        self.subito = SubitoScraper()
    
    def compare_vehicle(
        self,
        brand: str,
        model: str,
        year: Optional[int] = None,
        mileage: Optional[int] = None,
        fuel_type: Optional[str] = None,
        transmission: Optional[str] = None
    ) -> CombinedMarketData:
        """Compare vehicle across multiple market sources"""
        result = CombinedMarketData()
        
        logger.info(f"Comparing market for {brand} {model} ({year})")
        
        # Search AutoScout24
        try:
            as24_result = self.autoscout24.search_comparables(
                brand=brand,
                model=model,
                year=year,
                mileage=mileage,
                fuel_type=fuel_type,
                transmission=transmission
            )
            result.autoscout24 = as24_result
            
            if as24_result.listings:
                result.all_listings.extend(as24_result.listings)
                result.total_comparables += as24_result.comparables_count
                
        except Exception as e:
            logger.error(f"AutoScout24 comparison failed: {e}")
        
        # Search Subito
        try:
            subito_result = self.subito.search_comparables(
                brand=brand,
                model=model,
                year=year,
                mileage=mileage,
                fuel_type=fuel_type,
                transmission=transmission
            )
            result.subito = subito_result
            
            if subito_result.listings:
                result.all_listings.extend(subito_result.listings)
                result.total_comparables += subito_result.comparables_count
                
        except Exception as e:
            logger.error(f"Subito comparison failed: {e}")
        
        # Aggregate statistics
        result.reliability_score = self._calculate_combined_reliability(result)
        result._aggregate_prices()
        
        logger.info(
            f"Found {result.total_comparables} comparables, "
            f"median price: €{result.median_price:,.0f}"
        )
        
        return result
    
    def _aggregate_prices(self):
        """Aggregate prices from all sources"""
        all_prices = []
        
        # Collect prices from AutoScout24
        if self.autoscout24 and self.autoscout24.avg_price:
            all_prices.append(self.autoscout24.avg_price)
        
        if self.subito and self.subito.avg_price:
            all_prices.append(self.subito.avg_price)
        
        if not all_prices:
            return
        
        # Calculate aggregated statistics
        self.avg_price = sum(all_prices) / len(all_prices)
        self.median_price = self._calculate_median(all_prices)
        self.low_price = min(all_prices)
        self.high_price = max(all_prices)
    
    def _calculate_combined_reliability(self, data: CombinedMarketData) -> float:
        """Calculate combined reliability score"""
        scores = []
        
        if data.autoscout24 and data.autoscout24.reliability_score > 0:
            scores.append(data.autoscout24.reliability_score)
        
        if data.subito and data.subito.reliability_score > 0:
            scores.append(data.subito.reliability_score)
        
        if not scores:
            return 0.0
        
        # Weight by number of comparables
        total = sum(scores)
        return total / len(scores)
    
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
    
    def get_market_value(
        self,
        brand: str,
        model: str,
        year: Optional[int] = None,
        mileage: Optional[int] = None,
        fuel_type: Optional[str] = None,
        transmission: Optional[str] = None,
        use_median: bool = True
    ) -> Optional[float]:
        """
        Get estimated market value for a vehicle.
        
        Args:
            brand: Vehicle brand
            model: Vehicle model
            year: Year of registration
            mileage: Mileage
            fuel_type: Fuel type
            transmission: Transmission type
            use_median: If True, use median price; otherwise use average
            
        Returns:
            Estimated market value or None if no data available
        """
        result = self.compare_vehicle(
            brand=brand,
            model=model,
            year=year,
            mileage=mileage,
            fuel_type=fuel_type,
            transmission=transmission
        )
        
        if result.median_price and use_median:
            return result.median_price
        elif result.avg_price:
            return result.avg_price
        
        return None


# Convenience function
def get_market_value(
    brand: str,
    model: str,
    year: Optional[int] = None,
    mileage: Optional[int] = None,
    fuel_type: Optional[str] = None,
    transmission: Optional[str] = None
) -> Optional[float]:
    """Get estimated market value for a vehicle"""
    comparator = MarketComparator()
    return comparator.get_market_value(
        brand=brand,
        model=model,
        year=year,
        mileage=mileage,
        fuel_type=fuel_type,
        transmission=transmission
    )


__all__ = [
    'MarketComparator',
    'CombinedMarketData',
    'get_market_value',
]