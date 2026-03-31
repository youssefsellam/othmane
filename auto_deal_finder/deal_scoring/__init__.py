"""
Auto Deal Finder - Deal Scoring Module
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List, Dict
from enum import Enum

from auto_deal_finder.config import get_settings, FilterConfig, ScoringConfig
from auto_deal_finder.scrapers.base import CarAdData
from auto_deal_finder.market_comparison import CombinedMarketData


logger = logging.getLogger(__name__)


class RiskLevel(str, Enum):
    """Risk level classification"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class DealClassification(str, Enum):
    """Deal classification based on score"""
    EXCELLENT = "excellent"  # 90-100
    GOOD = "good"             # 75-89
    FAIR = "fair"             # 60-74
    POOR = "poor"             # <60


@dataclass
class DealScoringResult:
    """Result of deal scoring"""
    # Total score (0-100)
    total_score: int
    
    # Individual component scores
    price_diff_score: int = 0
    market_demand_score: int = 0
    reliability_score: int = 0
    mileage_score: int = 0
    year_score: int = 0
    comparables_score: int = 0
    data_quality_score: int = 0
    auction_expiry_score: int = 0
    
    # Financial calculations
    estimated_resale_value: float = 0.0
    total_acquisition_cost: float = 0.0
    estimated_gross_margin: float = 0.0
    roi_percent: float = 0.0
    net_margin: float = 0.0
    
    # Classification
    classification: DealClassification = DealClassification.POOR
    risk_level: RiskLevel = RiskLevel.HIGH
    
    # Notes
    risk_notes: List[str] = None
    opportunity_notes: List[str] = None
    
    def __post_init__(self):
        if self.risk_notes is None:
            self.risk_notes = []
        if self.opportunity_notes is None:
            self.opportunity_notes = []


class DealScorer:
    """Score and evaluate car deals"""
    
    def __init__(self):
        self.settings = get_settings()
        self.filters: FilterConfig = self.settings.filters
        self.scoring: ScoringConfig = self.settings.scoring
    
    def score_deal(
        self,
        car_ad: CarAdData,
        market_data: Optional[CombinedMarketData] = None
    ) -> DealScoringResult:
        """
        Score a car deal based on multiple factors.
        
        Args:
            car_ad: Car advertisement data
            market_data: Market comparison data
            
        Returns:
            DealScoringResult with score and calculations
        """
        result = DealScoringResult(total_score=0)
        
        # Get the purchase price (current price or highest bid)
        purchase_price = self._get_purchase_price(car_ad)
        
        # Get market value
        market_value = self._get_market_value(market_data)
        
        # Calculate financial metrics
        self._calculate_financials(
            result, purchase_price, market_value, car_ad
        )
        
        # Calculate individual scores
        result.price_diff_score = self._score_price_diff(
            purchase_price, market_value
        )
        result.market_demand_score = self._score_market_demand(market_data)
        result.reliability_score = self._score_reliability(car_ad, market_data)
        result.mileage_score = self._score_mileage(car_ad)
        result.year_score = self._score_year(car_ad)
        result.comparables_score = self._score_comparables(market_data)
        result.data_quality_score = self._score_data_quality(car_ad)
        result.auction_expiry_score = self._score_auction_expiry(car_ad)
        
        # Calculate total score
        result.total_score = self._calculate_total_score(result)
        
        # Determine classification
        result.classification = self._get_classification(result.total_score)
        
        # Assess risk
        result.risk_level = self._assess_risk(car_ad, market_data, result)
        
        return result
    
    def _get_purchase_price(self, car_ad: CarAdData) -> float:
        """Get the actual purchase price"""
        # Use current price, or highest bid, or starting price
        if car_ad.current_price:
            return car_ad.current_price
        elif car_ad.highest_bid:
            return car_ad.highest_bid
        elif car_ad.starting_price:
            return car_ad.starting_price
        return 0.0
    
    def _get_market_value(self, market_data: Optional[CombinedMarketData]) -> float:
        """Get estimated market value"""
        if not market_data:
            return 0.0
        
        # Prefer median, fall back to average
        return market_data.median_price or market_data.avg_price or 0.0
    
    def _calculate_financials(
        self,
        result: DealScoringResult,
        purchase_price: float,
        market_value: float,
        car_ad: CarAdData
    ):
        """Calculate financial metrics"""
        # Estimate acquisition costs
        auction_commission = purchase_price * 0.05  # 5% typical auction fee
        transport_cost = 200  # Estimated transport
        transfer_cost = 150  # Estimated transfer fees
        preparation_cost = 300  # Minor preparation costs
        
        # Total acquisition cost
        total_cost = (
            purchase_price + 
            auction_commission + 
            transport_cost + 
            transfer_cost + 
            preparation_cost
        )
        
        # Add VAT if not included
        if not car_ad.vat_included and 'iva' in str(car_ad.description).lower():
            vat = purchase_price * 0.22  # 22% IVA
            total_cost += vat
        
        result.total_acquisition_cost = total_cost
        result.estimated_resale_value = market_value
        
        # Gross margin
        result.estimated_gross_margin = market_value - purchase_price
        
        # Net margin (after costs)
        result.net_margin = market_value - total_cost
        
        # ROI percentage
        if total_cost > 0:
            result.roi_percent = (result.net_margin / total_cost) * 100
    
    def _score_price_diff(
        self,
        purchase_price: float,
        market_value: float
    ) -> int:
        """Score based on price difference from market"""
        if not purchase_price or not market_value:
            return 50
        
        discount_percent = ((market_value - purchase_price) / market_value) * 100
        
        if discount_percent >= 30:
            return 100
        elif discount_percent >= 25:
            return 90
        elif discount_percent >= 20:
            return 80
        elif discount_percent >= 15:
            return 70
        elif discount_percent >= 10:
            return 60
        elif discount_percent >= 5:
            return 50
        elif discount_percent >= 0:
            return 40
        else:
            return 20
    
    def _score_market_demand(self, market_data: Optional[CombinedMarketData]) -> int:
        """Score based on market demand indicators"""
        if not market_data:
            return 50
        
        comparables = market_data.total_comparables
        
        if comparables >= 50:
            return 100
        elif comparables >= 30:
            return 85
        elif comparables >= 20:
            return 75
        elif comparables >= 10:
            return 65
        elif comparables >= 5:
            return 55
        else:
            return 45
    
    def _score_reliability(
        self,
        car_ad: CarAdData,
        market_data: Optional[CombinedMarketData]
    ) -> int:
        """Score based on model reliability"""
        # This would ideally use a reliability database
        # For now, use market reliability score if available
        
        if market_data and market_data.reliability_score:
            return int(market_data.reliability_score)
        
        # Default moderate score
        return 60
    
    def _score_mileage(self, car_ad: CarAdData) -> int:
        """Score based on mileage"""
        if not car_ad.mileage:
            return 50
        
        mileage = car_ad.mileage
        
        # Lower mileage = higher score
        if mileage <= 30000:
            return 100
        elif mileage <= 50000:
            return 90
        elif mileage <= 75000:
            return 80
        elif mileage <= 100000:
            return 70
        elif mileage <= 125000:
            return 60
        elif mileage <= 150000:
            return 50
        elif mileage <= 175000:
            return 40
        else:
            return 30
    
    def _score_year(self, car_ad: CarAdData) -> int:
        """Score based on vehicle year"""
        if not car_ad.year:
            return 50
        
        current_year = datetime.now().year
        age = current_year - car_ad.year
        
        if age <= 1:
            return 100
        elif age <= 2:
            return 95
        elif age <= 3:
            return 90
        elif age <= 4:
            return 85
        elif age <= 5:
            return 80
        elif age <= 7:
            return 70
        elif age <= 10:
            return 60
        elif age <= 15:
            return 50
        else:
            return 40
    
    def _score_comparables(self, market_data: Optional[CombinedMarketData]) -> int:
        """Score based on number of comparable vehicles"""
        if not market_data:
            return 50
        
        count = market_data.total_comparables
        
        if count >= 30:
            return 100
        elif count >= 20:
            return 85
        elif count >= 15:
            return 75
        elif count >= 10:
            return 65
        elif count >= 5:
            return 55
        else:
            return 45
    
    def _score_data_quality(self, car_ad: CarAdData) -> int:
        """Score based on data completeness"""
        score = 50
        
        # Check for key fields
        if car_ad.brand:
            score += 5
        if car_ad.model:
            score += 5
        if car_ad.year:
            score += 5
        if car_ad.mileage:
            score += 5
        if car_ad.current_price:
            score += 5
        if car_ad.description:
            score += 5
        if car_ad.images:
            score += 5
        if car_ad.vin:
            score += 5
        if car_ad.license_plate:
            score += 5
        if not car_ad.has_damage:
            score += 5
        
        return min(score, 100)
    
    def _score_auction_expiry(self, car_ad: CarAdData) -> int:
        """Score based on auction expiry urgency"""
        if not car_ad.auction_end:
            return 60  # Neutral if no expiry info
        
        now = datetime.now()
        time_left = car_ad.auction_end - now
        
        if time_left.total_seconds() <= 0:
            return 0  # Expired
        
        hours_left = time_left.total_seconds() / 3600
        
        if hours_left >= 48:  # 2+ days
            return 100
        elif hours_left >= 24:  # 1+ day
            return 80
        elif hours_left >= 12:  # 12+ hours
            return 60
        elif hours_left >= 6:  # 6+ hours
            return 40
        else:
            return 20
    
    def _calculate_total_score(self, result: DealScoringResult) -> int:
        """Calculate weighted total score"""
        weights = self.scoring
        
        total = (
            result.price_diff_score * weights.price_diff_weight +
            result.market_demand_score * weights.market_demand_weight +
            result.reliability_score * weights.reliability_weight +
            result.mileage_score * weights.mileage_weight +
            result.year_score * weights.year_weight +
            result.comparables_score * weights.comparables_weight +
            result.data_quality_score * weights.data_quality_weight +
            result.auction_expiry_score * weights.auction_expiry_weight
        ) // 100
        
        return min(max(total, 0), 100)
    
    def _get_classification(self, score: int) -> DealClassification:
        """Get deal classification based on score"""
        if score >= self.scoring.excellent_threshold:
            return DealClassification.EXCELLENT
        elif score >= self.scoring.good_threshold:
            return DealClassification.GOOD
        elif score >= self.scoring.fair_threshold:
            return DealClassification.FAIR
        else:
            return DealClassification.POOR
    
    def _assess_risk(
        self,
        car_ad: CarAdData,
        market_data: Optional[CombinedMarketData],
        result: DealScoringResult
    ) -> RiskLevel:
        """Assess risk level for the deal"""
        risk_score = 0
        
        # Check for damage
        if car_ad.has_damage:
            risk_score += 30
            result.risk_notes.append("Veicolo danneggiato")
        
        # Check for missing key data
        if not car_ad.vin:
            risk_score += 20
            result.risk_notes.append("Telaio non disponibile")
        
        if not car_ad.license_plate:
            risk_score += 10
            result.risk_notes.append("Targa non disponibile")
        
        if not car_ad.description:
            risk_score += 10
            result.risk_notes.append("Descrizione mancante")
        
        # Check market comparables
        if market_data and market_data.total_comparables < 5:
            risk_score += 15
            result.risk_notes.append("Pochi comparabili disponibili")
        
        # Check margin
        if result.net_margin < 500:
            risk_score += 20
            result.risk_notes.append("Margine netto basso")
        
        # High risk indicators from config
        for indicator in self.scoring.high_risk_indicators:
            if car_ad.description and indicator.lower() in car_ad.description.lower():
                risk_score += 15
                result.risk_notes.append(f"Rischio: {indicator}")
        
        # Determine risk level
        if risk_score >= 50:
            return RiskLevel.HIGH
        elif risk_score >= 25:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW
    
    def is_good_deal(
        self,
        car_ad: CarAdData,
        market_data: Optional[CombinedMarketData] = None,
        min_score: Optional[int] = None,
        min_margin: Optional[float] = None,
        min_roi: Optional[float] = None
    ) -> bool:
        """
        Check if a deal meets minimum criteria.
        
        Args:
            car_ad: Car advertisement
            market_data: Market comparison data
            min_score: Minimum score (default from config)
            min_margin: Minimum net margin (default from config)
            min_roi: Minimum ROI % (default from config)
            
        Returns:
            True if deal meets all criteria
        """
        # Use defaults from config
        if min_score is None:
            min_score = self.scoring.good_threshold
        if min_margin is None:
            min_margin = self.filters.min_expected_margin
        if min_roi is None:
            min_roi = self.filters.min_expected_roi
        
        # Score the deal
        result = self.score_deal(car_ad, market_data)
        
        # Check all criteria
        if result.total_score < min_score:
            return False
        
        if result.net_margin < min_margin:
            return False
        
        if result.roi_percent < min_roi:
            return False
        
        return True
    
    def apply_filters(
        self,
        car_ad: CarAdData
    ) -> tuple[bool, str]:
        """
        Apply user filters to determine if ad should be considered.
        
        Returns:
            (should_include, reason)
        """
        filters = self.filters
        
        # Check brand preference
        if filters.preferred_brands:
            if car_ad.brand and car_ad.brand.lower() not in [b.lower() for b in filters.preferred_brands]:
                return False, "Brand non preferito"
        
        # Check excluded models
        if filters.excluded_models:
            if car_ad.model and car_ad.model.lower() in [m.lower() for m in filters.excluded_models]:
                return False, "Modello escluso"
        
        # Check price
        if filters.max_price and car_ad.current_price:
            if car_ad.current_price > filters.max_price:
                return False, "Prezzo troppo alto"
        
        # Check mileage
        if filters.max_mileage and car_ad.mileage:
            if car_ad.mileage > filters.max_mileage:
                return False, "Chilometraggio troppo alto"
        
        # Check year
        if filters.min_year and car_ad.year:
            if car_ad.year < filters.min_year:
                return False, "Anno troppo vecchio"
        
        # Check fuel type
        if filters.preferred_fuel_types:
            if car_ad.fuel_type and car_ad.fuel_type.lower() not in [f.lower() for f in filters.preferred_fuel_types]:
                return False, "Alimentazione non preferita"
        
        # Check damage
        if filters.exclude_damaged and car_ad.has_damage:
            return False, "Veicolo danneggiato"
        
        # Check data completeness
        if filters.exclude_incomplete:
            if not car_ad.brand or not car_ad.model or not car_ad.year or not car_ad.current_price:
                return False, "Dati incompleti"
        
        return True, ""


__all__ = [
    'DealScorer',
    'DealScoringResult',
    'DealClassification',
    'RiskLevel',
]